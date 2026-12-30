"""A corrected building is not an independent test; AI labels are not expert answers."""
import hashlib
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
NATIVE = ROOT / 'data/exports/revit_duplex_2026-11-21/native/report.json'
AI_REVIEW = ROOT / 'data/exports/revit_duplex_ai_review_2026-11-22/review.json'


def source_entry(report=NATIVE, **values):
    return {'group_id': 'duplex-two-story', 'origin_sha256': 'a' * 64, 'variant': 'original',
            'report': str(report), 'split': 'development', 'reviews': [str(AI_REVIEW)] if report == NATIVE else [],
            'rights': {'status': 'user_provided_not_independently_verified', 'allowed_uses': ['development'], 'anonymized': False}, **values}


def write_manifest(tmp_path, entries):
    path = tmp_path / 'manifest.json'
    path.write_text(json.dumps({'schema': 'bim_insight_revit65_dataset_manifest_v1', 'sources': entries}), encoding='utf-8')
    return path


def variant(tmp_path):
    report = json.loads(NATIVE.read_text(encoding='utf-8'))
    report['source']['sha256'] = 'c' * 64
    report['id'] = 'c' * 32
    path = tmp_path / 'corrected.json'
    path.write_text(json.dumps(report), encoding='utf-8')
    return path


def test_export_preserves_rule_and_ai_provenance_and_blocks_training(tmp_path):
    from backend.research.revit65_dataset import export_dataset
    result = export_dataset(write_manifest(tmp_path, [source_entry()]), tmp_path / 'dataset')
    rows = [json.loads(line) for line in (tmp_path / 'dataset/records.jsonl').read_text(encoding='utf-8').splitlines()]
    assert len(rows) == 65
    assert sum(label['provenance'] == 'rule' for row in rows for label in row['labels']) == 65
    ai = [label for row in rows for label in row['labels'] if label['provenance'] == 'ai']
    assert len(ai) == 13 and sum(label['points'] is not None for label in ai) == 8
    assert all(not label['independent_test_eligible'] and not label['expert_accepted'] for label in ai)
    assert result['source_group_count'] == 1 and result['training_ready'] is False
    assert 'insufficient_independent_buildings' in result['blocked_reasons']
    assert result['domain_accuracy'] is None
    assert all((tmp_path / f'dataset/{name}.jsonl').read_text(encoding='utf-8') == '' for name in ('train', 'validation', 'test'))


def test_original_and_corrected_variant_remain_one_development_group(tmp_path):
    from backend.research.revit65_dataset import export_dataset
    corrected = variant(tmp_path)
    result = export_dataset(write_manifest(tmp_path, [source_entry(), source_entry(corrected, variant='corrected')]), tmp_path / 'dataset')
    assert result['source_group_count'] == 1 and result['report_count'] == 2
    assert result['training_ready'] is False


@pytest.mark.parametrize('change,match', [
    ({'group_id': 'another-building'}, 'lineage'),
    ({'split': 'test'}, 'split'),
])
def test_same_building_cannot_cross_groups_or_splits(tmp_path, change, match):
    from backend.research.revit65_dataset import export_dataset
    corrected = variant(tmp_path)
    entries = [source_entry(), source_entry(corrected, variant='corrected', **change)]
    with pytest.raises(ValueError, match=match):
        export_dataset(write_manifest(tmp_path, entries), tmp_path / 'dataset')
    assert not (tmp_path / 'dataset').exists()


def test_duplicate_source_hash_is_rejected_before_any_files_are_written(tmp_path):
    from backend.research.revit65_dataset import export_dataset
    duplicate = tmp_path / 'duplicate.json'
    report = json.loads(NATIVE.read_text(encoding='utf-8'))
    report['id'] = 'd' * 32
    duplicate.write_text(json.dumps(report), encoding='utf-8')
    with pytest.raises(ValueError, match='duplicate source'):
        export_dataset(write_manifest(tmp_path, [source_entry(), source_entry(duplicate)]), tmp_path / 'dataset')
    assert not (tmp_path / 'dataset').exists()


