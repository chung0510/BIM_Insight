import copy
import hashlib
import json
from threading import Lock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from test_access import access_workspace, actors, headers
from test_classes import classroom, add_members
from test_revit65 import candidate


class CloudFixture:
    """Deterministic storage fixture; hosted SQL is verified separately."""
    def __init__(self):self.reviews={};self.grades={};self.feedback=[];self.lock=Lock()
    def rpc(self,operation,p=None):
        p=p or {}
        with self.lock:
            if operation=='ping':return {'ready':True}
            if operation=='review_put':
                r=copy.deepcopy(p['record']);self.reviews.setdefault(r['id'],r);return self.reviews[r['id']]
            if operation=='review_get':
                r=self.reviews.get(p['id']);return copy.deepcopy(r) if r and r['owner_key']==p['owner_key'] else None
            if operation=='reviews_list':
                items=[copy.deepcopy(r) for r in self.reviews.values() if r['owner_key']==p['owner_key']]
                return {'items':items[p['offset']:p['offset']+p['limit']],'total':len(items),'offset':p['offset'],'limit':p['limit']}
            if operation=='grade_put':
                r=copy.deepcopy(p['record']);rows=self.grades.setdefault(r['submission_id'],[])
                old=next((g for g in rows if g['id']==r['id']),None)
                if old:
                    if {k:v for k,v in old.items() if k!='created_at'}!={k:v for k,v in r.items() if k!='created_at'}:raise HTTPException(409,'revit_grade_conflict')
                    return old
                if len(rows)!=p['expected_revision']:raise HTTPException(409,'revit_grade_conflict')
                if any(g['published'] for g in rows) and not r['published']:raise HTTPException(409,'revit_published_draft_forbidden')
                rows.append(r);return copy.deepcopy(r)
            if operation=='grade_get':
                rows=[g for g in self.grades.get(p['submission_id'],[]) if g['owner_key']==p['owner_key'] and (not p['published_only'] or g['published'])]
                return copy.deepcopy(rows[-1]) if rows else None
            if operation=='grades_latest':
                result={}
                for key in p['submission_ids']:
                    rows=[g for g in self.grades.get(key,[]) if not p['published_only'] or g['published']]
                    if rows:result[key]=copy.deepcopy(rows[-1])
                return result
            if operation=='analysis_put':self.feedback.append(copy.deepcopy(p['record']));return p['record']
            if operation=='analyses_list':
                rows=[r for r in self.feedback if r['review_id']==p['review_id'] and r['reviewer_key']==p['reviewer_key'] and r['scope']==p['scope']]
                return {'items':rows,'total':len(rows),'offset':p['offset'],'limit':p['limit']}
        raise AssertionError(operation)


def ready(client):
    cloud=CloudFixture();client.app.state.revit.cloud=cloud;return cloud


def runtime_revit_adapter(tmp_path):
    """Pinned metadata for mocked inference; this is not a deployable adapter."""
    from app.ai import MODEL
    from app.ai_adapter import PEFT_VERSION
    report=tmp_path/'training.json'
    report.write_text(json.dumps({'selection':{'train':{'selected_examples':1}},
                                 'selected_optimizer_step':1,
                                 'processed_case_ids_per_update':[['runtime-fixture:D01']]}),encoding='utf-8')
    return {'directory':'revit-adapter','base_model_id':MODEL['model_id'],'base_revision':MODEL['revision'],
            'peft_version':PEFT_VERSION,'files':{'adapter_config.json':'a'*64,'adapter_model.safetensors':'b'*64},
            'scope':'revit65_feedback_v1','training_report':str(report),
            'training_report_sha256':hashlib.sha256(report.read_bytes()).hexdigest()}


