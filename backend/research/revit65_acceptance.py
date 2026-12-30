"""Read-only corpus audit and offline acceptance exports for the immutable Revit 65 rubric.

This module never trains, grades through AI, edits RVT files, or authenticates human
identity. Human metrics require explicit, source-bound independence attestations;
their verification records still need an accountable external verifier.
"""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re

from backend.research.revit65 import fingerprint, load_profile, read_json, require, validate_report
from backend.research.revit65_dataset import _reviews
from backend.app.revit_plan import assignment_conformance


SCHEMA = 'bim_insight_revit65_acceptance_v1'
ICC_SOURCE = 'https://pmc.ncbi.nlm.nih.gov/articles/PMC4913118/'
HASH = re.compile(r'[a-f0-9]{64}')
INDEPENDENCE_FLAGS = ('independent_of_ai', 'independent_of_other_rater', 'blinded_to_predictions',
                      'blinded_to_other_rater', 'identity_verified')
RATING_FIELDS = ('slot_id', 'source_id', 'building_id', 'origin_sha256', 'source_sha256', 'report_sha256',
                 'rubric_id', 'rubric_version', 'rubric_sha256', 'criterion_id', 'max_points', 'mode',
                 'rater_slot', 'rater_id', 'role', 'provenance', 'status', 'points', 'note', 'evidence_ids',
                 *INDEPENDENCE_FLAGS, 'verification_record_sha256', 'source_url', 'license', 'rights_scope')


def _hash(value):
    return isinstance(value, str) and HASH.fullmatch(value) is not None


def _path(value, base):
    require(isinstance(value, str) and bool(value), 'A source path is required')
    path = Path(value)
    return (path if path.is_absolute() else base / path).resolve()


def _finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def _human(row):
    return (row.get('provenance') == 'human' and row.get('role') in ('expert', 'teacher')
            and isinstance(row.get('rater_id'), str) and bool(row['rater_id'].strip())
            and all(row.get(flag) is True for flag in INDEPENDENCE_FLAGS)
            and _hash(row.get('verification_record_sha256')))


def icc2_1(values):
    """Two-way random, single-rating absolute agreement, with no clipping of negative ICC.

    Rows are independent original buildings and columns are the same two raters.
    ICC(2,1) = (MS_subject-MS_error) /
        (MS_subject + (k-1)*MS_error + k*(MS_rater-MS_error)/n).
    This estimates single-rater reliability, not the reliability of their mean.
    """
    rows = [list(row) for row in values]
    require(all(len(row) == 2 and all(_finite(x) for x in row) for row in rows),
            'ICC requires two finite ratings per original building')
    n, k = len(rows), 2
    result = {'method': 'ICC(2,1)', 'definition': 'two_way_random_single_rating_absolute_agreement',
              'n': n, 'rater_count': k, 'value': None, 'reason': None, 'mean_squares': None,
              'small_sample_warning': n < 20, 'confidence_interval': None,
              'confidence_interval_reason': 'not_estimated; point estimates do not establish precision',
              'source': ICC_SOURCE}
    if n < 2:
        return {**result, 'reason': 'fewer_than_two_buildings'}
    grand = math.fsum(x for row in rows for x in row) / (n * k)
    means = [math.fsum(row) / k for row in rows]
    columns = [math.fsum(row[j] for row in rows) / n for j in range(k)]
    total = math.fsum((x - grand) ** 2 for row in rows for x in row)
    if total == 0:
        return {**result, 'reason': 'zero_total_variance'}
    ms_subject = k * math.fsum((x - grand) ** 2 for x in means) / (n - 1)
    ms_rater = n * math.fsum((x - grand) ** 2 for x in columns) / (k - 1)
    ms_error = math.fsum((rows[i][j] - means[i] - columns[j] + grand) ** 2
                         for i in range(n) for j in range(k)) / ((n - 1) * (k - 1))
    denominator = ms_subject + (k - 1) * ms_error + k * (ms_rater - ms_error) / n
    result['mean_squares'] = {'subjects': ms_subject, 'raters': ms_rater, 'error': ms_error}
    if math.isclose(denominator, 0, abs_tol=1e-12 * max(total, 1)):
        return {**result, 'reason': 'zero_icc_denominator'}
    return {**result, 'value': (ms_subject - ms_error) / denominator}


def _f1(pairs, maximum):
    tp = sum(a == maximum and b == maximum for a, b in pairs)
    fp = sum(a == maximum and b != maximum for a, b in pairs)
    fn = sum(a != maximum and b == maximum for a, b in pairs)
    divisor = 2 * tp + fp + fn
    return {'tp': tp, 'fp': fp, 'fn': fn, 'f1': 2 * tp / divisor if divisor else None,
            'f1_reason': None if divisor else 'no_positive_predictions_or_reference'}


