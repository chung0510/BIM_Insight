import copy
import hashlib
import json
from uuid import UUID

import pytest

from app.revit65_contract import validate_report
from app.revit_feedback import build_evidence
from backend.research.revit65_dataset import export_dataset
from test_revit65 import candidate


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False),encoding='utf-8')
    return {'record_file':str(path),'record_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def prepared_manifest(tmp_path,candidate):
    sources=[];reports=[]
    for i,split in enumerate(['train','validation','test']):
        r=copy.deepcopy(candidate);source=tmp_path/f'model-{i}.rvt';source.write_bytes(f'Synthetic unit test RVT {i}'.encode())
        r['source'].update(file_name=source.name,sha256=hashlib.sha256(source.read_bytes()).hexdigest(),document_version_guid=str(UUID(int=i+1)),disk_version_guid=str(UUID(int=i+1)))
        r['id']=hashlib.sha256(f'unit-{i}'.encode()).hexdigest()[:32]
        for index,row in enumerate(r['results']):row['evidence']=[{'element_id':str((i+1)*1000+index+1),'kind':'element','name':'PRIVATE STUDENT student@example.edu'}]
        report=tmp_path/f'report-{i}.json';report.write_text(json.dumps(r),encoding='utf-8')
        reports.append((report,r))
        sources.append({'group_id':f'building-{i}','origin_sha256':r['source']['sha256'],'variant':'original','report':str(report),'source_rvt':str(source),'split':split,
                        'rights':{'status':'approved','allowed_uses':['development','training','evaluation'],'anonymized':True,'anonymized_scope':'training_payload_only'}})
    auth=write(tmp_path/'authorization.json',{'schema':'bim_insight_ai_training_authorization_v1','authority':'user_delegated_review_v1',
        'training_allowed':True,'evaluation_allowed':True,'local_only':True,'expert_accepted':False,'independent_test_eligible':False,
        'authorized_model_sha256':[r['source']['sha256'] for _,r in reports],
        'authorized_report_sha256':[hashlib.sha256(p.read_bytes()).hexdigest() for p,_ in reports]})
    for i,(path,raw) in enumerate(reports):
        normalized=validate_report(raw);decisions=[]
        for row in normalized['criteria']:
            evidence=build_evidence(normalized,[row['id']]);item=evidence['criteria'][0]
            proposal={'summary':evidence['summary_options'][0],'findings':[{'criterion_id':row['id'],'observation':item['observation'],'suggestion':item['suggestion_options'][0],'evidence_ids':item['evidence_ids']}],
                      'limitations':evidence['limitations'],'requires_review':True}
            decisions.append({'id':row['id'],'status':'scored' if row['points'] is not None else 'insufficient_evidence','points':row['points'],
                              'fraction':row['points']/row['max_points'] if row['points'] is not None else None,'note':'AI delegated evidence review.','missing':[],'proposal':proposal})
        review={'schema':'bim_insight_user_delegated_ai_review_v2','source_report_id':raw['id'],'source_report_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                'model_sha256':raw['source']['sha256'],'rubric_sha256':raw['rubric_sha256'],'reviewer':'Codex AI delegated review',
                'expert_accepted':False,'train_eligible':True,'independent_test_eligible':False,'authorization':auth,'decisions':decisions}
        review_path=tmp_path/f'ai-{i}.json';write(review_path,review);sources[i]['reviews']=[str(review_path)]
    approval=write(tmp_path/'approval.json',{'authority':'user_delegated_review_v1','accepted':True,'scope':'local experimental data, not independent expert truth'})
    manifest={'schema':'bim_insight_revit65_dataset_manifest_v1','sources':sources,'approvals':{k:{'accepted':True,**approval} for k in ['rubric_calibration','dataset_acceptance']}}
    path=tmp_path/'manifest.json';write(path,manifest)
    return path


def test_authorized_ai_labels_prepare_train_validation_and_weak_heldout_test(tmp_path,candidate):
    result=export_dataset(prepared_manifest(tmp_path,candidate),tmp_path/'dataset')
    assert result['training_ready'] is True,result['blocked_reasons']
    assert result['prepared_split_counts']=={'development':0,'train':65,'validation':65,'test':65}
    assert result['domain_accuracy'] is None
    assert result['evaluation_scope']=='heldout_building_agreement_with_delegated_ai_labels'
    for split in ['train','validation','test']:
        rows=[json.loads(line) for line in (tmp_path/'dataset'/f'{split}.jsonl').read_text('utf-8').splitlines()]
        assert all(r['metadata']['label_provenance']=='ai_delegated' and r['evidence'] for r in rows)
        assert all(r['metadata']['independent_test_eligible'] is False for r in rows)
        assert all('PRIVATE STUDENT' not in json.dumps(r) and 'student@example.edu' not in json.dumps(r) for r in rows)
        assert all('response_template' not in r['messages'][1]['content'] for r in rows)
        assert result['files'][f'{split}.jsonl']==hashlib.sha256((tmp_path/'dataset'/f'{split}.jsonl').read_bytes()).hexdigest()
    assert set(result['split_group_ids']['train']).isdisjoint(result['split_group_ids']['test'])


@pytest.mark.parametrize('field', ['authorization','expert_accepted','independent_test_eligible','model_sha256'])
def test_unauthorized_or_falsely_expert_ai_label_is_rejected(tmp_path,candidate,field):
    manifest=prepared_manifest(tmp_path,candidate);path=tmp_path/'ai-0.json';review=json.loads(path.read_text('utf-8'))
    if field=='authorization':review.pop(field)
    elif field=='model_sha256':review[field]='0'*64
    else:review[field]=True
    write(path,review)
    with pytest.raises(ValueError):export_dataset(manifest,tmp_path/'dataset')
    assert not (tmp_path/'dataset').exists()


def test_ai_annotation_cannot_change_an_automatic_rule_score(tmp_path,candidate):
    manifest=prepared_manifest(tmp_path,candidate);path=tmp_path/'ai-0.json';review=json.loads(path.read_text('utf-8'))
    review['decisions'][0]['points']=0
    write(path,review)
    with pytest.raises(ValueError):export_dataset(manifest,tmp_path/'dataset')