@pytest.mark.parametrize('repair',[False,True])
def test_grounded_feedback_retries_invented_counts_without_saving_invalid_analysis(access_workspace,candidate,monkeypatch,repair):
    from app.ai import AiService
    client,_,_=access_workspace;cloud=ready(client);_,user,_,_=actors(client)
    review=upload(client,user,candidate).json();before=copy.deepcopy(cloud.reviews)
    monkeypatch.setattr(AiService,'require_runtime',lambda self:None)
    attempts=[]
    async def infer(self,request,messages,*args,**kwargs):
        facts=json.loads(messages[1]['content']);attempts.append(messages)
        proposal={'summary':facts['summary_options'][0],
                  'findings':[{'criterion_id':r['id'],'observation':r['observation'],
                               'suggestion':r['suggestion_options'][0],'evidence_ids':r['evidence_ids']} for r in facts['criteria']],
                  'limitations':facts['limitations'],'requires_review':True}
        if not repair or len(attempts)==1:proposal['findings'][0]['observation']='Có 999 mặt cắt được đặt lên Sheet; yêu cầu ít nhất 2.'
        return {'text':json.dumps(proposal,ensure_ascii=False),
                'metrics':{'input_tokens':1000,'output_tokens':400,'elapsed_seconds':1.,'weights_verified':True}}
    monkeypatch.setattr(AiService,'infer',infer)
    response=client.post('/api/revit/reviews/'+review['id']+'/analysis',headers=headers(user),json={'criterion_ids':['D13'],'model_mode':'base'})
    assert len(attempts)==2
    assert response.status_code==(200 if repair else 422),response.text
    assert len(cloud.feedback)==(1 if repair else 0)
    assert cloud.reviews==before and cloud.grades=={}


@pytest.mark.parametrize('change',[None,'logout','grade'])
def test_overall_qwen_uses_all_65_base_history_and_rechecks_saved_grade(access_workspace,candidate,monkeypatch,change):
    from app.ai import AiService, MODEL
    from app.ai_adapter import model_provenance
    client,database,_=access_workspace;cloud=ready(client)
    _,_,teacher,student=actors(client)
    _,_,review,submission=task_and_submission(client,teacher,student,candidate)
    path='/api/revit/submissions/'+submission['id']+'/analysis'
    monkeypatch.setattr(AiService,'require_runtime',lambda self:None)
    async def infer(self,request,messages,input_limit,output_limit,*,use_adapter=False):
        assert use_adapter is False
        facts=json.loads(messages[1]['content'])
        assert len(facts['coverage'])==65 and len(facts['criteria'])<=4
        if change=='logout':database.auth_sessions.delete_many({'user_id':teacher['user']['id']})
        if change=='grade':cloud.grades[submission['id']]=[{'id':'f'*32,'owner_key':cloud.reviews[review['id']]['owner_key'],'published':False,'manual_scores':[]}]
        return {'text':json.dumps({'summary':facts['summary_options'][0],
                'findings':[{'criterion_id':r['id'],'observation':r['observation'],
                             'suggestion':r['suggestion_options'][0],'evidence_ids':r['evidence_ids']} for r in facts['criteria']],
                'limitations':facts['limitations'],'requires_review':True}),
                'model':model_provenance(MODEL,None),
                'metrics':{'input_tokens':2500,'output_tokens':900,'elapsed_seconds':1.,'weights_verified':True}}
    monkeypatch.setattr(AiService,'infer',infer)
    result=client.post(path,headers=headers(teacher),json={'analysis_type':'overall'})
    if change:
        assert result.status_code==(401 if change=='logout' else 409),result.text
        assert not cloud.feedback
    else:
        assert result.status_code==200,result.text
        value=result.json()
        assert value['analysis_type']=='overall' and value['overview']['criterion_count']==65
        assert value['overview']['assessment']['kind']=='class_ungraded'
        assert value['overview']['score']['total_points'] is None
        assert value['model']['fine_tuned'] is False
        assert client.get(path,headers=headers(teacher)).json()['items'][0]['overview']==value['overview']
        assert cloud.grades=={}
        assert client.post(path,headers=headers(student),json={'analysis_type':'overall'}).status_code==403