@pytest.mark.parametrize('field', ['source_report_sha256', 'model_sha256', 'rubric_sha256'])
def test_unbound_review_cannot_become_a_label(tmp_path, field):
    from backend.research.revit65_dataset import export_dataset
    review = json.loads(AI_REVIEW.read_text(encoding='utf-8'))
    review[field] = '0' * 64
    path = tmp_path / 'review.json'
    path.write_text(json.dumps(review), encoding='utf-8')
    with pytest.raises(ValueError, match='review binding'):
        export_dataset(write_manifest(tmp_path, [source_entry(reviews=[str(path)])]), tmp_path / 'dataset')


def test_delegated_ai_cannot_promote_itself_to_expert_labels(tmp_path):
    from backend.research.revit65_dataset import export_dataset
    review = json.loads(AI_REVIEW.read_text(encoding='utf-8'))
    review.update(expert_accepted=True, independent_test_eligible=True, train_eligible=True)
    path = tmp_path / 'review.json'
    path.write_text(json.dumps(review), encoding='utf-8')
    with pytest.raises(ValueError, match='AI review'):
        export_dataset(write_manifest(tmp_path, [source_entry(reviews=[str(path)])]), tmp_path / 'dataset')


def test_output_cannot_overwrite_inputs_or_an_existing_dataset(tmp_path):
    from backend.research.revit65_dataset import export_dataset
    manifest = write_manifest(tmp_path, [source_entry()])
    with pytest.raises(FileExistsError):
        export_dataset(manifest, tmp_path)
    assert hashlib.sha256(NATIVE.read_bytes()).hexdigest() == 'd04137a8cd6f90d9e3bc64a6dffd1dfb8fbda764d4de1806e44df1c2cd56b7a1'


def test_human_attestation_binds_decisions_without_circular_file_hashes(tmp_path):
    from backend.research.revit65_dataset import export_dataset
    decisions = [{'id': 'D25', 'status': 'scored', 'fraction': 0, 'points': 0, 'note': 'Human reviewed source sheets.', 'missing': []}]
    source = json.loads(AI_REVIEW.read_text(encoding='utf-8'))
    review = {key: source[key] for key in ('source_report_id', 'source_report_sha256', 'model_sha256', 'rubric_sha256')}
    review.update(schema='bim_insight_human_criterion_review_v1', reviewer_id='unit-test-expert', decisions=decisions,
                  expert_accepted=True, train_eligible=True, independent_test_eligible=True)
    decision_sha = hashlib.sha256(json.dumps(decisions, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    attestation = {**{key: review[key] for key in ('source_report_sha256', 'model_sha256', 'rubric_sha256', 'reviewer_id')},
                   'decisions_sha256': decision_sha, 'independent_of_ai': True, 'identity_verified': True, 'verified_by': 'unit-test-verifier'}
    record = tmp_path / 'attestation.json'
    record.write_text(json.dumps(attestation), encoding='utf-8')
    review['verification'] = {'record_file': str(record), 'record_sha256': hashlib.sha256(record.read_bytes()).hexdigest()}
    path = tmp_path / 'human.json'
    path.write_text(json.dumps(review), encoding='utf-8')
    result = export_dataset(write_manifest(tmp_path, [source_entry(reviews=[str(path)])]), tmp_path / 'dataset')
    assert result['label_counts'] == {'rule': 65, 'human': 1}
    assert result['training_ready'] is False
    assert result['independent_human_attested_label_count'] == 1
    assert result['independent_verified_answer_count'] == 0
    assert result['domain_accuracy'] is None


def test_cross_split_duplicate_prompts_are_excluded_and_block_readiness(tmp_path):
    from backend.research.revit65_dataset import export_dataset
    changed = variant(tmp_path)
    report = json.loads(changed.read_text(encoding='utf-8'))
    report['source'].update(document_version_guid='22222222-2222-2222-2222-222222222222', disk_version_guid='22222222-2222-2222-2222-222222222222')
    changed.write_text(json.dumps(report), encoding='utf-8')
    entries = [source_entry(split='train'), source_entry(changed, group_id='unrelated-fixture', origin_sha256='c' * 64, split='test')]
    result = export_dataset(write_manifest(tmp_path, entries), tmp_path / 'dataset')
    assert result['duplicate_cross_split_prompt_count'] == 65
    assert 'duplicate_prompt_across_splits' in result['blocked_reasons']
    assert result['prepared_split_counts']['train'] == 0 and result['prepared_split_counts']['test'] == 0