def evaluate_records(predictions, ratings, *, criterion_ids=None, rater_ids=None, expected_building_ids=None):
    """Pure deterministic metrics; null scores remain in coverage denominators.

    Required bindings are building_id, source/report SHA-256, rubric ID/version/hash,
    criterion_id and points. Each comparison needs two distinct attested human
    raters, blinded to predictions and each other. MAE pools prediction-versus-rater
    comparisons; F1's positive class means full rubric credit (partial is negative).
    ICC uses complete per-building totals and separately each criterion, never
    heterogeneous criteria as independent subjects. A subset is labelled explicitly.
    """
    profile, rubric_sha = load_profile()
    definitions = {row['id']: row for row in profile['criteria']}
    selected = list(definitions) if criterion_ids is None else list(criterion_ids)
    require(bool(selected) and len(selected) == len(set(selected)) and set(selected) <= definitions.keys(),
            'Unknown or duplicate evaluation criterion')
    predictions, ratings = list(predictions), list(ratings)
    bindings, pred, scored_ratings, seen_ratings, lineage = {}, {}, {}, set(), {}
    buildings = set(expected_building_ids or [])
    rejected = Counter()
    for kind, rows in (('prediction', predictions), ('rating', ratings)):
        for row in rows:
            require(isinstance(row, dict), 'Evaluation rows must be objects')
            criterion = row.get('criterion_id')
            require(criterion in selected, 'Unknown or out-of-scope evaluation criterion')
            require(all(row.get('rubric_' + key) == profile[key] for key in ('id', 'version'))
                    and row.get('rubric_sha256') == rubric_sha, 'Evaluation rubric binding mismatch')
            building = row.get('building_id')
            # Unassigned official templates contain no building or source and no score.
            if kind == 'rating' and not building and row.get('points') is None:
                rejected['unassigned_template'] += 1
                continue
            require(isinstance(building, str) and bool(building.strip()), 'Missing original building ID')
            binding = (row.get('source_sha256'), row.get('report_sha256'))
            require(all(_hash(value) for value in binding), 'Missing source/report SHA-256 binding')
            origin = row.get('origin_sha256')
            require(origin is None or _hash(origin), 'Invalid original building lineage hash')
            for hash_kind, sha in (('source', binding[0]), ('report', binding[1]), ('origin', origin)):
                if sha is not None:
                    lineage_kind = 'bytes' if hash_kind in ('source', 'origin') else hash_kind
                    require((lineage_kind, sha) not in lineage or lineage[(lineage_kind, sha)] == building,
                            'The same original building source or lineage uses multiple building IDs')
                    lineage[(lineage_kind, sha)] = building
            if building in bindings:
                require(bindings[building] == binding, 'Source/report mismatch or multiple snapshots of one original building')
            bindings[building] = binding
            buildings.add(building)
            maximum = definitions[criterion]['max_points']
            if 'max_points' in row:
                require(row['max_points'] == maximum and type(row['max_points']) is not bool, 'Criterion maximum changed')
            points = row.get('points')
            require(points is None or (_finite(points) and 0 <= points <= maximum), 'Invalid criterion points')
            if points is not None:
                levels = ([0, maximum] if definitions[criterion]['mode'] == 'automatic' else
                          [level['fraction'] * maximum for level in definitions[criterion]['scoring_levels']])
                require(points in levels, 'Points do not match immutable rubric anchors')
            key = (building, criterion)
            if kind == 'prediction':
                require(key not in pred, 'Duplicate prediction for an original building criterion')
                pred[key] = points
            else:
                rating_key = (*key, row.get('rater_id'))
                require(rating_key not in seen_ratings, 'Duplicate rating for original building, criterion and rater')
                seen_ratings.add(rating_key)
                if points is None or row.get('status') != 'scored' or not _human(row):
                    rejected['missing_or_nonindependent_human_rating'] += 1
                    continue
                scored_ratings.setdefault(key, {})[row['rater_id']] = points
    found_raters = sorted({rater for row in scored_ratings.values() for rater in row})
    raters = list(rater_ids) if rater_ids is not None else found_raters
    require(len(raters) <= 2 and len(raters) == len(set(raters)), 'Choose exactly two distinct independent raters')
    paired = {key: [row[rater] for rater in raters] for key, row in scored_ratings.items()
              if len(raters) == 2 and all(rater in row for rater in raters)}
    denominator = len(buildings) * len(selected)
    comparable = {key: points for key, points in pred.items() if points is not None and key in paired}
    per_criterion, errors, fractions = {}, [], []
    all_confusion = Counter()
    for criterion in selected:
        maximum = definitions[criterion]['max_points']
        pairs = [(points, rating) for key, points in sorted(comparable.items()) if key[1] == criterion for rating in paired[key]]
        error = [abs(a - b) for a, b in pairs]
        errors.extend(error)
        fractions.extend(value / maximum for value in error)
        confusion = _f1(pairs, maximum)
        all_confusion.update({key: confusion[key] for key in ('tp', 'fp', 'fn')})
        per_criterion[criterion] = {'comparisons': len(pairs), 'mae_points': math.fsum(error) / len(error) if error else None,
                                    **confusion, 'icc_2_1': icc2_1([paired[key] for key in sorted(paired) if key[1] == criterion])}
    complete_predictions = [building for building in sorted(buildings) if all(pred.get((building, criterion)) is not None for criterion in selected)]
    complete_ratings = [building for building in sorted(buildings) if all((building, criterion) in paired for criterion in selected)]
    total_ratings = {building: [math.fsum(paired[(building, criterion)][j] for criterion in selected) for j in range(2)]
                     for building in complete_ratings}
    score_errors = [abs(math.fsum(pred[(building, criterion)] for criterion in selected) - human_total)
                    for building in complete_predictions if building in total_ratings for human_total in total_ratings[building]]
    positive_denominator = 2 * all_confusion['tp'] + all_confusion['fp'] + all_confusion['fn']
    defined_f1 = [row['f1'] for row in per_criterion.values() if row['f1'] is not None]
    unmet = []
    if not paired:
        unmet.append('missing_independent_double_ratings')
    if len(complete_ratings) < 20:
        unmet.append('fewer_than_twenty_complete_independent_building_ratings')
    return {'schema': 'bim_insight_revit65_domain_metrics_v1', 'rubric_sha256': rubric_sha,
            'scope': 'independent_human_attestations_not_identity_authentication_or_expert_acceptance',
            'criterion_scope': 'full_65' if len(selected) == 65 else 'explicit_subset',
            'criterion_ids': selected, 'rater_ids': raters, 'independent_human_rater_count': len(found_raters),
            'f1_positive_class': 'full_criterion_credit; partial_credit_is_negative',
            'f1_macro_policy': 'mean_of_defined_criterion_f1; undefined_criteria_excluded_and_counted',
            'f1_macro_defined_criteria': len(defined_f1), 'f1_macro_undefined_criteria': len(selected) - len(defined_f1),
            'mae_points': math.fsum(errors) / len(errors) if errors else None,
            'mae_fraction': math.fsum(fractions) / len(fractions) if fractions else None,
            'f1_micro': 2 * all_confusion['tp'] / positive_denominator if positive_denominator else None,
            'f1_macro': math.fsum(defined_f1) / len(defined_f1) if defined_f1 else None,
            'score_mae_points': math.fsum(score_errors) / len(score_errors) if score_errors else None,
            'icc_2_1': icc2_1(list(total_ratings.values())), 'per_criterion': per_criterion,
            'coverage': {'expected_original_buildings': len(buildings), 'expected_criterion_rows': denominator,
                         'prediction_scored_fraction': sum(value is not None for value in pred.values()) / denominator if denominator else None,
                         'independent_double_rated_fraction': len(paired) / denominator if denominator else 0,
                         'comparable_fraction': len(comparable) / denominator if denominator else 0,
                         'complete_predicted_score_buildings': len(complete_predictions),
                         'complete_double_rated_score_buildings': len(complete_ratings)},
            'excluded_rating_counts': dict(rejected), 'unmet_reasons': unmet}


