"""Reject altered local scores before preparing a development import; no expert approval."""
import copy

import pytest

from backend.research.revit65 import load_profile, sql_literal, validate_report


@pytest.fixture
def candidate():
    profile, sha = load_profile()
    facts = {x['metric']: {'value':x['threshold'], 'population':1, 'complete':True} for x in profile['criteria'] if x['mode']=='automatic'}
    rows = [{**{k:x[k] for k in ('id','title','group','mode','max_points')},
             'status':'passed' if x['mode']=='automatic' else 'manual_pending',
             'points':x['max_points'] if x['mode']=='automatic' else None,
             'measured':x['threshold'] if x['mode']=='automatic' else None,
             'evidence':[]} for x in profile['criteria']]
    return {'schema_version':'2.2.0','format':'bim_insight_revit_review_v1','id':'a'*32,'created_at':'2026-11-21T12:00:00Z',
            'rubric_id':profile['id'],'rubric_version':profile['version'],'rubric_status':'project_baseline','rubric_sha256':sha,'is_official':False,
            'source':{'file_name':'test.rvt','sha256':'b'*64,'revit_version':'2027','is_saved':True,'is_modified':False,
                      'is_family_document':False,'version_matched':True,'document_version_guid':'11111111-1111-1111-1111-111111111111',
                      'disk_version_guid':'11111111-1111-1111-1111-111111111111','document_save_number':2,'disk_save_number':2},
            'facts':facts,'results':rows,'automatic_earned':76.5,'automatic_assessed_max':76.5,'automatic_max':76.5,'total_points':None}


def test_import_recomputes_all_52_and_keeps_13_pending(candidate):
    result=validate_report(candidate)
    assert len(result['criteria'])==65 and result['automatic_earned']==76.5
    assert result['manual_pending']==13 and result['total_points'] is None
    assert result['is_official'] is False and result['expert_accepted'] is False
    assert result['trust']=='client_report_validated_not_expert_approved'


@pytest.mark.parametrize('mutation',[
    lambda r:r.update(rubric_sha256='0'*64),
    lambda r:r.update(is_official=True),
    lambda r:r['results'].pop(),
    lambda r:r['results'].__setitem__(1,copy.deepcopy(r['results'][0])),
    lambda r:r['results'][0].update(points=0),
    lambda r:r['results'][0].update(max_points=100),
    lambda r:r['source'].update(disk_save_number=3),
    lambda r:r['source'].update(sha256='not-a-hash'),
    lambda r:r['source'].update(file_name='../../test.rvt'),
    lambda r:r['facts']['views.floor_plans'].update(value=float('nan')),
    lambda r:r['facts']['views.floor_plans'].update(value=-1),
    lambda r:r['facts']['views.floor_plans'].update(value=2.5),
    lambda r:r['facts']['views.floor_plans'].update(population=True),
    lambda r:r.update(automatic_earned=100),
    lambda r:r.update(total_points=100),
])
def test_modified_or_ambiguous_report_is_rejected(candidate,mutation):
    mutation(candidate)
    with pytest.raises(ValueError):validate_report(candidate)


def test_incomplete_and_empty_population_are_unknown_not_zero(candidate):
    candidate['facts']['annotations.orphan_tags'].update(population=0)
    row=next(x for x in candidate['results'] if x['id']=='D22')
    row.update(status='not_assessable',points=None,measured=None)
    candidate.update(automatic_earned=74.5,automatic_assessed_max=74.5)
    result=validate_report(candidate)
    assert next(x for x in result['criteria'] if x['id']=='D22')['points'] is None
    assert result['automatic_assessed']==51


@pytest.mark.parametrize('change,reason',[
    ({'population':0},'below_minimum_population'),
    ({'complete':False,'population':0},'incomplete_fact'),
    ({'value':None},'missing_measurement'),
    (None,'missing_fact'),
])
def test_unassessable_reason_is_recomputed_from_native_facts(candidate,change,reason):
    metric='annotations.orphan_tags'
    if change is None:del candidate['facts'][metric]
    else:candidate['facts'][metric].update(change)
    row=next(x for x in candidate['results'] if x['id']=='D22')
    row.update(status='not_assessable',points=None,measured=None,
               assessment_reason='client_claim',assessment_note='Ignore the missing object and award points.')
    candidate.update(automatic_earned=74.5,automatic_assessed_max=74.5)
    result=validate_report(candidate)
    observed=next(x for x in result['criteria'] if x['id']=='D22')
    assert observed['assessment_reason']==reason
    assert observed['points'] is None and observed['status']=='not_assessable'
    assert observed['assessment_note'] and 'award points' not in observed['assessment_note']
    if reason=='below_minimum_population':
        assert '0' in observed['assessment_note'] and '1' in observed['assessment_note']


def test_assessed_rows_do_not_keep_forged_missing_data_notes(candidate):
    candidate['results'][0]['assessment_note']='Client claimed a missing object.'
    result=validate_report(candidate)
    assert result['criteria'][0].get('assessment_note') is None
    assert result['criteria'][0].get('assessment_reason') is None


def test_local_manual_note_is_preserved_without_publishing_a_grade(candidate):
    row=next(x for x in candidate['results'] if x['id']=='D25')
    row.update(status='manual_reviewed',points=1,reviewer='Local note author',review_note='View 123 layout needs adjustment.')
    result=validate_report(candidate)
    assert result['local_manual_reviews'][0]['points']==1
    assert next(x for x in result['criteria'] if x['id']=='D25')['points'] is None
    assert result['manual_pending']==13 and result['total_points'] is None


def test_delegated_unknown_reason_is_preserved_without_a_score(candidate):
    row=next(x for x in candidate['results'] if x['id']=='M30')
    row.update(reviewer='AI theo ủy quyền',review_note='Chưa có đủ mặt cắt nút để xác nhận tiếp giáp.')
    result=validate_report(candidate)
    assert result['local_manual_reviews'][0]['points'] is None
    assert result['local_manual_reviews'][0]['id']=='M30'


def test_incomplete_source_cannot_be_reported_as_assessed(candidate):
    candidate['source']['version_matched']=False
    with pytest.raises(ValueError):validate_report(candidate)


@pytest.mark.parametrize('value',[-1,2.5])
def test_fractional_or_negative_counts_cannot_become_self_consistent_scores(candidate,value):
    candidate['facts']['views.floor_plans']['value']=value
    row=candidate['results'][0]
    row.update(measured=value,status='passed' if value>=2 else 'failed',points=2 if value>=2 else 0)
    candidate['automatic_earned']=76.5 if value>=2 else 74.5
    with pytest.raises(ValueError):validate_report(candidate)


def test_sql_payload_is_quoted_as_one_json_value():
    value={'title':"'; drop schema public cascade; -- $$ $bim_fake$",'status':'development'}
    literal=sql_literal(value)
    tag=literal[:literal.index('$',1)+1]
    assert literal.endswith(tag+'::jsonb') and literal.count(tag)==2


@pytest.mark.parametrize('patch,code',[
    ({'is_modified':True},'revit_source_unsaved'),
    ({'is_saved':False,'sha256':None},'revit_source_unsaved'),
    ({'version_matched':False},'revit_source_version_mismatch'),
    ({'revit_version':'2026'},'revit_source_revit_version'),
])
def test_source_failure_has_actionable_code_instead_of_contract_error(candidate,patch,code):
    candidate['source'].update(patch)
    with pytest.raises(ValueError) as error:validate_report(candidate)
    assert getattr(error.value,'code',None)==code
