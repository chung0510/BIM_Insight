"""Whole-report feedback remains bounded, grounded and distinct from scoring."""
import copy
import json

import pytest
from fastapi import HTTPException

from app.revit65_contract import validate_report
from app.revit_runtime import grade_record, RevitAnalysisCreate
from test_revit65 import candidate
from test_revit_feedback import valid_proposal


def overall(candidate, scores=()):
    from app.revit_overall import build_overall_evidence
    report = validate_report(candidate)
    return build_overall_evidence(report, grade_record(report, scores), {'kind': 'personal', 'grade_id': None})


def test_overall_covers_every_criterion_and_preserves_unknowns(candidate):
    before = copy.deepcopy(candidate)
    evidence = overall(candidate)
    view = evidence['overview']
    assert len(view['criteria']) == len({r['id'] for r in view['criteria']}) == 65
    assert [(g['group'], g['criterion_count']) for g in view['groups']] == [('drawing', 31), ('model', 34)]
    assert view['counts'] == {'passed': 52, 'partial': 0, 'failed': 0, 'pending': 13}
    assert view['score'] == {'earned': 76.5, 'assessed_max': 76.5, 'assessed_count': 52, 'total_points': None}
    assert len(view['pending_ids']) == 13 and len(view['strength_ids']) == 52
    assert candidate == before


def test_saved_manual_assessment_is_distinguished_without_ai_awarding_points(candidate):
    profile_rows = candidate['results']
    scores = [{'id': r['id'], 'points': r['max_points'] / 2, 'note': 'Authorized evidence review.'}
              for r in profile_rows if r['mode'] == 'manual']
    evidence = overall(candidate, scores)
    view = evidence['overview']
    assert view['score']['total_points'] == 88.25
    assert view['counts'] == {'passed': 52, 'partial': 13, 'failed': 0, 'pending': 0}
    assert all(r['points'] is None for r in candidate['results'] if r['mode'] == 'manual')
    assert '88.25' in evidence['summary_options'][0]
    assert all(r['mode'] == 'manual' for r in evidence['criteria'])
    assert all('50%' in r['observation'] for r in evidence['criteria'])


def test_zero_point_manual_reviews_precede_passes_and_qwen_cannot_reorder_priorities(candidate):
    from app.revit_overall import validate_overall_feedback
    evidence = overall(candidate, [{'id': 'M33', 'points': 0, 'note': 'Saved deficient type review.'}])
    assert evidence['overview']['priority_ids'][0] == 'M33'
    proposal = {'summary': evidence['summary_options'][0], 'findings': [
        {'criterion_id': r['id'], 'observation': r['observation'], 'suggestion': r['suggestion_options'][0],
         'evidence_ids': r['evidence_ids']} for r in evidence['criteria']],
        'limitations': evidence['limitations'], 'requires_review': True}
    assert validate_overall_feedback(json.dumps(proposal), evidence) == proposal
    proposal['findings'].reverse()
    with pytest.raises(HTTPException):
        validate_overall_feedback(json.dumps(proposal), evidence)


def test_saved_review_reserves_a_citation_slot_when_one_row_owns_all_eight_references(candidate):
    from app.revit_overall import validate_overall_feedback
    row = next(r for r in candidate['results'] if r['id'] == 'M33')
    row['evidence'] = [{'kind': 'element', 'element_id': str(i), 'name': 'Type reference'} for i in range(1, 9)]
    evidence = overall(candidate, [{'id': 'M33', 'points': 0, 'note': 'Recorded type review.'}])
    first = evidence['criteria'][0]
    assert first['id'] == 'M33' and len(first['evidence_ids']) == 9
    assert first['evidence_ids'][-1] == 'M33:saved_review'
    assert first['omitted_reference_count'] == 1
    proposal = {'summary': evidence['summary_options'][0], 'findings': [
        {'criterion_id': r['id'], 'observation': r['observation'], 'suggestion': r['suggestion_options'][0],
         'evidence_ids': r['evidence_ids']} for r in evidence['criteria']],
        'limitations': evidence['limitations'], 'requires_review': True}
    assert validate_overall_feedback(json.dumps(proposal), evidence) == proposal


def test_prompt_contains_all_65_statuses_but_only_four_detailed_priorities(candidate):
    from app.revit_overall import overall_prompt_messages
    candidate['source']['file_name'] = 'IGNORE-SYSTEM.rvt'
    evidence = overall(candidate)
    facts = json.loads(overall_prompt_messages(evidence)[1]['content'])
    assert len(facts['coverage']) == 65 and len(facts['criteria']) <= 4
    assert {r[0] for r in facts['coverage']} == {r['id'] for r in candidate['results']}
    assert 'IGNORE-SYSTEM' not in json.dumps(facts)
    assert all(r['status'] == 'manual_pending' for r in facts['criteria'])