def _dataset_selection(manifest, inventory, base, freeze_verified, issue):
    """Accept source-bound user membership decisions without asserting grades or full-brief scope."""
    ref = manifest.get('dataset_selection')
    if ref is None:
        return False
    try:
        require(isinstance(ref, dict) and ref == manifest.get('split_freeze') and freeze_verified,
                'Dataset selection requires the verified split freeze')
        path = _path(ref.get('record_file'), base)
        require(fingerprint(path) == ref.get('record_sha256'), 'Dataset selection hash mismatch')
        record = read_json(path)
        require(record.get('schema') == 'bim_insight_revit65_user_split_v1'
                and record.get('decision') == {'approved_by': 'user', 'building_story_required': False,
                                               'scope': 'dataset_membership_only'}, 'Unknown dataset selection policy')
        assignments = record.get('assignments')
        require(isinstance(assignments, dict) and len(assignments) == len(inventory)
                and all(isinstance(row, dict) for row in assignments.values()), 'Incomplete dataset selections')
        slots = manifest.get('acceptance_slots', [])
        require(isinstance(slots, list) and all(isinstance(row, dict) for row in slots), 'Invalid dataset slots')
        selected = []
        for source in inventory:
            matches = [row for row in assignments.values() if all(row.get(key) == source.get(field) for key, field in (
                ('group_id', 'claimed_group_id'), ('split', 'split'), ('origin_sha256', 'origin_sha256'),
                ('source_sha256', 'source_sha256'), ('report_sha256', 'report_sha256')))]
            require(len(matches) == 1, 'Dataset selection source binding mismatch')
            bound = [row for row in slots if row.get('source_id') == source['source_id']]
            require(len(bound) == 1 and bound[0].get('slot_id') == matches[0].get('slot_id'), 'Dataset selection slot mismatch')
            selected.append(source)
        for source in selected:
            source['dataset_selection_approved'] = True
        return True
    except (ValueError, OSError, KeyError, TypeError, AttributeError):
        issue('dataset_selection_record_invalid', [row['source_id'] for row in inventory])
        return False


