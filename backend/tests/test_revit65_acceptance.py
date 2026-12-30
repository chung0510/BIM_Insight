"""Research acceptance must never turn delegated AI or building copies into human evidence."""
import copy
import csv
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / 'data/datasets/revit65_corpus_2026-11-23/manifest.json'
RUBRIC = '81e23e778541b2f0023c1303e99e2b4cc3823c11ff2921b49d3b23fca6c8727c'


def acceptance():
    assert importlib.util.find_spec('backend.research.revit65_acceptance') is not None, 'Acceptance module is not implemented'
    return importlib.import_module('backend.research.revit65_acceptance')


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
    return path


def source_manifest(tmp_path, *, duplicate=False, different_group=False, cross_split=False):
    original = json.loads(CORPUS.read_text(encoding='utf-8'))['sources'][0]
    report = json.loads(Path(original['report']).read_text(encoding='utf-8'))
    first = {**original, 'report': str(write_json(tmp_path / 'first.json', report)), 'reviews': []}
    entries = [first]
    if duplicate:
        second = copy.deepcopy(report)
        second['id'] = 'a' * 32
        second['source']['sha256'] = 'b' * 64
        second.pop('assignment_context', None)
        entries.append({**first, 'report': str(write_json(tmp_path / 'second.json', second)),
                        'source_rvt': None, 'variant': 'corrected',
                        'group_id': 'second-group' if different_group else first['group_id'],
                        'split': 'test' if cross_split else first['split']})
    return write_json(tmp_path / 'manifest.json', {'schema': 'bim_insight_revit65_dataset_manifest_v1', 'sources': entries})


def record(building='A', criterion='D01', points=2, **extra):
    return {'building_id': building, 'source_sha256': hashlib.sha256(building.encode()).hexdigest(),
            'report_sha256': hashlib.sha256((building + '-report').encode()).hexdigest(),
            'rubric_id': 'BIM_INSIGHT_ARCH_RVT2027_65_V1', 'rubric_version': '1.0.0',
            'rubric_sha256': RUBRIC, 'criterion_id': criterion, 'points': points, **extra}


def human(building='A', criterion='D01', points=2, rater='one', **extra):
    return record(building, criterion, points, rater_id=rater, role='expert', provenance='human',
                  status='scored', independent_of_ai=True, independent_of_other_rater=True,
                  blinded_to_predictions=True, blinded_to_other_rater=True,
                  identity_verified=True, verification_record_sha256='c' * 64, **extra)


def two_raters(building='A', criterion='D01', points=2):
    return [human(building, criterion, points, rater=rater) for rater in ('one', 'two')]


@pytest.mark.parametrize('reverse', [False, True])
def test_evaluation_cannot_count_a_saved_source_and_its_derived_origin_as_independent(reverse):
    first, second = record('A'), record('B')
    second['origin_sha256'] = first['source_sha256']
    predictions = [second, first] if reverse else [first, second]
    with pytest.raises(ValueError, match='lineage'):
        acceptance().evaluate_records(predictions, [], criterion_ids=['D01'])


def test_current_corpus_keeps_technical_and_official_acceptance_separate():
    result = acceptance().audit_manifest(CORPUS)
    assert result['source_count'] == result['original_building_count'] == 18
    assert result['split_counts'] == {'train': 10, 'validation': 4, 'test': 4}
    assert result['split_audit']['split_freeze_verified'] is True
    assert result['split_audit']['matches'] == []
    assert result['technical_valid_report_count'] == 18
    assert result['manual_unknown_count'] == 234
    assert result['declared_two_story_count'] == result['certified_two_story_count'] == 0
    assert result['building_story_count_range'] == [3, 8]
    assert result['independent_human_rater_count'] == result['approved_feedback_pair_count'] == 0
    assert result['gates']['official_training_ready'] is False
    assert result['gates']['public_release_ready'] is False
    assert result['existing_delegated_experiment']['prepared_split_counts'] == {'development': 0, 'train': 355, 'validation': 117, 'test': 127}
    assert result['existing_delegated_experiment']['domain_acceptance'] is False
    assert all(slot['status'] == 'missing' and slot['source_id'] is None for slot in result['slots'])
    assert len([slot for slot in result['slots'] if slot['slot_id'].startswith('CAL-')]) == 5
    assert len([slot for slot in result['slots'] if slot['slot_id'].startswith('TEST-')]) == 20