def test_personal_overall_preserves_delegated_scores_and_other_users_privacy(access_workspace,candidate,monkeypatch):
    from app.ai import AiService
    client,_,_=access_workspace;cloud=ready(client)
    admin,user,_,_=actors(client)
    for r in candidate['results']:
        if r['mode']=='manual':r.update(status='manual_reviewed',points=r['max_points']/2,reviewer='AI theo ủy quyền',review_note='Saved evidence, delegated review.')
    candidate['total_points']=88.25
    review=upload(client,user,candidate).json()
    monkeypatch.setattr(AiService,'require_runtime',lambda self:None)
    async def infer(self,request,messages,*args,**kwargs):
        facts=json.loads(messages[1]['content'])
        assert facts['overall']['score']['total_points']==88.25
        return {'text':json.dumps({'summary':facts['summary_options'][0],
                'findings':[{'criterion_id':r['id'],'observation':r['observation'],'suggestion':r['suggestion_options'][0],'evidence_ids':r['evidence_ids']} for r in facts['criteria']],
                'limitations':facts['limitations'],'requires_review':True}),
                'metrics':{'input_tokens':2500,'output_tokens':900,'elapsed_seconds':1.,'weights_verified':True}}
    monkeypatch.setattr(AiService,'infer',infer)
    path='/api/revit/reviews/'+review['id']+'/analysis'
    assert client.post(path,headers=headers(admin),json={'analysis_type':'overall'}).status_code==404
    result=client.post(path,headers=headers(user),json={'analysis_type':'overall'})
    assert result.status_code==200,result.text
    assert result.json()['overview']['score']['total_points']==88.25
    assert result.json()['overview']['counts']['partial']==13
    assert len(cloud.feedback)==1 and cloud.grades=={}


def test_report_preflight_checks_source_before_cloud_or_large_upload(access_workspace,candidate):
    client,_,_=access_workspace
    _,user,_,_=actors(client)
    candidate['source']['is_modified']=True
    response=client.post('/api/revit/reviews/validate',headers=headers(user),files={'report':('review.json',json.dumps(candidate).encode(),'application/json')})
    assert response.status_code==422
    assert response.json()['detail']=='revit_source_unsaved'


def upload(client,actor,candidate,source=True):
    report=copy.deepcopy(candidate);data=b'synthetic RVT bytes for route/permission tests only'
    report['source']['sha256']=hashlib.sha256(data).hexdigest()
    if isinstance(report.get('assignment_context'),dict):report['assignment_context']['source_sha256']=report['source']['sha256']
    files=[('report',('report.json',json.dumps(report).encode(),'application/json'))]
    if source:files.append(('source',('test.rvt',data,'application/octet-stream')))
    return client.post('/api/revit/reviews/import',headers=headers(actor),files=files)


def task_and_submission(client,teacher,student,candidate):
    room=add_members(client,teacher,classroom(client,teacher),student)
    result=client.post('/api/revit/assignments',headers=headers(teacher),json={'title':'Nhà hai tầng -65 tiêu chí','instructions':'Đối chiếu nguồn và minh chứng.','class_id':room['id'],'require_template':False})
    assert result.status_code==201,result.text
    task=result.json();review=upload(client,student,candidate).json()
    submitted=client.post(f"/api/revit/assignments/{task['id']}/submissions",headers=headers(student),json={'id':uuid4().hex,'review_id':review['id']})
    assert submitted.status_code==201,submitted.text
    return room,task,review,submitted.json()


def test_revit_routes_require_current_auth_and_import_is_owner_private(access_workspace,candidate):
    client,database,_=access_workspace;ready(client)
    admin,user,teacher,student=actors(client)
    state=client.get('/api/revit/status',headers=headers(user)).json()
    assert state['mode']=='backend_service'
    assert state['ai']['fine_tuned'] is False and state['ai']['adapter_scope'] is None
    assert state['ai']['input_token_limit']==4096 and state['ai']['output_token_limit']==1536
    assert client.get('/api/revit/profile').status_code==401
    for actor in [admin,user,teacher,student]:
        profile=client.get('/api/revit/profile',headers=headers(actor))
        assert profile.status_code==200 and len(profile.json()['criteria'])==65
    imported=upload(client,student,candidate)
    assert imported.status_code==201,imported.text
    row=imported.json();assert row['source_matched'] and len(row['criteria'])==65 and row['summary']['manual_pending']==13
    assert 'relative' not in json.dumps(row) and 'raw_report' not in row and 'owner_key' not in row
    assert upload(client,student,candidate).json()['id']==row['id']
    for actor in [admin,user,teacher]:assert client.get('/api/revit/reviews/'+row['id'],headers=headers(actor)).status_code==404
    assert client.get('/api/revit/reviews',headers=headers(user)).json()['total']==0
    source=next(f for f in row['files'] if f['kind']=='rvt')
    assert client.get(f"/api/revit/reviews/{row['id']}/files/{source['id']}",headers=headers(student)).content==b'synthetic RVT bytes for route/permission tests only'
    assert client.get(f"/api/revit/reviews/{row['id']}/files/{source['id']}",headers=headers(user)).status_code==404
    assert database.revit_assignments.count_documents({})==0