def _slots(manifest, inventory, issue):
    required = [f'CAL-{i:03}' for i in range(1, 6)] + [f'TEST-{i:03}' for i in range(1, 21)]
    assignments = manifest.get('acceptance_slots', [])
    require(isinstance(assignments, list), 'acceptance_slots must be a list')
    by_slot, sources, occupied = {}, {row['source_id']: row for row in inventory}, {}
    for row in assignments:
        require(isinstance(row, dict) and row.get('slot_id') in required and row['slot_id'] not in by_slot,
                'Unknown or duplicate CAL/TEST slot')
        by_slot[row['slot_id']] = row
    slots = []
    for identifier in required:
        assignment = by_slot.get(identifier, {})
        source_id = assignment.get('source_id')
        slot = {'slot_id': identifier, 'status': 'missing', 'source_id': source_id, 'building_id': None,
                'origin_sha256': None, 'source_sha256': None, 'report_sha256': None,
                'source_url': None, 'license': None, 'rights_scope': None, 'blocked_reasons': []}
        if source_id is not None:
            require(source_id in sources, 'CAL/TEST slot references an unknown source')
            source = sources[source_id]
            for key in ('building_id', 'origin_sha256', 'source_sha256', 'report_sha256', 'source_url', 'license', 'rights_scope'):
                slot[key] = source.get(key)
            blocked = slot['blocked_reasons']
            if not source['technical_valid'] or not source['source_bytes_verified']:
                blocked.append('technical_source_verification_incomplete')
            if source['dataset_selection_required'] and not source['dataset_selection_approved']:
                blocked.append('dataset_selection_record_unverified')
            if not source['certified_two_story'] and not source['dataset_selection_approved']:
                blocked.append('physical_scope_or_template_review_pending')
            slot['admission_basis'] = ('source_bound_user_selection' if source['dataset_selection_approved']
                                       else 'full_brief_scope_review')
            if source['rights_status'] != 'approved' or 'evaluation' not in source['allowed_uses']:
                blocked.append('evaluation_rights_not_approved')
            if identifier.startswith('CAL-') and source['dataset_selection_required'] and 'calibration' not in source['allowed_uses']:
                blocked.append('calibration_rights_not_approved')
            if not source['split_valid']:
                blocked.append('building_split_or_dedup_audit_failed')
            if identifier.startswith('TEST-') and (source['split'] != 'test' or source['independent_test_eligible'] is not True):
                blocked.append('not_independent_test_source')
            if identifier.startswith('CAL-') and source['split'] not in ('calibration', 'development'):
                blocked.append('calibration_source_has_existing_training_or_test_use')
            group = source['building_id']
            if group in occupied:
                blocked.append('same_original_building_occupies_multiple_slots')
                occupied[group]['blocked_reasons'].append('same_original_building_occupies_multiple_slots')
                occupied[group]['status'] = 'blocked'
                issue('original_building_reused_in_acceptance_slots', [source_id])
            occupied[group] = slot
            slot['status'] = 'blocked' if blocked else 'ready'
        slots.append(slot)
    return slots


def _gates(slots, approved, raters, issues, inventory):
    values = {'feedback_pairs': (500, approved), 'calibration_buildings': (5, sum(row['status'] == 'ready' and row['slot_id'].startswith('CAL-') for row in slots)),
              'independent_test_buildings': (20, sum(row['status'] == 'ready' and row['slot_id'].startswith('TEST-') for row in slots)),
              'independent_human_raters': (2, raters)}
    gates = {name: {'required': required, 'present': present, 'missing': max(0, required - present), 'met': present >= required}
             for name, (required, present) in values.items()}
    blocked = [name + '_unmet' for name, row in gates.items() if not row['met']]
    if issues:
        blocked.append('manifest_audit_issues')
    public_rights = bool(inventory) and all(row['public_release_allowed'] is True for row in inventory)
    if not public_rights:
        blocked.append('public_redistribution_rights_not_approved')
    selection_policy = any(row['dataset_selection_required'] for row in inventory)
    gates.update(official_training_ready=all(row['met'] for row in gates.values()) and not issues,
                 public_release_ready=not blocked, blocked_reasons=blocked,
                 scope=('user_approved_dataset_membership; full_brief_and_ground_truth_are_separate' if selection_policy else
                        'official_15_week_acceptance; existing_delegated_local_training_permission_is_separate'))
    return gates