@pytest.mark.parametrize('different_group', [False, True])
def test_original_and_derived_variant_cross_split_is_reported(tmp_path, different_group):
    result = acceptance().audit_manifest(source_manifest(tmp_path, duplicate=True, different_group=different_group, cross_split=True))
    assert result['original_building_count'] == 1
    assert result['split_audit']['valid'] is False
    assert any(issue['code'] == 'original_building_crosses_splits' for issue in result['issues'])


def test_same_document_with_different_origin_hash_stays_one_building(tmp_path):
    path = source_manifest(tmp_path, duplicate=True, different_group=True)
    manifest = json.loads(path.read_text(encoding='utf-8'))
    manifest['sources'][1]['origin_sha256'] = 'd' * 64
    write_json(path, manifest)
    result = acceptance().audit_manifest(path)
    assert result['original_building_count'] == 1
    assert result['split_audit']['claimed_building_groups'] == 2
    assert any(issue['code'] == 'same_building_multiple_group_ids' for issue in result['issues'])


def test_building_identity_is_stable_when_manifest_order_changes(tmp_path):
    path = source_manifest(tmp_path, duplicate=True)
    changed = json.loads(path.read_text(encoding='utf-8'))
    changed['sources'][1]['origin_sha256'] = 'e' * 64
    write_json(path, changed)
    first = acceptance().audit_manifest(path)['inventory'][0]['building_id']
    manifest = json.loads(path.read_text(encoding='utf-8'))
    manifest['sources'].reverse()
    write_json(path, manifest)
    assert acceptance().audit_manifest(path)['inventory'][0]['building_id'] == first


def test_changed_frozen_split_is_audited_against_the_saved_record(tmp_path):
    path = source_manifest(tmp_path)
    manifest = json.loads(path.read_text(encoding='utf-8'))
    source = manifest['sources'][0]
    freeze = write_json(tmp_path / 'freeze.json', {'assignments': {'case': {'group_id': source['group_id'],
        'split': 'test', 'original_sha256': source['origin_sha256'], 'report_sha256': hashlib.sha256(Path(source['report']).read_bytes()).hexdigest(),
        'source_sha256': json.loads(Path(source['report']).read_text(encoding='utf-8'))['source']['sha256']}}})
    manifest['split_freeze'] = {'record_file': str(freeze), 'record_sha256': hashlib.sha256(freeze.read_bytes()).hexdigest()}
    write_json(path, manifest)
    result = acceptance().audit_manifest(path)
    assert result['split_audit']['valid'] is False
    assert any(issue['code'] == 'split_freeze_assignment_mismatch' for issue in result['issues'])


def test_invalid_report_and_source_bytes_cannot_pass_technical_audit(tmp_path):
    path = source_manifest(tmp_path)
    manifest = json.loads(path.read_text(encoding='utf-8'))
    report_path = Path(manifest['sources'][0]['report'])
    report = json.loads(report_path.read_text(encoding='utf-8'))
    report['rubric_sha256'] = 'd' * 64
    write_json(report_path, report)
    result = acceptance().audit_manifest(path)
    assert result['technical_valid_report_count'] == 0
    assert any(issue['code'] == 'invalid_report' for issue in result['issues'])


def test_slots_cannot_relabel_a_training_building_as_independent_test(tmp_path):
    path = source_manifest(tmp_path)
    manifest = json.loads(path.read_text(encoding='utf-8'))
    manifest['acceptance_slots'] = [{'slot_id': 'TEST-001', 'source_id': 'source-001'}]
    write_json(path, manifest)
    result = acceptance().audit_manifest(path)
    slot = next(row for row in result['slots'] if row['slot_id'] == 'TEST-001')
    assert slot['status'] == 'blocked'
    assert 'not_independent_test_source' in slot['blocked_reasons']
    assert result['gates']['independent_test_buildings']['present'] == 0


