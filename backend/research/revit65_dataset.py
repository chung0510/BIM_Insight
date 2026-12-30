"""Export auditable Revit feedback candidates, keeping building variants out of held-out splits."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

from backend.app.revit_feedback import build_evidence, validate_feedback, compact_prompt_messages as training_messages
from backend.research.revit65 import fingerprint, load_profile, number, read_json, require, validate_report


PROTOCOL_PATH = Path(__file__).with_name('revit65_protocol.json')
SPLITS = ('development', 'train', 'validation', 'test')


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def _path(value, base):
    require(isinstance(value, str) and bool(value), 'A source path is required')
    path = Path(value)
    return (path if path.is_absolute() else base / path).resolve()


def _human_attestation(review, review_path):
    verification = review.get('verification')
    require(isinstance(verification, dict), 'Human eligibility requires a verification record')
    path = _path(verification.get('record_file'), review_path.parent)
    require(fingerprint(path) == verification.get('record_sha256'), 'Human verification record hash mismatch')
    record = read_json(path)
    require(isinstance(record, dict) and all(record.get(key) == review.get(key) for key in ('source_report_sha256', 'model_sha256', 'rubric_sha256', 'reviewer_id'))
            and record.get('decisions_sha256') == _digest(review.get('decisions')) and isinstance(record.get('reviewer_id'), str)
            and bool(record['reviewer_id'].strip()) and record.get('independent_of_ai') is True
            and record.get('identity_verified') is True and isinstance(record.get('verified_by'), str)
            and bool(record['verified_by'].strip()), 'Human verification record is incomplete')
    return {'path': str(path), 'sha256': fingerprint(path), 'scope': 'attestation_declared_not_identity_authenticated_by_exporter'}


def _ai_authorization(review, review_path):
    reference = review.get('authorization')
    require(isinstance(reference, dict), 'Delegated AI training requires an authorization record')
    path = _path(reference.get('record_file'), review_path.parent)
    require(fingerprint(path) == reference.get('record_sha256'), 'AI authorization record hash mismatch')
    record = read_json(path)
    require(isinstance(record, dict) and record.get('schema') == 'bim_insight_ai_training_authorization_v1'
            and record.get('authority') == 'user_delegated_review_v1'
            and record.get('training_allowed') is True and record.get('evaluation_allowed') is True
            and record.get('local_only') is True and record.get('expert_accepted') is False
            and record.get('independent_test_eligible') is False, 'Invalid AI training authorization scope')
    for key, value in (('authorized_model_sha256', review['model_sha256']), ('authorized_report_sha256', review['source_report_sha256'])):
        hashes = record.get(key)
        require(isinstance(hashes, list) and 1 <= len(hashes) <= 10000
                and all(isinstance(item, str) and re.fullmatch(r'[a-f0-9]{64}', item) for item in hashes)
                and value in hashes, 'AI authorization does not cover these exact source bytes')
    return {'path': str(path), 'sha256': fingerprint(path), 'authority': record['authority'],
            'scope': 'local_delegated_ai_labels_not_independent_expert_answers', 'local_only': True}


def _reviews(entry, report_path, normalized, definitions):
    labels, review_inventory, seen = {}, [], set()
    paths = entry.get('reviews', [])
    require(isinstance(paths, list) and len(paths) <= 20, 'Invalid review manifest list')
    for value in paths:
        path = _path(value, report_path['base'])
        sha = fingerprint(path)
        require(sha not in seen, 'Duplicate review manifest')
        seen.add(sha)
        review = read_json(path)
        require(isinstance(review, dict), 'Review must be an object')
        schema = review.get('schema')
        require(schema in ('bim_insight_user_delegated_ai_review_v1', 'bim_insight_user_delegated_ai_review_v2', 'bim_insight_human_criterion_review_v1'), 'Unsupported review provenance')
        require(review.get('source_report_id') == normalized['report_id'] and review.get('source_report_sha256') == report_path['sha256']
                and review.get('model_sha256') == normalized['source']['sha256'] and review.get('rubric_sha256') == normalized['rubric_sha256'], 'Invalid review binding')
        ai = schema.startswith('bim_insight_user_delegated_ai_review_')
        delegated_training = schema == 'bim_insight_user_delegated_ai_review_v2'
        eligibility = ('expert_accepted', 'train_eligible', 'independent_test_eligible')
        if delegated_training:
            require(review.get('expert_accepted') is False and review.get('independent_test_eligible') is False
                    and review.get('train_eligible') is True, 'AI review cannot claim expert or independent-test eligibility')
        elif ai:
            require(all(review.get(key, False) is False for key in eligibility), 'AI review cannot claim expert or independent-test eligibility')
        else:
            require(all(type(review.get(key, False)) is bool for key in eligibility), 'Invalid human eligibility')
        attestation = (_ai_authorization(review, path) if delegated_training else
                       _human_attestation(review, path) if not ai and any(review.get(key) is True for key in eligibility) else None)
        decisions = review.get('decisions')
        require(isinstance(decisions, list) and 1 <= len(decisions) <= 65, 'Invalid review decisions')
        used = set()
        for decision in decisions:
            require(isinstance(decision, dict) and isinstance(decision.get('id'), str) and decision['id'] in definitions, 'Unknown review criterion')
            identifier = decision['id']
            require(identifier not in used, 'Duplicate review criterion')
            used.add(identifier)
            definition = definitions[identifier]
            require(not ai or delegated_training or definition['mode'] == 'manual', 'AI delegated review cannot replace machine results')
            points = decision.get('points')
            status = decision.get('status')
            require(status in ('scored', 'insufficient_evidence'), 'Invalid review decision status')
            if status == 'insufficient_evidence':
                require(points is None and decision.get('fraction') is None, 'Missing evidence must retain null points')
            elif definition['mode'] == 'manual':
                require(number(points) in {number(level['fraction']) * number(definition['max_points']) for level in definition['scoring_levels']}, 'Manual label is outside rubric anchors')
                require(number(decision.get('fraction')) * number(definition['max_points']) == number(points), 'Review fraction mismatch')
            else:
                row = next(row for row in normalized['criteria'] if row['id'] == identifier)
                require(points == row['points'], 'Feedback cannot replace the automatic rule label')
                require(number(decision.get('fraction')) * number(definition['max_points']) == number(points), 'Review fraction mismatch')
            if definition['mode'] == 'automatic':
                row = next(row for row in normalized['criteria'] if row['id'] == identifier)
                require(points == row['points'] and (status == 'scored') == (row['points'] is not None), 'Feedback cannot replace the automatic rule label')
            note, missing = decision.get('note', ''), decision.get('missing', [])
            require(isinstance(note, str) and len(note) <= 10000 and isinstance(missing, list) and len(missing) <= 50 and all(isinstance(item, str) and len(item) <= 2000 for item in missing), 'Invalid review note or missing evidence')
            label = {'provenance': 'ai' if ai else 'human', 'review_sha256': sha, 'status': status,
                     'points': points, 'note': note, 'missing': missing,
                     **{key: bool(review.get(key)) if not ai or (delegated_training and key == 'train_eligible') else False for key in eligibility},
                     'verification': attestation, 'reviewer': review.get('reviewer', review.get('reviewer_id', '')),
                     'trust': 'user_delegated_ai_not_expert' if ai else 'human_manifest_attestation_not_app_authentication',
                     'training_authorized': delegated_training}
            if 'proposal' in decision:
                label['proposal'] = validate_feedback(json.dumps(decision['proposal'], ensure_ascii=False), build_evidence(normalized, [identifier]))
            labels.setdefault(identifier, []).append(label)
        review_inventory.append({'path': str(path), 'sha256': sha, 'provenance': 'ai' if ai else 'human', 'decision_count': len(decisions), 'verification': attestation})
    return labels, review_inventory


def _approval(value, base):
    if not isinstance(value, dict) or value.get('accepted') is not True:
        return False
    path = _path(value.get('record_file'), base)
    require(fingerprint(path) == value.get('record_sha256'), 'Approval record hash mismatch')
    return True


def export_dataset(manifest_path, output):
    """Validate all inputs before creating a new output directory. Never train or upload."""
    manifest_path, output = Path(manifest_path).resolve(), Path(output).resolve()
    if output.exists():
        raise FileExistsError('Choose a new dataset output directory')
    manifest = read_json(manifest_path)
    require(isinstance(manifest, dict) and manifest.get('schema') == 'bim_insight_revit65_dataset_manifest_v1', 'Unsupported dataset manifest')
    entries = manifest.get('sources')
    require(isinstance(entries, list) and 1 <= len(entries) <= 10000, 'Dataset requires source entries')
    profile, rubric_sha = load_profile()
    protocol = read_json(PROTOCOL_PATH)
    definitions = {row['id']: row for row in profile['criteria']}
    group_splits, origins, sources, reports, documents = {}, {}, set(), set(), {}
    records, inventory = [], []
    for entry in entries:
        require(isinstance(entry, dict), 'Invalid source entry')
        group, split, origin = entry.get('group_id'), entry.get('split'), entry.get('origin_sha256')
        require(isinstance(group, str) and bool(re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,79}', group)), 'Invalid building group')
        require(split in SPLITS, 'An explicit valid split is required')
        require(isinstance(origin, str) and bool(re.fullmatch(r'[a-f0-9]{64}', origin)), 'Missing original building lineage hash')
        require(entry.get('variant') in ('original', 'corrected'), 'Missing original/corrected lineage variant')
        require(origin not in origins or origins[origin] == group, 'Original building lineage crosses groups')
        require(group not in group_splits or group_splits[group] == split, 'Building variants cannot cross split boundaries')
        origins[origin], group_splits[group] = group, split
        path = _path(entry.get('report'), manifest_path.parent)
        report_sha = fingerprint(path)
        require(report_sha not in reports, 'Duplicate report hash')
        reports.add(report_sha)
        normalized = validate_report(read_json(path))
        source_sha = normalized['source']['sha256']
        require(source_sha not in sources, 'Rejected duplicate source hash')
        require(source_sha not in origins or origins[source_sha] == group, 'Source lineage crosses groups')
        sources.add(source_sha)
        document = normalized['source']['document_version_guid']
        require(document not in documents or documents[document] == group, 'Document lineage crosses building groups')
        documents[document] = group
        verified_bytes = False
        if entry.get('source_rvt'):
            require(fingerprint(_path(entry['source_rvt'], manifest_path.parent)) == source_sha, 'Saved RVT bytes do not match the report')
            verified_bytes = True
        rights = entry.get('rights')
        require(isinstance(rights, dict) and rights.get('status') in ('approved', 'user_provided_not_independently_verified', 'unknown', 'restricted')
                and type(rights.get('anonymized')) is bool and isinstance(rights.get('allowed_uses'), list)
                and all(use in ('development', 'training', 'evaluation') for use in rights['allowed_uses']), 'Explicit rights/status/anonymization are required')
        labels, reviews = _reviews(entry, {'base': manifest_path.parent, 'sha256': report_sha}, normalized, definitions)
        for row in normalized['criteria']:
            evidence = build_evidence(normalized, [row['id']])
            messages = training_messages(evidence)
            rule = {'provenance': 'rule', 'status': row['status'], 'points': row['points'], 'measured': row['measured'],
                    'expert_accepted': False, 'train_eligible': False, 'independent_test_eligible': False}
            review_labels = labels.get(row['id'], [])
            approved = [label for label in review_labels if label['verification'] and 'proposal' in label
                        and ((label['provenance'] == 'human' and label['expert_accepted'])
                             or (label['provenance'] == 'ai' and label['training_authorized']))]
            rights_ready = rights['status'] == 'approved' and rights['anonymized'] and {'training', 'evaluation'} <= set(rights['allowed_uses']) and verified_bytes
            target = next((label for label in reversed(approved) if label['train_eligible'] and
                           (split != 'test' or label['independent_test_eligible'] or label['training_authorized'])), None)
            records.append({'schema': 'bim_insight_revit65_feedback_record_v1',
                            'metadata': {'case_id': report_sha[:16] + ':' + row['id'], 'group_id': group, 'origin_sha256': origin,
                                         'variant': entry['variant'], 'source_sha256': source_sha, 'report_sha256': report_sha,
                                         'rubric_sha256': rubric_sha, 'criterion_id': row['id'], 'split': split,
                                         'prompt_sha256': _digest(messages), 'rights': rights, 'source_bytes_verified': verified_bytes,
                                         'label_provenance': 'ai_delegated' if target and target['provenance'] == 'ai' else 'human' if target else None,
                                         'label_review_sha256': target['review_sha256'] if target else None,
                                         'train_eligible': bool(rights_ready and target), 'independent_test_eligible': bool(rights_ready and target and target['independent_test_eligible'])},
                            'messages': messages, 'evidence': evidence, 'labels': [rule, *review_labels],
                            'accepted_proposal': target['proposal'] if target else None})
        inventory.append({'group_id': group, 'split': split, 'variant': entry['variant'], 'origin_sha256': origin,
                          'report': str(path), 'report_sha256': report_sha, 'source_sha256': source_sha,
                          'source_bytes_verified': verified_bytes, 'rights': rights, 'reviews': reviews})
    # A source hash can also be an original hash first seen later in the manifest.
    require(all(item['source_sha256'] not in origins or origins[item['source_sha256']] == item['group_id'] for item in inventory), 'Source lineage crosses groups')
    prompt_splits = {}
    for row in records:
        metadata = row['metadata']
        if metadata['split'] != 'development':
            prompt_splits.setdefault(metadata['prompt_sha256'], set()).add(metadata['split'])
    leaks = {sha for sha, splits in prompt_splits.items() if len(splits) > 1}
    prepared = {split: [] for split in SPLITS}
    for row in records:
        metadata = row['metadata']
        if metadata['prompt_sha256'] in leaks:
            metadata.update(train_eligible=False, independent_test_eligible=False, exclusion_reason='duplicate_prompt_across_splits')
        if metadata['split'] == 'development':
            prepared['development'].append(row)
        elif metadata['train_eligible']:
            prepared[metadata['split']].append({'messages': [*row['messages'], {'role': 'assistant', 'content': json.dumps(row['accepted_proposal'], ensure_ascii=False, separators=(',', ':'))}], 'metadata': metadata, 'evidence': row['evidence']})
    blocked = []
    if len(group_splits) < protocol['minimum_independent_buildings']:
        blocked.append('insufficient_independent_buildings')
    for split in ('train', 'validation', 'test'):
        groups = {row['metadata']['group_id'] for row in prepared[split]}
        if len(groups) < protocol['minimum_groups_per_training_split']:
            blocked.append('missing_eligible_' + split + '_buildings')
    if leaks and any(not prepared[split] for split in ('train', 'validation', 'test')):
        blocked.append('duplicate_prompt_across_splits')
    prepared_by_source=Counter(row['metadata']['source_sha256'] for split in SPLITS for row in prepared[split])
    for item in inventory:
        item['prepared_case_count']=prepared_by_source[item['source_sha256']]
    if any(not row['metadata']['source_bytes_verified'] for row in records):
        blocked.append('source_bytes_not_verified')
    if any(row['metadata']['rights']['status'] != 'approved' or not row['metadata']['rights']['anonymized'] or not {'training', 'evaluation'} <= set(row['metadata']['rights']['allowed_uses']) for row in records):
        blocked.append('rights_or_anonymization_not_approved')
    approvals = manifest.get('approvals', {})
    require(isinstance(approvals, dict), 'Invalid approval records')
    for key in ('rubric_calibration', 'dataset_acceptance'):
        if not _approval(approvals.get(key), manifest_path.parent):
            blocked.append(key + '_not_accepted')
    result = {'schema': 'bim_insight_revit65_dataset_readiness_v1', 'recorded_at': datetime.now(timezone.utc).isoformat(),
              'manifest_sha256': fingerprint(manifest_path), 'protocol_sha256': fingerprint(PROTOCOL_PATH), 'rubric_sha256': rubric_sha,
              'report_count': len(inventory), 'source_group_count': len(group_splits), 'record_count': len(records),
              'label_counts': dict(Counter(label['provenance'] for row in records for label in row['labels'])),
              'prepared_split_counts': {split: len(values) for split, values in prepared.items()},
              'training_ready': not blocked, 'blocked_reasons': blocked, 'training_started': False,
              'duplicate_cross_split_prompt_count': len(leaks), 'domain_accuracy': None,
              'retained_cross_split_duplicate_count': 0,
              'evaluation_scope': ('heldout_building_agreement_with_delegated_ai_labels'
                                   if any(row['metadata']['label_provenance'] == 'ai_delegated' for row in prepared['test'])
                                   else 'heldout_feedback_agreement_not_external_expert_authentication'),
              'split_group_ids': {split: sorted({row['metadata']['group_id'] for row in rows}) for split, rows in prepared.items()},
              'split_case_ids': {split: [row['metadata']['case_id'] for row in rows] for split, rows in prepared.items()},
              'split_prompt_hashes': {split: sorted({row['metadata']['prompt_sha256'] for row in rows}) for split, rows in prepared.items()},
              'independent_human_attested_label_count': sum(label['provenance'] == 'human' and label['independent_test_eligible'] and bool(label['verification']) for row in records for label in row['labels']),
              'independent_verified_answer_count': 0,
              'verification_scope': 'manifest_hash_and_policy_checks_not_external_expert_authentication_or_statistical_validation', 'sources': inventory}
    output.mkdir(parents=True)
    (output / 'protocol.json').write_text(json.dumps(protocol, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for name, values in {'records': records, **prepared}.items():
        (output / (name + '.jsonl')).write_text(''.join(json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n' for value in values), encoding='utf-8')
    result['files'] = {name + '.jsonl': fingerprint(output / (name + '.jsonl')) for name in ('records', *SPLITS)}
    (output / 'readiness.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = export_dataset(args.manifest, args.output)
    print(json.dumps({key: result[key] for key in ('report_count', 'source_group_count', 'record_count', 'label_counts', 'prepared_split_counts', 'training_ready', 'blocked_reasons', 'training_started', 'domain_accuracy')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
