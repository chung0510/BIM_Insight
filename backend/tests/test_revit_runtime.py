import copy

import pytest
from fastapi import HTTPException

from app.revit_cloud import RevitCloudConfig, configured_revit_cloud
from app.revit_runtime import grade_record
from test_revit65 import candidate
from app.revit65_contract import validate_report


def test_runtime_cloud_rejects_non_supabase_and_does_not_expose_secret():
    with pytest.raises(ValueError):
        RevitCloudConfig(url='http://localhost:9000',secret_key='secret'*10)
    config=RevitCloudConfig(url='https://theyqrzfubixcclnxlpl.supabase.co',secret_key='sb_secret_'+'a'*40)
    assert 'a'*40 not in repr(config)


def test_packaged_backend_does_not_load_privileged_cloud_credentials(tmp_path,monkeypatch):
    import app.revit_cloud as cloud
    monkeypatch.setattr(cloud.sys,'frozen',True,raising=False)
    monkeypatch.setenv('BIM_SUPABASE_URL','https://theyqrzfubixcclnxlpl.supabase.co')
    monkeypatch.setenv('BIM_SUPABASE_SECRET_KEY','sb_secret_'+'a'*40)
    assert configured_revit_cloud(tmp_path) is None


def test_grade_anchors_recompute_without_altering_machine_rows(candidate):
    verified=validate_report(candidate)
    original=copy.deepcopy(verified)
    grade=grade_record(verified,[{'id':'M33','points':0.75,'note':'Dữ liệu type chưa nhất quán.'}])
    assert grade['summary']=={'earned':77.25,'assessed_max':78.,'assessed_count':53,'complete':False,'total_points':None}
    assert len(grade['criteria'])==65 and verified==original
    assert next(r for r in grade['criteria'] if r['id']=='M33')['status']=='manual_reviewed'


@pytest.mark.parametrize('scores',[
    [{'id':'D01','points':0,'note':'Cannot replace machine score'}],
    [{'id':'M33','points':0.3,'note':'Not an anchor'}],
    [{'id':'M33','points':True,'note':'Boolean is not a score'}],
    [{'id':'M33','points':float('nan'),'note':'Nonfinite'}],
    [{'id':'M33','points':1.5,'note':''}],
    [{'id':'M33','points':0,'note':'a'},{'id':'M33','points':1.5,'note':'b'}],
])
def test_invalid_manual_score_rejected(candidate,scores):
    with pytest.raises(HTTPException) as error:grade_record(validate_report(candidate),scores)
    assert error.value.status_code==422


def test_unknown_automatic_score_remains_null_after_all_manual_scores(candidate):
    candidate['facts']['annotations.orphan_tags'].update(population=0)
    next(r for r in candidate['results'] if r['id']=='D22').update(status='not_assessable',points=None,measured=None)
    candidate.update(automatic_earned=74.5,automatic_assessed_max=74.5)
    v=validate_report(candidate)
    scores=[{'id':r['id'],'points':r['max_points'],'note':'Đã đối chiếu minh chứng.'} for r in v['criteria'] if r['mode']=='manual']
    grade=grade_record(v,scores)
    assert grade['summary']['assessed_count']==64 and grade['summary']['total_points'] is None
    assert next(r for r in grade['criteria'] if r['id']=='D22')['points'] is None


def test_pending_manual_reason_survives_without_becoming_zero(candidate):
    grade=grade_record(validate_report(candidate),[{'id':'D27','points':None,'note':'Cần PDF đúng khổ để đánh giá.'}])
    pending=next(s for s in grade['manual_scores'] if s['id']=='D27')
    assert pending=={'id':'D27','points':None,'note':'Cần PDF đúng khổ để đánh giá.'}
    assert grade['summary']['assessed_count']==52


def test_personal_review_uses_delegated_notes_without_changing_machine_or_class_grade(candidate):
    from app.revit_runtime import RevitStore
    for row in candidate['results']:
        if row['mode']=='manual':
            row.update(status='manual_reviewed',points=row['max_points']/2,reviewer='AI theo ủy quyền',review_note='Đã đối chiếu minh chứng; chọn mốc 50%.')
    candidate['total_points']=88.25
    validated=validate_report(candidate)
    record={'id':'e'*32,'validated':validated,'files':[]}
    result=RevitStore.public_review(record)
    assert result['delegated_assessment']['summary']['total_points']==88.25
    assert result['delegated_assessment']['authority']=='user_delegated_review_v1'
    assert result['delegated_assessment']['expert_accepted'] is False
    assert result['summary']['total_points'] is None
    assert all(row['points'] is None for row in validated['criteria'] if row['mode']=='manual')


def test_missing_manual_evidence_does_not_become_a_pass_by_delegation(candidate):
    from app.revit_runtime import RevitStore
    result=RevitStore.public_review({'id':'e'*32,'validated':validate_report(candidate),'files':[]})
    assert result['delegated_assessment']['summary']['total_points'] is None
    assert result['delegated_assessment']['summary']['assessed_count']==52