def selected_manifest(tmp_path, *, split='calibration', used_for_development=False):
    path = source_manifest(tmp_path)
    manifest = json.loads(path.read_text(encoding='utf-8'))
    source = manifest['sources'][0]
    source['split'] = split
    source['rights']['allowed_uses'] = ['development', 'calibration', 'evaluation']
    slot = 'TEST-001' if split == 'test' else 'CAL-001'
    report = json.loads(Path(source['report']).read_text(encoding='utf-8'))
    frozen = {'schema': 'bim_insight_revit65_user_split_v1',
              'decision': {'approved_by': 'user', 'building_story_required': False, 'scope': 'dataset_membership_only'},
              'assignments': {'case': {'slot_id': slot, 'group_id': source['group_id'], 'split': split,
                  'origin_sha256': source['origin_sha256'], 'source_sha256': report['source']['sha256'],
                  'report_sha256': hashlib.sha256(Path(source['report']).read_bytes()).hexdigest()}}}
    record_path = write_json(tmp_path / 'selection.json', frozen)
    ref = {'record_file': str(record_path), 'record_sha256': hashlib.sha256(record_path.read_bytes()).hexdigest()}
    manifest.update(split_freeze=ref, dataset_selection=ref,
                    acceptance_slots=[{'slot_id': slot, 'source_id': 'source-001'}])
    source['acceptance'] = {'physical_scope_review': {'status': 'pending_full_brief'},
                            'previously_used_for_development': used_for_development,
                            'independent_test_eligible': split == 'test',
                            'test_freeze_record_sha256': ref['record_sha256']}
    write_json(path, manifest)
    return path


def test_user_selection_counts_calibration_without_converting_defects_to_grades(tmp_path):
    path = selected_manifest(tmp_path)
    report_path = Path(json.loads(path.read_text(encoding='utf-8'))['sources'][0]['report'])
    before = report_path.read_bytes()
    result = acceptance().audit_manifest(path)
    source = result['inventory'][0]
    assert source['building_story_count'] > 2
    assert source['certified_two_story'] is False
    assert result['slots'][0]['status'] == 'ready'
    assert result['slots'][0]['admission_basis'] == 'source_bound_user_selection'
    assert result['gates']['calibration_buildings']['present'] == 1
    assert result['manual_unknown_count'] == 13 and result['domain_accuracy'] is None
    assert result['expert_accepted'] is False and report_path.read_bytes() == before


@pytest.mark.parametrize('mutation', ['wrong_hash', 'wrong_origin', 'wrong_slot', 'wrong_policy', 'no_freeze'])
def test_user_selection_requires_exact_source_and_split_record(tmp_path, mutation):
    path = selected_manifest(tmp_path)
    manifest = json.loads(path.read_text())
    if mutation == 'wrong_hash':
        manifest['dataset_selection']['record_sha256'] = '0' * 64
    elif mutation == 'no_freeze':
        manifest.pop('split_freeze')
    else:
        record_path = Path(manifest['dataset_selection']['record_file'])
        record = json.loads(record_path.read_text())
        if mutation == 'wrong_origin':
            record['assignments']['case']['origin_sha256'] = '0' * 64
        elif mutation == 'wrong_slot':
            record['assignments']['case']['slot_id'] = 'CAL-002'
        else:
            record['decision']['building_story_required'] = True
        write_json(record_path, record)
        digest = hashlib.sha256(record_path.read_bytes()).hexdigest()
        manifest['dataset_selection']['record_sha256'] = digest
        manifest['split_freeze']['record_sha256'] = digest
    write_json(path, manifest)
    result = acceptance().audit_manifest(path)
    assert result['slots'][0]['status'] == 'blocked'
    assert any(row['code'] == 'dataset_selection_record_invalid' for row in result['issues'])


@pytest.mark.parametrize('used_for_development,expected', [(False, 'ready'), (True, 'blocked')])
def test_selected_test_still_requires_separation_from_development(tmp_path, used_for_development, expected):
    result = acceptance().audit_manifest(selected_manifest(tmp_path, split='test', used_for_development=used_for_development))
    slot = next(row for row in result['slots'] if row['slot_id'] == 'TEST-001')
    assert slot['status'] == expected
    assert result['gates']['independent_test_buildings']['present'] == (expected == 'ready')