def audit_manifest(path):
    """Pure/read-only audit of sources; returned objects contain hashes and opaque IDs only.

    Equal origin/source bytes, document GUID, physical identity or placement signatures
    conservatively co-group files. Distinct unmatched files still require architectural
    review; hashes alone cannot certify independent projects or two-storey scope.
    """
    path = Path(path).resolve()
    manifest = read_json(path)
    require(isinstance(manifest, dict) and manifest.get('schema') == 'bim_insight_revit65_dataset_manifest_v1', 'Unsupported acceptance source manifest')
    entries = manifest.get('sources')
    require(isinstance(entries, list) and 0 < len(entries) <= 10000, 'Acceptance audit requires source entries')
    profile, rubric_sha = load_profile()
    definitions = {row['id']: row for row in profile['criteria']}
    inventory, issues, predictions, review_counts, approved, human_raters = [], [], [], Counter(), set(), set()
    labels_manual_unknown = 0
    def issue(code, source_ids):
        issues.append({'code': code, 'source_ids': source_ids})
    for index, entry in enumerate(entries, 1):
        require(isinstance(entry, dict), 'Manifest source must be an object')
        source_id = f'source-{index:03}'
        rights = entry.get('rights', {})
        acceptance = entry.get('acceptance', {})
        require(isinstance(rights, dict) and isinstance(acceptance, dict), 'Invalid source rights/acceptance')
        source = {'source_id': source_id, 'claimed_group_id': entry.get('group_id'), 'split': entry.get('split'),
                  'origin_sha256': entry.get('origin_sha256'), 'variant': entry.get('variant'),
                  'source_sha256': None, 'report_sha256': None, 'technical_valid': False,
                  'source_bytes_verified': False, 'building_story_count': None, 'declared_two_story': False,
                  'certified_two_story': False, 'physical_scope_review': 'pending', 'template_review': 'pending',
                  'dataset_selection_required': manifest.get('dataset_selection') is not None,
                  'dataset_selection_approved': False,
                  'independent_test_eligible': False, 'rights_status': rights.get('status', 'unknown'),
                  'allowed_uses': rights.get('allowed_uses', []), 'public_release_allowed': rights.get('public_release_allowed') is True,
                  'anonymized_scope': rights.get('anonymized_scope', 'unknown'), 'source_url': entry.get('source_url'),
                  'license': rights.get('license'), 'rights_scope': rights.get('scope'), 'identity': {}, 'split_valid': True}
        inventory.append(source)
        if (not isinstance(source['claimed_group_id'], str) or not source['claimed_group_id'] or not _hash(source['origin_sha256'])
                or source['split'] not in ('development', 'calibration', 'train', 'validation', 'test')
                or source['variant'] not in ('original', 'corrected')):
            issue('invalid_building_lineage_or_split', [source_id])
            source['split_valid'] = False
        try:
            report_path = _path(entry.get('report'), path.parent)
            source['report_sha256'] = fingerprint(report_path)
            raw = read_json(report_path)
            normalized = validate_report(raw)
            source['technical_valid'] = True
            source['source_sha256'] = normalized['source']['sha256']
            source['identity'] = {key: normalized['manual_evidence']['identity'].get(key) for key in
                                  ('document_version_guid', 'physical_unique_id_sha256', 'geometry_placement_sha256', 'physical_element_count')}
            story = raw.get('facts', {}).get('levels.building_story_count', {})
            source['building_story_count'] = story.get('value') if story.get('complete') is True else None
            source['declared_two_story'] = source['building_story_count'] == 2
            # A marker or an M01 flag alone never certifies the actual assignment scope.
            context = raw.get('assignment_context', {})
            physical = acceptance.get('physical_scope_review', {})
            template = acceptance.get('template_review', {})
            scope_confirmed = (isinstance(physical, dict) and physical.get('status') == 'confirmed'
                               and _hash(physical.get('record_sha256')) and physical.get('matches_two_story_brief') is True)
            template_confirmed = (isinstance(template, dict) and template.get('status') == 'confirmed'
                                  and _hash(template.get('record_sha256')) and isinstance(context, dict)
                                  and assignment_conformance(raw, normalized)['template_verified'])
            source['physical_scope_review'] = 'attested_confirmed' if scope_confirmed else 'pending'
            source['template_review'] = 'attested_confirmed' if template_confirmed else 'pending'
            source['certified_two_story'] = bool(scope_confirmed and template_confirmed)
            source['independent_test_eligible'] = (acceptance.get('independent_test_eligible') is True
                                                  and acceptance.get('previously_used_for_development') is False
                                                  and _hash(acceptance.get('test_freeze_record_sha256')))
            if entry.get('source_rvt'):
                source['source_bytes_verified'] = fingerprint(_path(entry['source_rvt'], path.parent)) == source['source_sha256']
            if not source['source_bytes_verified']:
                issue('source_bytes_missing_or_mismatch', [source_id])
            labels, _ = _reviews(entry, {'base': path.parent, 'sha256': source['report_sha256']}, normalized, definitions)
            for criterion, values in labels.items():
                for label in values:
                    review_counts[label['provenance']] += 1
                    if label['provenance'] == 'human' and label['verification'] and label['expert_accepted'] and 'proposal' in label and label['points'] is not None:
                        approved.add((source_id, criterion))
            # Existing review schemas preserve provenance but do not assert blind double scoring.
            for review_path in entry.get('reviews', []):
                review = read_json(_path(review_path, path.parent))
                if review.get('schema') == 'bim_insight_human_criterion_review_v1' and _human({**review, 'provenance': 'human'}):
                    human_raters.add(review['rater_id'])
            labels_manual_unknown += sum(row['mode'] == 'manual' and row['points'] is None for row in normalized['criteria'])
            for row in normalized['criteria']:
                predictions.append({'source_id': source_id, 'building_id': source['claimed_group_id'], 'origin_sha256': source['origin_sha256'],
                                    'source_sha256': source['source_sha256'], 'report_sha256': source['report_sha256'],
                                    'rubric_id': profile['id'], 'rubric_version': profile['version'], 'rubric_sha256': rubric_sha,
                                    'criterion_id': row['id'], 'points': row['points']})
        except (ValueError, OSError, KeyError, TypeError):
            if not source['technical_valid']:
                issue('invalid_report', [source_id])
            else:
                issue('invalid_source_bytes_or_review_binding', [source_id])
    parent = list(range(len(inventory)))
    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index
    seen = {}
    matches = []
    for index, row in enumerate(inventory):
        signals = [('group', row['claimed_group_id']), ('bytes', row['origin_sha256']), ('bytes', row['source_sha256'])]
        if row['technical_valid']:
            signals.extend((key, value) for key, value in row['identity'].items() if key != 'physical_element_count' and value)
        for kind, value in signals:
            if not value:
                continue
            key = (kind, value)
            if key in seen:
                other = seen[key]
                parent[find(index)] = find(other)
                matches.append({'left': inventory[other]['source_id'], 'right': row['source_id'], 'reason': kind})
            else:
                seen[key] = index
    components = defaultdict(list)
    for index, row in enumerate(inventory):
        components[find(index)].append(row)
    for rows in components.values():
        building = 'building-' + hashlib.sha256('\n'.join(sorted({str(row['origin_sha256']) for row in rows})).encode()).hexdigest()[:16]
        source_ids = [row['source_id'] for row in rows]
        cross_split = len({row['split'] for row in rows}) > 1
        if cross_split:
            issue('original_building_crosses_splits', source_ids)
        if len({row['claimed_group_id'] for row in rows}) > 1:
            issue('same_building_multiple_group_ids', source_ids)
        for row in rows:
            row['building_id'] = building
            row['split_valid'] = row['split_valid'] and not cross_split
    counts = Counter(row['source_sha256'] for row in inventory if row['source_sha256'])
    for sha, count in counts.items():
        if count > 1:
            issue('duplicate_source_bytes', [row['source_id'] for row in inventory if row['source_sha256'] == sha])
    freeze_ref = manifest.get('split_freeze')
    freeze_verified = False
    if freeze_ref is not None:
        try:
            require(isinstance(freeze_ref, dict), 'Invalid split freeze reference')
            freeze_path = _path(freeze_ref.get('record_file'), path.parent)
            require(fingerprint(freeze_path) == freeze_ref.get('record_sha256'), 'Split freeze hash mismatch')
            assignments = read_json(freeze_path).get('assignments')
            require(isinstance(assignments, dict), 'Invalid split freeze assignments')
            frozen = list(assignments.values())
            require(all(isinstance(row, dict) for row in frozen), 'Invalid frozen source assignment')
            for row in inventory:
                frozen_matches = [item for item in frozen if item.get('source_sha256') == row['source_sha256']
                           and item.get('report_sha256') == row['report_sha256']]
                if len(frozen_matches) != 1 or frozen_matches[0].get('group_id') != row['claimed_group_id'] or frozen_matches[0].get('split') != row['split']:
                    issue('split_freeze_assignment_mismatch', [row['source_id']])
                    row['split_valid'] = False
            freeze_verified = not any(row['code'].startswith('split_freeze_') for row in issues)
        except (ValueError, OSError, KeyError, TypeError):
            issue('split_freeze_record_invalid', [row['source_id'] for row in inventory])
            for row in inventory:
                row['split_valid'] = False
    selection_verified = _dataset_selection(manifest, inventory, path.parent, freeze_verified, issue)
    by_source = {row['source_id']: row for row in inventory}
    for row in predictions:
        row['building_id'] = by_source[row['source_id']]['building_id']
    slots = _slots(manifest, inventory, issue)
    readiness = path.parent / 'dataset/readiness.json'
    experiment = {'prepared_split_counts': {}, 'domain_acceptance': False, 'scope': 'delegated_ai_feedback_experiment_not_independent_ground_truth'}
    if readiness.is_file():
        saved = read_json(readiness)
        experiment.update(prepared_split_counts=saved.get('prepared_split_counts', {}),
                          earlier_training_ready=saved.get('training_ready'), readiness_sha256=fingerprint(readiness),
                          duplicate_cross_split_prompt_count=saved.get('duplicate_cross_split_prompt_count'),
                          retained_cross_split_duplicate_count=saved.get('retained_cross_split_duplicate_count'))
    stories = [row['building_story_count'] for row in inventory if _finite(row['building_story_count'])]
    split_counts = Counter()
    for rows in components.values():
        splits = {row['split'] for row in rows}
        split_counts[next(iter(splits)) if len(splits) == 1 else 'conflict'] += 1
    return {'schema': SCHEMA, 'manifest_sha256': fingerprint(path), 'rubric_id': profile['id'], 'rubric_version': profile['version'],
            'rubric_sha256': rubric_sha, 'source_count': len(inventory), 'original_building_count': len(components),
            'technical_valid_report_count': sum(row['technical_valid'] for row in inventory),
            'source_bytes_verified_count': sum(row['source_bytes_verified'] for row in inventory),
            'split_counts': dict(sorted(split_counts.items())), 'manual_unknown_count': labels_manual_unknown,
            'declared_two_story_count': sum(row['declared_two_story'] for row in inventory),
            'certified_two_story_count': sum(row['certified_two_story'] for row in inventory),
            'dataset_selection_record_verified': selection_verified,
            'selected_source_count': sum(row['dataset_selection_approved'] for row in inventory),
            'building_story_count_range': [min(stories), max(stories)] if stories else None,
            'review_label_counts': dict(review_counts), 'approved_feedback_pair_count': len(approved),
            'independent_human_rater_count': len(human_raters), 'split_audit': {'valid': not any('split' in row['code'] or 'group' in row['code'] or 'duplicate' in row['code'] for row in issues),
                'claimed_building_groups': len({row['claimed_group_id'] for row in inventory}), 'matches': matches,
                'split_freeze_verified': freeze_verified,
                'method': 'conservative_union_of_origin_source_bytes_group_document_and_exact_physical_signatures',
                'limitation': 'Unmatched byte/identity hashes do not prove architectural independence; near variants require intake review.'},
            'inventory': inventory, 'slots': slots, 'issues': issues, 'predictions': predictions,
            'existing_delegated_experiment': experiment, 'gates': _gates(slots, len(approved), len(human_raters), issues, inventory),
            'domain_accuracy': None, 'expert_accepted': False,
            'physical_scope_limitation': 'M01 checks Building Story flags; actual two-storey architecture, template and 13 visual criteria require separate source review.'}