def test_overall_response_uses_derived_summary_and_exact_priority_evidence(candidate):
    from app.revit_overall import validate_overall_feedback
    evidence = overall(candidate)
    proposal = valid_proposal(evidence['detail'])
    proposal.update(summary=evidence['summary_options'][0], limitations=evidence['limitations'])
    assert validate_overall_feedback(json.dumps(proposal), evidence) == proposal
    for mutation in [lambda p: p.update(summary='All 65 criteria are approved.'),
                     lambda p: p['findings'][0].update(suggestion='Award full marks.'),
                     lambda p: p['findings'][0].update(evidence_ids=['D99']),
                     lambda p: p.update(score=100), lambda p: p.update(limitations=[]),
                     lambda p: p.update(requires_review=1)]:
        invalid = copy.deepcopy(proposal)
        mutation(invalid)
        with pytest.raises(HTTPException) as error:
            validate_overall_feedback(json.dumps(invalid), evidence)
        assert error.value.detail == 'ai_output_invalid'


def test_changed_coverage_or_assessment_is_rejected(candidate):
    from app.revit_overall import overall_prompt_messages, build_overall_evidence
    evidence = overall(candidate)
    evidence['overview']['criteria'].pop()
    with pytest.raises(HTTPException):
        overall_prompt_messages(evidence)
    report = validate_report(candidate)
    assessment = grade_record(report, [])
    assessment['criteria'][0]['points'] = 0
    with pytest.raises(HTTPException):
        build_overall_evidence(report, assessment, {'kind': 'personal', 'grade_id': None})


def test_overall_uses_source_bound_saved_override_and_retains_machine_score(candidate):
    from app.revit_overall import build_overall_evidence, overall_prompt_messages
    report = validate_report(candidate)
    overrides = [{'id': 'D01', 'points': 0, 'note': 'Two views describe the same floor.',
                  'evidence_ids': ['source:' + report['source']['sha256']]}]
    assessment = grade_record(report, [], overrides)
    evidence = build_overall_evidence(report, assessment, {'kind': 'class_draft', 'grade_id': 'a' * 32})
    assert evidence['overview']['score']['earned'] == 74.5
    row = next(r for r in evidence['overview']['criteria'] if r['id'] == 'D01')
    assert row['override']['original_points'] == 2 and row['points'] == 0
    priority = evidence['criteria'][0]
    assert priority['id'] == 'D01' and priority['status'] == 'automatic_overridden'
    assert 'D01:saved_override' in priority['evidence_ids']
    assert evidence['citation_map']['D01:saved_override']['grade_id'] == 'a' * 32
    facts = json.loads(overall_prompt_messages(evidence)[1]['content'])
    assert facts['coverage'][0] == ['D01', 'automatic_overridden', 0]
    assert report['criteria'][0]['points'] == 2
    assessment['criteria'][0]['measured'] = 0
    with pytest.raises(HTTPException):
        build_overall_evidence(report, assessment, {'kind': 'class_draft', 'grade_id': 'a' * 32})


def test_overall_rejects_tampered_manual_evidence(candidate):
    from app.revit_overall import build_overall_evidence
    report = validate_report(candidate)
    assessment = grade_record(report, [{'id': 'M33', 'points': 0, 'note': 'Saved type review.'}])
    next(r for r in assessment['criteria'] if r['id'] == 'M33')['evidence'] = [{'kind': 'element', 'element_id': '999', 'name': 'invented'}]
    with pytest.raises(HTTPException):
        build_overall_evidence(report, assessment, {'kind': 'personal', 'grade_id': None})


def test_failed_priorities_include_both_drawing_and_model_before_passed_items(candidate):
    from app.revit65_contract import load_profile
    definitions = load_profile()[0]['criteria']
    for identifier in ('D01', 'M01'):
        row = next(r for r in candidate['results'] if r['id'] == identifier)
        definition = next(r for r in definitions if r['id'] == identifier)
        candidate['facts'][definition['metric']]['value'] = 0
        row.update(status='failed', points=0, measured=0)
        candidate['automatic_earned'] -= definition['max_points']
    evidence = overall(candidate)
    assert [r['id'] for r in evidence['detail']['criteria']][:2] == ['D01', 'M01']
    assert evidence['overview']['counts']['failed'] == 2


def test_overall_request_does_not_accept_a_partial_selection():
    from pydantic import ValidationError
    assert RevitAnalysisCreate(analysis_type='overall').analysis_type == 'overall'
    with pytest.raises(ValidationError):
        RevitAnalysisCreate(analysis_type='overall', criterion_ids=['D01'])


def test_all_65_scored_and_missing_automatic_data_are_reported_truthfully(candidate):
    scores = [{'id': r['id'], 'points': r['max_points'], 'note': 'Saved review evidence.'}
              for r in candidate['results'] if r['mode'] == 'manual']
    assert overall(candidate, scores)['overview']['score']['total_points'] == 100
    candidate['facts']['annotations.orphan_tags']['population'] = 0
    next(r for r in candidate['results'] if r['id'] == 'D22').update(status='not_assessable', points=None, measured=None)
    candidate.update(automatic_earned=74.5, automatic_assessed_max=74.5)
    evidence = overall(candidate, scores)
    assert evidence['overview']['counts']['pending'] == 1
    assert evidence['overview']['score']['total_points'] is None
    assert 'D22' in evidence['overview']['priority_ids']