def test_selected_calibration_still_rejects_wrong_source_bytes(tmp_path):
    path = selected_manifest(tmp_path)
    manifest = json.loads(path.read_text())
    manifest['sources'][0]['source_rvt'] = str(tmp_path / 'missing.rvt')
    write_json(path, manifest)
    result = acceptance().audit_manifest(path)
    assert result['slots'][0]['status'] == 'blocked'
    assert 'technical_source_verification_incomplete' in result['slots'][0]['blocked_reasons']


def test_selected_calibration_cannot_use_evaluation_only_permission(tmp_path):
    path = selected_manifest(tmp_path)
    manifest = json.loads(path.read_text(encoding='utf-8'))
    manifest['sources'][0]['rights']['allowed_uses'] = ['evaluation']
    write_json(path, manifest)
    result = acceptance().audit_manifest(path)
    assert result['slots'][0]['status'] == 'blocked'
    assert 'calibration_rights_not_approved' in result['slots'][0]['blocked_reasons']


def test_certified_physical_scope_does_not_depend_on_building_story_flags(tmp_path):
    from backend.app.revit_plan import load_template_profile, TEMPLATE_GUID
    path = source_manifest(tmp_path)
    manifest = json.loads(path.read_text())
    source = manifest['sources'][0]
    report_path = Path(source['report'])
    report = json.loads(report_path.read_text(encoding='utf-8'))
    profile, digest = load_template_profile()
    report['assignment_context'] = {'schema': 'bim_insight_assignment_template_v1', 'present': True,
        'template_id': profile['id'], 'template_version': profile['version'], 'template_sha256': digest,
        'marker_guid': TEMPLATE_GUID, 'building_story_level_ids': ['100', '200'], 'roof_level_id': '300',
        'source_sha256': report['source']['sha256']}
    write_json(report_path, report)
    source['acceptance'] = {'physical_scope_review': {'status': 'confirmed', 'matches_two_story_brief': True, 'record_sha256': 'c' * 64},
                            'template_review': {'status': 'confirmed', 'record_sha256': 'd' * 64}}
    write_json(path, manifest)
    result = acceptance().audit_manifest(path)
    assert result['inventory'][0]['building_story_count'] > 2
    assert result['inventory'][0]['certified_two_story'] is True


def test_incomplete_marker_cannot_certify_scope_when_story_flags_are_ignored(tmp_path):
    path = source_manifest(tmp_path)
    manifest = json.loads(path.read_text(encoding='utf-8'))
    source = manifest['sources'][0]
    report_path = Path(source['report'])
    report = json.loads(report_path.read_text(encoding='utf-8'))
    report['assignment_context'] = {'present': True, 'source_sha256': report['source']['sha256']}
    write_json(report_path, report)
    source['acceptance'] = {'physical_scope_review': {'status': 'confirmed', 'matches_two_story_brief': True, 'record_sha256': 'c' * 64},
                            'template_review': {'status': 'confirmed', 'record_sha256': 'd' * 64}}
    write_json(path, manifest)
    assert acceptance().audit_manifest(path)['inventory'][0]['certified_two_story'] is False


def test_missing_human_ratings_keep_all_accuracy_metrics_null():
    result = acceptance().evaluate_records([record()], [], criterion_ids=['D01'])
    assert result['mae_points'] is result['f1_micro'] is result['f1_macro'] is None
    assert result['icc_2_1']['value'] is None
    assert result['coverage']['prediction_scored_fraction'] == 1
    assert result['coverage']['independent_double_rated_fraction'] == 0
    assert 'missing_independent_double_ratings' in result['unmet_reasons']


@pytest.mark.parametrize('change', [
    {'provenance': 'ai_delegated'}, {'independent_of_ai': False},
    {'independent_of_other_rater': False}, {'blinded_to_predictions': False},
    {'blinded_to_other_rater': False}, {'identity_verified': False},
    {'verification_record_sha256': None}, {'role': 'student'},
])
def test_unverified_ai_or_unblinded_scoring_is_not_human_acceptance(change):
    ratings = two_raters()
    ratings[1].update(change)
    result = acceptance().evaluate_records([record()], ratings, criterion_ids=['D01'])
    assert result['mae_points'] is result['f1_micro'] is None
    assert result['coverage']['independent_double_rated_fraction'] == 0