def test_class_submission_draft_partial_publish_and_no_unpublish(access_workspace,candidate):
    client,_,_=access_workspace;ready(client)
    admin,user,teacher,student=actors(client)
    room,task,review,submission=task_and_submission(client,teacher,student,candidate)
    path='/api/revit/submissions/'+submission['id']
    for actor in [admin,user]:assert client.get(path,headers=headers(actor)).status_code==403
    assert client.get(path,headers=headers(teacher)).status_code==200
    value={'id':uuid4().hex,'expected_revision':0,'published':False,'feedback':'Bổ sung hồ sơ.',
           'manual_scores':[{'id':'M33','points':0.75,'note':'Type cần thống nhất.'},{'id':'D27','points':None,'note':'Thiếu PDF đúng khổ.'}]}
    assert client.post(path+'/grade',headers=headers(student),json=value).status_code==403
    draft=client.post(path+'/grade',headers=headers(teacher),json=value)
    assert draft.status_code==200,draft.text
    assert draft.json()['summary']['total_points'] is None
    assert client.get(path,headers=headers(student)).json()['grade'] is None
    assert client.get('/api/revit/submissions',headers=headers(student)).json()['items'][0]['grade'] is None
    publish={**value,'id':uuid4().hex,'expected_revision':1,'published':True}
    result=client.post(path+'/grade',headers=headers(teacher),json=publish)
    assert result.status_code==200,result.text
    grade=client.get(path,headers=headers(student)).json()['grade']
    assert grade['published'] and grade['summary']['assessed_count']==53 and grade['summary']['total_points'] is None
    assert next(s for s in grade['manual_scores'] if s['id']=='D27')['note']=='Thiếu PDF đúng khổ.'
    assert client.post(path+'/grade',headers=headers(teacher),json=publish).status_code==200
    stale={**publish,'id':uuid4().hex,'feedback':'stale'}
    assert client.post(path+'/grade',headers=headers(teacher),json=stale).status_code==409
    rollback={**value,'id':uuid4().hex,'expected_revision':2}
    assert client.post(path+'/grade',headers=headers(teacher),json=rollback).status_code==409
    assert client.get(path+'/export',headers=headers(student)).json()['grade']['published']


def test_missing_source_cannot_submit_and_revoked_membership_blocks_access(access_workspace,candidate):
    client,database,_=access_workspace;ready(client)
    _,_,teacher,student=actors(client)
    room,task,_,record=task_and_submission(client,teacher,student,candidate)
    unbound=upload(client,student,candidate,source=False).json()
    result=client.post(f"/api/revit/assignments/{task['id']}/submissions",headers=headers(student),json={'id':uuid4().hex,'review_id':unbound['id']})
    assert result.status_code==422 and result.json()['detail']=='revit_source_required'
    database.practice_class_members.update_one({'class_id':room['id'],'student_id':student['user']['id']},{'$set':{'active':False}})
    assert client.get('/api/revit/submissions/'+record['id'],headers=headers(student)).status_code==404
    assert client.get('/api/revit/assignments',headers=headers(student)).json()['total']==0


