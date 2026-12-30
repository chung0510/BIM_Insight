import copy
import json
from uuid import uuid4

from app.ai import AiService, MODEL
from app.ai_adapter import model_provenance
from test_access import access_workspace, actors, headers
from test_classes import classroom, add_members
from test_revit65 import candidate
from test_revit_routes import ready, upload, task_and_submission


def test_new_assignment_requires_marked_template_but_allows_scored_mistakes(access_workspace, candidate, monkeypatch):
    from app import revit_plan
    profile={'id':revit_plan.TEMPLATE_ID,'version':'1.0.0','marker_guid':revit_plan.TEMPLATE_GUID}
    monkeypatch.setattr(revit_plan,'load_template_profile',lambda:(profile,'d'*64))
    client,_,_=access_workspace;ready(client);_,_,teacher,student=actors(client)
    room=add_members(client,teacher,classroom(client,teacher),student)
    created=client.post('/api/revit/assignments',headers=headers(teacher),json={
        'title':'Bài template chuẩn','instructions':'Nộp RVT và minh chứng theo bài.','class_id':room['id']})
    assert created.status_code==201,created.text
    assert created.json()['require_template'] is True
    path='/api/revit/assignments/'+created.json()['id']+'/submissions'
    unmarked=upload(client,student,candidate).json()
    denied=client.post(path,headers=headers(student),json={'id':uuid4().hex,'review_id':unmarked['id']})
    assert denied.status_code==422 and denied.json()['detail']=='revit_template_required'
    candidate['assignment_context']={'schema':'bim_insight_assignment_template_v1','present':True,
        'template_id':profile['id'],'template_version':'1.0.0','template_sha256':'d'*64,
        'marker_guid':profile['marker_guid'],'building_story_level_ids':['100','200'],'roof_level_id':'300',
        'source_sha256':candidate['source']['sha256']}
    candidate['facts']['levels.building_story_count']['value']=3
    next(r for r in candidate['results'] if r['id']=='M01').update(status='failed',measured=3,points=0)
    candidate['automatic_earned']-=2
    marked=upload(client,student,candidate).json()
    assert marked['assignment_conformance']['template_verified'] is True
    assert marked['assignment_conformance']['scope_ready'] is True
    assert marked['assignment_conformance']['physical_scope_verified'] is False
    assert marked['assignment_conformance']['building_story_count'] == 3
    m01=next(row for row in marked['criteria'] if row['id']=='M01')
    assert m01['status']=='failed' and m01['points']==0
    listed=client.get('/api/revit/reviews',headers=headers(student)).json()['items']
    assert next(r for r in listed if r['id']==marked['id'])['assignment_conformance']['template_verified'] is True
    assert next(r for r in listed if r['id']==unmarked['id'])['assignment_conformance']['template_verified'] is False
    allowed=client.post(path,headers=headers(student),json={'id':uuid4().hex,'review_id':marked['id']})
    assert allowed.status_code==201,allowed.text


def test_teacher_override_is_audited_and_student_cannot_apply_it(access_workspace,candidate):
    client,db,_=access_workspace;cloud=ready(client);_,_,teacher,student=actors(client)
    _,_,review,submission=task_and_submission(client,teacher,student,candidate)
    path='/api/revit/submissions/'+submission['id']+'/grade'
    payload={'id':uuid4().hex,'expected_revision':0,'manual_scores':[],
        'automatic_overrides':[{'id':'D01','points':0,'note':'Hai view đã đối chiếu đều cùng tầng.',
             'evidence_ids':['source:'+review['source_sha256']]}]}
    assert client.post(path,headers=headers(student),json=payload).status_code==403
    response=client.post(path,headers=headers(teacher),json=payload)
    assert response.status_code==200,response.text
    grade=response.json()
    assert grade['summary']['earned']==74.5 and grade['criteria'][0]['override']['original_points']==2
    assert cloud.reviews[review['id']]['validated']['criteria'][0]['points']==2
    assert len(cloud.grades[submission['id']])==1
    assert client.post(path,headers=headers(teacher),json=payload).json()['id']==grade['id']
    assert db.auth_audit.count_documents({'action':'revit_grade_saved'})>=1