def test_metrics_are_hand_checked_and_do_not_drop_unknown_predictions():
    predictions = [record('A', 'D01', 2), record('B', 'D01', 0), record('A', 'D02', 2), record('B', 'D02', 0)]
    ratings = [*two_raters('A', 'D01', 2), *two_raters('B', 'D01', 2), *two_raters('A', 'D02', 0), *two_raters('B', 'D02', 0)]
    before = copy.deepcopy((predictions, ratings))
    result = acceptance().evaluate_records(predictions, ratings, criterion_ids=['D01', 'D02'])
    assert result['mae_points'] == 1
    assert result['mae_fraction'] == 0.5
    assert result['f1_micro'] == 0.5
    assert result['f1_macro'] == pytest.approx(1 / 3)
    assert result['per_criterion']['D01']['f1'] == pytest.approx(2 / 3)
    assert result['per_criterion']['D02']['f1'] == 0
    assert result['score_mae_points'] == 2
    assert result['coverage']['complete_predicted_score_buildings'] == 2
    assert result['coverage']['complete_double_rated_score_buildings'] == 2
    assert (predictions, ratings) == before
    predictions[0]['points'] = None
    reduced = acceptance().evaluate_records(predictions, ratings, criterion_ids=['D01', 'D02'])
    assert reduced['coverage']['prediction_scored_fraction'] == 0.75
    assert reduced['coverage']['comparable_fraction'] == 0.75
    assert reduced['coverage']['complete_predicted_score_buildings'] == 1


def test_f1_is_undefined_when_no_positive_prediction_or_reference_exists():
    result = acceptance().evaluate_records([record(points=0)], two_raters(points=0), criterion_ids=['D01'])
    assert result['mae_points'] == 0
    assert result['f1_micro'] is result['f1_macro'] is None
    assert result['per_criterion']['D01']['f1_reason'] == 'no_positive_predictions_or_reference'


@pytest.mark.parametrize('change', [{'rubric_sha256': 'd' * 64}, {'source_sha256': 'd' * 64}, {'report_sha256': 'd' * 64}, {'points': float('nan')}, {'points': True}, {'points': 3}])
def test_evaluation_rejects_mismatched_bindings_and_invalid_points(change):
    ratings = two_raters()
    ratings[0].update(change)
    with pytest.raises(ValueError):
        acceptance().evaluate_records([record()], ratings, criterion_ids=['D01'])


def test_duplicate_rater_or_derived_snapshot_cannot_inflate_sample_size():
    with pytest.raises(ValueError, match='Duplicate rating'):
        acceptance().evaluate_records([record()], [*two_raters(), human()], criterion_ids=['D01'])
    variant = record(source_sha256='d' * 64)
    with pytest.raises(ValueError, match='original building'):
        acceptance().evaluate_records([record(), variant], two_raters(), criterion_ids=['D01'])


@pytest.mark.parametrize('reuse', ['source', 'origin'])
def test_same_source_or_original_lineage_cannot_be_renamed_as_another_building(reuse):
    first = record()
    second = record('B')
    if reuse == 'source':
        second['source_sha256'] = first['source_sha256']
    else:
        first['origin_sha256'] = second['origin_sha256'] = 'e' * 64
    with pytest.raises(ValueError, match='original building'):
        acceptance().evaluate_records([first, second], [], criterion_ids=['D01'])


def test_icc_absolute_agreement_penalizes_constant_rater_bias():
    result = acceptance().icc2_1([[1, 2], [2, 3], [3, 4]])
    assert result['value'] == pytest.approx(2 / 3)
    assert result['mean_squares'] == {'subjects': 2, 'raters': 1.5, 'error': 0}
    assert result['n'] == 3 and result['small_sample_warning'] is True
    assert acceptance().icc2_1([[0, 0], [1, 1], [2, 2]])['value'] == 1
    assert acceptance().icc2_1([[0, 2], [1, 1], [2, 0]])['value'] == pytest.approx(-3)


@pytest.mark.parametrize('values,reason', [([], 'fewer_than_two_buildings'), ([[1, 1]], 'fewer_than_two_buildings'), ([[1, 1], [1, 1]], 'zero_total_variance')])
def test_icc_explains_undefined_small_n_and_zero_variance(values, reason):
    result = acceptance().icc2_1(values)
    assert result['value'] is None and result['reason'] == reason