def audit_input_files(root, inventory):
    """Hash local RVT intake without copying or calling Revit; copies never add test units."""
    root = Path(root).resolve()
    require(root.is_dir(), 'Input root must be a local directory')
    by_hash = defaultdict(list)
    for row in inventory:
        for key in ('origin_sha256', 'source_sha256'):
            if row.get(key):
                by_hash[row[key]].append(row['source_id'])
    rows, counts = [], Counter()
    for path in sorted(root.rglob('*')):
        if path.is_file() and path.suffix.lower() == '.rvt':
            sha = fingerprint(path)
            counts[sha] += 1
            matches = sorted(set(by_hash[sha]))
            rows.append({'input_id': f'input-{len(rows) + 1:03}', 'sha256': sha, 'size_bytes': path.stat().st_size,
                         'matching_source_ids': matches, 'intake_status': 'known_source_bytes' if matches else 'unreviewed_source',
                         'source_url': None, 'license': None, 'rights_scope': None, 'original_building_id': None,
                         'certified_independent_building': False})
    return {'file_count': len(rows), 'unique_byte_hash_count': len(counts),
            'duplicate_byte_copy_count': len(rows) - len(counts), 'matched_file_count': sum(bool(row['matching_source_ids']) for row in rows),
            'certified_independent_building_count': 0, 'files': rows,
            'limitation': 'Intake inventory only; versions, upgrades, copies and derivatives stay with their original building. Unmatched files are not independent test evidence.'}


