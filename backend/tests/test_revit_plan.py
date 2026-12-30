import copy
import hashlib
import json

import pytest
from fastapi import HTTPException

from app.revit65_contract import validate_report
from app.revit_runtime import RevitStore, grade_record
from test_revit65 import candidate


def test_import_rejects_oversized_json_integer_with_a_validation_error(candidate):
    candidate['results'][0]['max_points'] = 10**4000
    with pytest.raises(HTTPException) as error:
        RevitStore.validate_upload(json.dumps(candidate).encode())
    assert error.value.status_code == 422


def test_plan21_import_keeps_canonical_checks_and_source_bytes(candidate):
    raw = {**candidate, 'schema_version': '2.1.0'}
    before = copy.deepcopy(raw)
    original, normalized = RevitStore.validate_upload(json.dumps(raw).encode())
    assert original == before and raw == before
    assert normalized['input_schema_version'] == '2.1.0'
    assert normalized['rubric_sha256'] == candidate['rubric_sha256']
    assert normalized['automatic_earned'] == 76.5
    assert len(normalized['criteria']) == 65
    forged = copy.deepcopy(raw)
    forged['results'][0]['points'] = 0
    with pytest.raises(HTTPException):
        RevitStore.validate_upload(json.dumps(forged).encode())


def test_plan_alias_does_not_accept_an_unrelated_legacy_contract(candidate):
    raw = {**candidate, 'schema_version': '2.1.0', 'format': 'some_other_bim_grader_schema'}
    with pytest.raises(HTTPException):
        RevitStore.validate_upload(json.dumps(raw).encode())


def test_template_absence_is_visible_without_rejecting_historical_self_checks(candidate):
    from app.revit_plan import assignment_conformance
    report = validate_report(candidate)
    state = assignment_conformance(candidate, report)
    assert state['template_verified'] is False
    assert state['scope_ready'] is False
    assert 'template_marker_missing' in state['issues']
    assert state['physical_scope_verified'] is False


def test_template_marker_binds_profile_source_and_selected_story_ids(candidate, monkeypatch):
    from app import revit_plan
    profile = {'id': 'BIM_INSIGHT_TWO_STORY_RVT2027_V1', 'version': '1.0.0',
               'marker_guid': 'f40e4cd4-a0ef-4837-aad2-e867f4d01651'}
    monkeypatch.setattr(revit_plan, 'load_template_profile', lambda: (profile, 'd'*64))
    candidate['assignment_context'] = {'schema': 'bim_insight_assignment_template_v1',
        'template_id': profile['id'], 'template_version': profile['version'], 'template_sha256': 'd'*64,
        'marker_guid': profile['marker_guid'], 'present': True, 'building_story_level_ids': ['100', '200'],
        'roof_level_id': '300', 'source_sha256': candidate['source']['sha256']}
    report = validate_report(candidate)
    state = revit_plan.assignment_conformance(candidate, report)
    assert state['template_verified'] and state['scope_ready']
    assert state['physical_scope_verified'] is False
    candidate['assignment_context']['source_sha256'] = 'f'*64
    assert not revit_plan.assignment_conformance(candidate, report)['template_verified']


def test_building_story_is_a_scored_observation_not_a_template_admission_gate(candidate):
    from app import revit_plan
    profile, digest = revit_plan.load_template_profile()
    candidate['assignment_context'] = {'schema': 'bim_insight_assignment_template_v1',
        'template_id': profile['id'], 'template_version': profile['version'], 'template_sha256': digest,
        'marker_guid': revit_plan.TEMPLATE_GUID, 'present': True, 'building_story_level_ids': ['100', '200'],
        'roof_level_id': '300', 'source_sha256': candidate['source']['sha256']}
    candidate['facts']['levels.building_story_count']['value'] = 4
    row = next(r for r in candidate['results'] if r['id'] == 'M01')
    row.update(measured=4, points=0, status='failed')
    candidate['automatic_earned'] -= row['max_points']
    report = validate_report(candidate)
    before = copy.deepcopy(report)
    state = revit_plan.assignment_conformance(candidate, report)
    assert state['template_verified'] and state['scope_ready']
    assert 'building_story_flags_not_two' not in state['issues']
    assert state['physical_scope_verified'] is False
    assert report == before and next(r for r in report['criteria'] if r['id'] == 'M01')['points'] == 0


def test_automatic_override_preserves_machine_observations_and_requires_source_evidence(candidate):
    original = validate_report(candidate)
    before = copy.deepcopy(original)
    overrides = [{'id': 'D01', 'points': 0, 'note': 'Đã đối chiếu RVT; hai view cùng một tầng.',
                  'evidence_ids': ['source:'+candidate['source']['sha256']]}]
    grade = grade_record(original, [], overrides)
    row = next(r for r in grade['criteria'] if r['id'] == 'D01')
    assert row['status'] == 'automatic_overridden' and row['points'] == 0
    assert row['override']['original_points'] == 2
    assert row['override']['original_status'] == 'passed'
    assert grade['automatic_overrides'] == overrides
    assert grade['summary']['earned'] == 74.5 and grade['summary']['total_points'] is None
    assert original == before


@pytest.mark.parametrize('patch', [
    {'id': 'D25'}, {'points': True}, {'points': 0.5}, {'note': ' '},
    {'evidence_ids': ['source:'+'f'*64]}, {'evidence_ids': ['D01']}, {'evidence_ids': []},
])
def test_invalid_overrides_are_rejected(candidate, patch):
    payload = {'id': 'D01', 'points': 0, 'note': 'Đối chiếu toàn bộ RVT nguồn đã lưu.',
               'evidence_ids': ['source:'+candidate['source']['sha256']]}
    with pytest.raises(HTTPException) as error:
        grade_record(validate_report(candidate), [], [{**payload, **patch}])
    assert error.value.detail == 'revit_automatic_override_invalid'


def test_duplicate_automatic_override_is_rejected(candidate):
    payload = {'id': 'D01', 'points': 0, 'note': 'Đối chiếu RVT nguồn và vị trí view.',
               'evidence_ids': ['source:'+candidate['source']['sha256']]}
    with pytest.raises(HTTPException):
        grade_record(validate_report(candidate), [], [payload, payload])