def test_public_payload_checks_reject_paths_and_secrets():
    check = acceptance().check_public_payload
    assert check({'metric': None, 'count': 18})['safe'] is True
    assert check({'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC4913118/'})['safe'] is True
    for payload in ({'note': r'D:\private\student.rvt'}, {'source_rvt': 'student.rvt'}, {'token': 'sb_secret_example'}, {'note': 'file:///private/source.rvt'}):
        assert check(payload)['safe'] is False


def test_export_templates_are_bound_unknown_and_cannot_overwrite(tmp_path):
    module = acceptance()
    output = tmp_path / 'acceptance'
    summary = module.export_acceptance(CORPUS, output)
    assert summary['domain_metrics']['mae_points'] is None
    assert summary['public_payload_checks']['safe'] is True
    assert summary['gates']['feedback_pairs']['required'] == 500
    assert summary['gates']['calibration_buildings']['required'] == 5
    assert summary['gates']['independent_test_buildings']['required'] == 20
    assert summary['gates']['independent_human_raters']['required'] == 2
    with (output / 'ratings-rater-1.csv').open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 25 * 65
    assert {row['criterion_id'] for row in rows} == {'D' + str(i).zfill(2) for i in range(1, 32)} | {'M' + str(i).zfill(2) for i in range(1, 35)}
    assert all(row['points'] == '' and row['status'] == 'pending' and row['provenance'] == 'human_pending' for row in rows)
    assert all(row['rubric_sha256'] == RUBRIC and row['rubric_version'] == '1.0.0' for row in rows)
    assert all('source_url' in row and 'license' in row and 'origin_sha256' in row for row in rows)
    with (output / 'corpus-ratings-rater-2.csv').open(encoding='utf-8-sig', newline='') as stream:
        corpus_rows = list(csv.DictReader(stream))
    assert len(corpus_rows) == 18 * 65
    assert all(row['source_sha256'] and row['report_sha256'] and row['origin_sha256'] for row in corpus_rows)
    assert not any('D:' + chr(92) in path.read_text(encoding='utf-8-sig') for path in output.iterdir() if path.suffix in ('.json', '.csv', '.jsonl'))
    before = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in output.iterdir()}
    with pytest.raises(FileExistsError):
        module.export_acceptance(CORPUS, output)
    assert before == {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in output.iterdir()}


def test_input_copies_are_inventory_only_not_independent_buildings(tmp_path):
    (tmp_path / 'one.rvt').write_bytes(b'same original building')
    (tmp_path / 'copy.rvt').write_bytes(b'same original building')
    result = acceptance().audit_input_files(tmp_path, [])
    assert result['file_count'] == 2 and result['unique_byte_hash_count'] == 1
    assert result['duplicate_byte_copy_count'] == 1
    assert result['certified_independent_building_count'] == 0


def test_audit_export_selects_one_snapshot_per_original_building(tmp_path):
    manifest = source_manifest(tmp_path, duplicate=True)
    result = acceptance().export_acceptance(manifest, tmp_path / 'output')
    assert result['source_count'] == 2 and result['original_building_count'] == 1
    assert result['domain_metrics']['coverage']['expected_original_buildings'] == 1
    assert len(result['evaluation_source_ids']) == 1


def test_cli_evaluate_reads_blank_two_rater_csv_without_inventing_metrics(tmp_path):
    import subprocess
    import sys
    write_json(tmp_path / 'predictions.json', {'records': [record()]})
    ratings = tmp_path / 'ratings.csv'
    rows = [human(points=None, rater=rater) for rater in ('one', 'two')]
    for row in rows:
        row.update(status='pending', provenance='human_pending')
    with ratings.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    result = subprocess.run([sys.executable, '-m', 'backend.research.revit65_acceptance', 'evaluate',
                             '--predictions', str(tmp_path / 'predictions.json'), '--ratings', str(ratings),
                             '--output', str(tmp_path / 'metrics.json')], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    metrics = json.loads((tmp_path / 'metrics.json').read_text(encoding='utf-8'))
    assert metrics['mae_points'] is metrics['icc_2_1']['value'] is None