def check_public_payload(payload):
    """Check path/secret minimization; passing is not redistribution permission."""
    reasons = set()
    forbidden = {'source_rvt', 'report_path', 'source_path', 'record_file', 'password', 'secret', 'token', 'api_key',
                 'physical_descriptors', 'geometry_descriptor', 'raw_report', 'access_token', 'authorization_header'}
    def visit(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if str(key).lower() in forbidden:
                    reasons.add('private_or_secret_field')
                visit(item)
        elif isinstance(value, (list, tuple)):
            for item in value:
                visit(item)
        elif isinstance(value, str):
            if re.search(r'(?i)(?:(?<![a-z0-9])[a-z]:[\\/]|\\\\[^\\]+\\|file://)', value):
                reasons.add('absolute_local_path')
            if re.search(r'(?i)(?:sb_secret_|sbp_|bearer\s+|AKIA[0-9A-Z]{16}|-----BEGIN .*PRIVATE KEY)', value):
                reasons.add('secret_like_value')
    visit(payload)
    return {'safe': not reasons, 'reasons': sorted(reasons), 'scope': 'path_and_secret_minimization_not_rights_or_anonymization_certification'}


def _rating_template(source, definition, rater_slot, profile, rubric_sha):
    return {'slot_id': source.get('slot_id'), 'source_id': source.get('source_id'), 'building_id': source.get('building_id'),
            'origin_sha256': source.get('origin_sha256'), 'source_sha256': source.get('source_sha256'), 'report_sha256': source.get('report_sha256'),
            'rubric_id': profile['id'], 'rubric_version': profile['version'], 'rubric_sha256': rubric_sha,
            'criterion_id': definition['id'], 'max_points': definition['max_points'], 'mode': definition['mode'],
            'rater_slot': rater_slot, 'rater_id': None, 'role': None, 'provenance': 'human_pending',
            'status': 'pending', 'points': None, 'note': None, 'evidence_ids': [],
            **{flag: False for flag in INDEPENDENCE_FLAGS}, 'verification_record_sha256': None,
            'source_url': source.get('source_url'), 'license': source.get('license'), 'rights_scope': source.get('rights_scope')}


def _write_json(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def export_acceptance(manifest_path, output, *, input_root=None, predictions=None, ratings=None, artifact_path=None):
    """Create a new immutable local export; no source changes, cloud writes or training."""
    output = Path(output).resolve()
    artifact_path = Path(artifact_path).resolve() if artifact_path is not None else None
    if output.exists() or (artifact_path is not None and artifact_path.exists()):
        raise FileExistsError('Acceptance outputs are immutable; choose a fresh output/artifact')
    audit = audit_manifest(manifest_path)
    chosen = {}
    for source in sorted(audit['inventory'], key=lambda row: (row['variant'] != 'original', not row['source_bytes_verified'], row['source_id'])):
        if source['technical_valid']:
            chosen.setdefault(source['building_id'], source['source_id'])
    evaluation_predictions = [row for row in audit['predictions'] if row['source_id'] in chosen.values()] if predictions is None else predictions
    evaluation = evaluate_records(evaluation_predictions, [] if ratings is None else ratings)
    intake = audit_input_files(input_root, audit['inventory']) if input_root is not None else None
    profile, rubric_sha = load_profile()
    official, corpus = {}, {}
    for rater in (1, 2):
        official[rater] = [_rating_template(source, criterion, f'rater-{rater}', profile, rubric_sha) for source in audit['slots'] for criterion in profile['criteria']]
        corpus[rater] = [_rating_template(source, criterion, f'rater-{rater}', profile, rubric_sha) for source in audit['inventory'] for criterion in profile['criteria']]
    summary = {key: value for key, value in audit.items() if key not in ('predictions', 'inventory', 'slots')}
    summary.update(recorded_at=datetime.now(timezone.utc).isoformat(), domain_metrics=evaluation,
                   evaluation_source_ids=sorted(chosen.values()) if predictions is None else None,
                   official_slot_counts=dict(Counter(row['status'] for row in audit['slots'])),
                   input_inventory=intake, human_ground_truth_created=False, source_data_modified=False,
                   template_scope='blank source-bound double-scoring forms; no human decisions, identity, blinding or acceptance inferred')
    safe = check_public_payload({'summary': summary, 'audit': audit, 'official': official, 'corpus': corpus})
    require(safe['safe'], 'Export contains a private path or secret-like value')
    summary['public_payload_checks'] = safe
    output.mkdir(parents=True)
    _write_json(output / 'audit.json', audit)
    _write_json(output / 'acceptance-summary.json', summary)
    _write_json(output / 'calibration-test-slots.json', {'schema': 'bim_insight_revit65_acceptance_slots_v1', 'slots': audit['slots']})
    _write_json(output / 'review-templates.json', {'schema': 'bim_insight_revit65_double_review_template_v1',
                'instructions': ['Use independent expert/teacher identities; do not substitute AI for either rater.',
                                 'Collect each rater separately, blinded to machine results and the other rater.',
                                 'Keep unknown points null; automatic anchors are 0/full and manual anchors come from this rubric.',
                                 'Record source URL, license, rights scope and original-building lineage before assigning CAL/TEST.',
                                 'Bind verification evidence to the exact source/report/rubric and rater; offline attestations are not app authentication.'],
                'records': official[1] + official[2]})
    _write_json(output / 'predictions.json', {'schema': 'bim_insight_revit65_predictions_v1', 'records': audit['predictions']})
    _write_json(output / 'domain-metrics.json', evaluation)
    for prefix, data in (('', official), ('corpus-', corpus)):
        for rater, rows in data.items():
            with (output / f'{prefix}ratings-rater-{rater}.csv').open('x', encoding='utf-8-sig', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=RATING_FIELDS)
                writer.writeheader()
                writer.writerows({key: json.dumps(value, ensure_ascii=False) if isinstance(value, list) else value for key, value in row.items()} for row in rows)
    if intake is not None:
        _write_json(output / 'input-intake.json', intake)
    _write_json(output / 'files.json', {path.name: fingerprint(path) for path in sorted(output.iterdir())})
    if artifact_path is not None:
        artifact_path.parent.mkdir(parents=True, exist_ok=True)
        _write_json(artifact_path, summary)
    return summary


def _records(path):
    path = Path(path)
    if path.suffix.lower() == '.csv':
        with path.open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            for key, value in list(row.items()):
                if value == '':
                    row[key] = None
                elif key in (*INDEPENDENCE_FLAGS, 'max_points', 'points', 'evidence_ids'):
                    row[key] = json.loads(value.lower() if key in INDEPENDENCE_FLAGS else value)
        return rows
    value = read_json(path)
    return value['records'] if isinstance(value, dict) else value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    audit = commands.add_parser('audit', help='Read-only corpus/intake audit and new review templates')
    audit.add_argument('--manifest', type=Path, required=True)
    audit.add_argument('--output', type=Path, required=True)
    audit.add_argument('--input-root', type=Path)
    audit.add_argument('--artifact', type=Path)
    audit.add_argument('--ratings', type=Path, action='append', default=[])
    audit.add_argument('--predictions', type=Path)
    metrics = commands.add_parser('evaluate', help='Evaluate existing source-bound records; writes a new JSON file')
    metrics.add_argument('--predictions', type=Path, required=True)
    metrics.add_argument('--ratings', type=Path, required=True, action='append')
    metrics.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    ratings = [row for path in args.ratings for row in _records(path)]
    if args.command == 'audit':
        result = export_acceptance(args.manifest, args.output, input_root=args.input_root,
                                   predictions=_records(args.predictions) if args.predictions else None,
                                   ratings=ratings, artifact_path=args.artifact)
        print(json.dumps({'schema': result['schema'], 'source_count': result['source_count'], 'gates': result['gates'],
                          'domain_mae_points': result['domain_metrics']['mae_points']}, allow_nan=False))
    else:
        if args.output.exists():
            raise FileExistsError('Metrics are immutable; choose a fresh output')
        result = evaluate_records(_records(args.predictions), ratings)
        require(check_public_payload(result)['safe'], 'Metrics contain private data')
        args.output.parent.mkdir(parents=True, exist_ok=True)
        _write_json(args.output, result)
        print(json.dumps({'mae_points': result['mae_points'], 'f1_micro': result['f1_micro'], 'icc_2_1': result['icc_2_1']['value']}, allow_nan=False))


if __name__ == '__main__':
    main()