def test_source_mismatch_and_machine_forgery_are_rejected(access_workspace,candidate):
    client,_,_=access_workspace;ready(client);_,_,_,student=actors(client)
    mismatch=client.post('/api/revit/reviews/import',headers=headers(student),files=[('report',('bad.json',json.dumps(candidate).encode(),'application/json')),('source',('bad.rvt',b'wrong source','application/octet-stream'))])
    assert mismatch.status_code==422 and mismatch.json()['detail']=='revit_source_mismatch'
    forged=copy.deepcopy(candidate);forged['results'][0]['points']=0
    rejected=client.post('/api/revit/reviews/import',headers=headers(student),files=[('report',('forged.json',json.dumps(forged).encode(),'application/json'))])
    assert rejected.status_code==422 and rejected.json()['detail']=='revit_report_invalid'


@pytest.mark.parametrize('with_adapter',[False, True])
@pytest.mark.parametrize('revocation',[None,'role','disabled','logout','class_owner'])
def test_revit_qwen_reauthenticates_before_persistence(access_workspace,candidate,monkeypatch,tmp_path,revocation,with_adapter):
    from app.ai import AiService, AiConfig, MODEL
    from app.ai_adapter import model_provenance
    client,database,_=access_workspace;cloud=ready(client)
    admin,_,teacher,student=actors(client)
    room,_,_,record=task_and_submission(client,teacher,student,candidate)
    settings=runtime_revit_adapter(tmp_path)
    client.app.state.revit.ai.config=AiConfig(python='python.exe',model_directory='base',revit_adapter=settings if with_adapter else None)
    monkeypatch.setattr(AiService,'require_runtime',lambda self:None)
    async def infer(self,request,messages,input_limit,output_limit,*,use_adapter=False):
        assert use_adapter == ('revit65' if with_adapter else False)
        facts=json.loads(messages[1]['content'])
        assert ('response_template' not in facts) is with_adapter
        assert facts['criteria'][0]['measured'] is not None
        assert 'threshold' in facts['criteria'][0]
        proposal={'summary':facts['summary_options'][0],'findings':[{'criterion_id':c['id'],'observation':c['observation'],'suggestion':c['suggestion_options'][0],'evidence_ids':c['evidence_ids']} for c in facts['criteria']],
                  'limitations':facts['limitations'],'requires_review':True}
        uid=teacher['user']['id']
        if revocation=='role':database.auth_users.update_one({'_id':uid},{'$set':{'role':'user'}})
        elif revocation=='disabled':database.auth_users.update_one({'_id':uid},{'$set':{'disabled':True}})
        elif revocation=='logout':database.auth_sessions.delete_many({'user_id':uid})
        elif revocation=='class_owner':database.practice_classes.update_one({'_id':room['id']},{'$set':{'teacher_id':admin['user']['id']}})
        return {'text':json.dumps(proposal,ensure_ascii=False),
                'model':model_provenance(MODEL,settings if with_adapter else None),
                'metrics':{'input_tokens':1000,'output_tokens':400,'elapsed_seconds':1.,'weights_verified':True,'adapter_verified':with_adapter}}
    monkeypatch.setattr(AiService,'infer',infer)
    result=client.post('/api/revit/submissions/'+record['id']+'/analysis',headers=headers(teacher),
                       json={'criterion_ids':['D01'],'model_mode':'experimental_adapter'} if with_adapter else {'criterion_ids':['D01','M33']})
    if revocation:
        assert result.status_code in {401,403,404},result.text
        assert cloud.feedback==[]
    else:
        assert result.status_code==200,result.text
        assert result.json()['model']['fine_tuned'] is with_adapter and len(cloud.feedback)==1
        detail=result.json()['guidance']
        from app.revit_guidance import VERSION
        assert detail['version']==VERSION
        assert [row['id'] for row in detail['criteria']]==(['D01'] if with_adapter else ['D01','M33'])
        assert all(row['fix_steps'] and row['verification'] for row in detail['criteria'])
        assert all('points' not in finding for finding in result.json()['proposal']['findings'])
        path='/api/revit/submissions/'+record['id']+'/analysis'
        history=client.get(path,headers=headers(teacher))
        assert history.status_code==200,history.text
        assert history.json()['items'][0]['id']==result.json()['id']
        assert history.json()['items'][0]['guidance']==detail
        for actor in [admin,student]:assert client.get(path,headers=headers(actor)).status_code==403


def test_logout_during_post_inference_cloud_read_cannot_save(access_workspace,candidate,monkeypatch):
    from app.ai import AiService
    client,database,_=access_workspace;cloud=ready(client);_,user,_,_=actors(client)
    review=upload(client,user,candidate).json()
    monkeypatch.setattr(AiService,'require_runtime',lambda self:None)
    completed=False
    async def infer(self,request,messages,input_limit,output_limit,*,use_adapter=False):
        nonlocal completed
        facts=json.loads(messages[1]['content']);completed=True
        return {'text':json.dumps({'summary':facts['summary_options'][0],'findings':[{'criterion_id':c['id'],'observation':c['observation'],'suggestion':c['suggestion_options'][0],'evidence_ids':c['evidence_ids']} for c in facts['criteria']],
                'limitations':facts['limitations'],'requires_review':True}), 'metrics':{'input_tokens':1000,'output_tokens':400,'elapsed_seconds':1.,'weights_verified':True}}
    monkeypatch.setattr(AiService,'infer',infer)
    original=cloud.rpc
    def delayed(operation,p=None):
        result=original(operation,p)
        if completed and operation=='review_get':database.auth_sessions.delete_many({'user_id':user['user']['id']})
        return result
    monkeypatch.setattr(cloud,'rpc',delayed)
    result=client.post('/api/revit/reviews/'+review['id']+'/analysis',headers=headers(user),json={'criterion_ids':['D01']})
    assert result.status_code==401,result.text
    assert cloud.feedback==[]


@pytest.mark.parametrize('mode,ids,wrong_scope', [('auto',['D01','D02'],False), ('auto',['D01'],False),
                                                ('base',['D01'],False), ('experimental_adapter',['D01'],True)])
def test_revit_adapter_batch_falls_back_to_base_and_wrong_scope_never_saves(access_workspace,candidate,monkeypatch,tmp_path,mode,ids,wrong_scope):
    from app.ai import AiConfig, AiService, MODEL
    from app.ai_adapter import model_provenance
    client,_,_=access_workspace;cloud=ready(client);_,user,_,_=actors(client)
    review=upload(client,user,candidate).json()
    settings=runtime_revit_adapter(tmp_path)
    client.app.state.revit.ai.config=AiConfig(python='python.exe',model_directory='base',revit_adapter=settings)
    monkeypatch.setattr(AiService,'require_runtime',lambda self:None)
    async def infer(self,request,messages,input_limit,output_limit,*,use_adapter=False):
        assert use_adapter == ('revit65' if wrong_scope else False)
        facts=json.loads(messages[1]['content'])
        model=model_provenance(MODEL,settings if wrong_scope else None)
        if wrong_scope:model['adapter']['scope']='pair_feedback_pilot'
        return {'text':json.dumps({'summary':facts['summary_options'][0],
                'findings':[{'criterion_id':c['id'],'observation':c['observation'],
                             'suggestion':c['suggestion_options'][0],'evidence_ids':c['evidence_ids']} for c in facts['criteria']],
                'limitations':facts['limitations'],'requires_review':True}), 'model':model,
                'metrics':{'input_tokens':1000,'output_tokens':400,'elapsed_seconds':1.,'weights_verified':True,'adapter_verified':wrong_scope}}
    monkeypatch.setattr(AiService,'infer',infer)
    result=client.post('/api/revit/reviews/'+review['id']+'/analysis',headers=headers(user),
                       json={'criterion_ids':ids,'model_mode':mode})
    if wrong_scope:
        assert result.status_code==503 and cloud.feedback==[]
    else:
        assert result.status_code==200,result.text
        assert result.json()['model']['fine_tuned'] is False
        assert len(cloud.feedback)==1


@pytest.mark.parametrize('ids,configured',[(['D01','D02'],True),(['D01'],False)])
def test_experimental_adapter_is_opt_in_and_refused_when_it_cannot_run(access_workspace,candidate,monkeypatch,tmp_path,ids,configured):
    from app.ai import AiConfig, AiService
    client,_,_=access_workspace;cloud=ready(client);_,user,_,_=actors(client)
    review=upload(client,user,candidate).json()
    client.app.state.revit.ai.config=AiConfig(python='python.exe',model_directory='base',
                                              revit_adapter=runtime_revit_adapter(tmp_path) if configured else None)
    monkeypatch.setattr(AiService,'require_runtime',lambda self:None)
    async def infer(*_args,**_kwargs):raise AssertionError('Qwen must not run when the adapter cannot be used')
    monkeypatch.setattr(AiService,'infer',infer)
    result=client.post('/api/revit/reviews/'+review['id']+'/analysis',headers=headers(user),
                       json={'criterion_ids':ids,'model_mode':'experimental_adapter'})
    assert result.status_code==422 and result.json()['detail']=='revit_adapter_unavailable'
    assert cloud.feedback==[]
    status=client.get('/api/revit/status',headers=headers(user)).json()['ai']
    assert status['adapter_default'] is False and status['adapter_status']==('experimental' if configured else None)


@pytest.mark.parametrize('revocation',['logout','role','disabled','class_owner'])
def test_grade_rechecks_permission_after_cloud_read(access_workspace,candidate,monkeypatch,revocation):
    client,database,_=access_workspace;cloud=ready(client)
    admin,_,teacher,student=actors(client)
    room,_,_,record=task_and_submission(client,teacher,student,candidate)
    original=cloud.rpc
    def delayed(operation,p=None):
        result=original(operation,p)
        if operation=='review_get':
            uid=teacher['user']['id']
            if revocation=='logout':database.auth_sessions.delete_many({'user_id':uid})
            elif revocation=='role':database.auth_users.update_one({'_id':uid},{'$set':{'role':'user'}})
            elif revocation=='disabled':database.auth_users.update_one({'_id':uid},{'$set':{'disabled':True}})
            elif revocation=='class_owner':database.practice_classes.update_one({'_id':room['id']},{'$set':{'teacher_id':admin['user']['id']}})
        return result
    monkeypatch.setattr(cloud,'rpc',delayed)
    result=client.post('/api/revit/submissions/'+record['id']+'/grade',headers=headers(teacher),json={
        'id':uuid4().hex,'expected_revision':0,'published':True,'feedback':'Technical permission regression.',
        'manual_scores':[{'id':'D27','points':None,'note':'Pending PDF evidence.'}]})
    assert result.status_code in {401,403,404},result.text
    assert not cloud.grades


def test_rule_feedback_is_instant_unsaved_and_needs_no_ai_runtime(access_workspace,candidate,monkeypatch):
    from app.ai import AiService
    client,_,_=access_workspace;cloud=ready(client);_,user,teacher,student=actors(client)
    review=upload(client,user,candidate).json()
    async def no_model(*args,**kwargs):raise AssertionError('rule feedback must not call Qwen')
    monkeypatch.setattr(AiService,'infer',no_model)
    path='/api/revit/reviews/'+review['id']+'/rule-feedback'
    result=client.post(path,headers=headers(user),json={'criterion_ids':['D13','M33']})
    assert result.status_code==200,result.text
    value=result.json()
    assert value['persisted'] is False and value['model']['kind']=='rule' and value['model']['fine_tuned'] is False
    assert [f['criterion_id'] for f in value['proposal']['findings']]==['D13','M33']
    assert [r['id'] for r in value['guidance']['criteria']]==['D13','M33']
    assert value['proposal']['requires_review'] is True and not cloud.feedback
    assert client.post(path,headers=headers(user),json={'criterion_ids':[]}).status_code==422
    assert client.post(path,headers=headers(teacher),json={'criterion_ids':['D13']}).status_code in (403,404)
    _,_,_,submission=task_and_submission(client,teacher,student,candidate)
    shared=client.post('/api/revit/submissions/'+submission['id']+'/rule-feedback',headers=headers(teacher),json={'criterion_ids':['D01']})
    assert shared.status_code==200,shared.text
    assert shared.json()['proposal']['findings'][0]['criterion_id']=='D01' and not cloud.feedback
