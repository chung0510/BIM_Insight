"""Summary statements must preserve the source state and cannot invent grades."""
import asyncio
from copy import deepcopy
import json
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from test_revit_feedback import normalized
from test_revit_guidance import current,proposal


def unknown(normalized):
    value=deepcopy(normalized)
    next(r for r in value['criteria'] if r['id']=='M17').update(status='not_assessable',points=None,measured=None,evidence=[])
    automatic=[r for r in value['criteria'] if r['mode']=='automatic']
    value['automatic_earned']=sum(r['points'] or 0 for r in automatic)
    value['automatic_assessed_max']=sum(r['max_points'] for r in automatic if r['points'] is not None)
    return value


def test_existing_numeric_schema_check_does_not_prove_summary_counts_are_correct(normalized):
    from app.revit_guidance import validate_feedback
    from app.revit_feedback_quality import validate_summary
    _,detail=current(normalized,['M15'])
    assert detail['criteria'][0]['status']=='passed'
    response=proposal(detail)
    response['summary']='Đối chiếu M15: 0 đạt, 0 chưa đạt, 0 chưa đủ căn cứ.'
    assert validate_feedback(json.dumps(response,ensure_ascii=False),detail)==response
    with pytest.raises(HTTPException) as error:validate_summary(response,detail)
    assert error.value.headers['X-BIM-AI-Reason']=='unsupported_claim'


@pytest.mark.parametrize('summary',[
    'M17: Không đạt yêu cầu.',
    'M17: Chưa đạt yêu cầu, chưa đủ căn cứ.',
    'Chỉ một tiêu chí được đánh giá, không đạt yêu cầu (0/1). Không đủ dữ liệu để chấm điểm.',
    'M17: Đạt yêu cầu.',
])
def test_unknown_source_cannot_be_promoted_to_a_pass_or_failure(normalized,summary):
    from app.revit_feedback_quality import validate_summary
    _,detail=current(unknown(normalized),['M17']);response=proposal(detail);response['summary']=summary
    with pytest.raises(HTTPException):validate_summary(response,detail)


@pytest.mark.parametrize('summary',[
    'M17 chưa đủ căn cứ để kết luận đạt hay không đạt.',
    'Chưa đánh giá được M17; cần kiểm nguồn trước khi kết luận.',
    'Đối chiếu M17: chưa đủ dữ liệu, giữ trạng thái chưa đánh giá.',
])
def test_grounded_uncertainty_can_be_paraphrased_without_forcing_a_template(normalized,summary):
    from app.revit_feedback_quality import validate_summary
    _,detail=current(unknown(normalized),['M17']);response=proposal(detail);response['summary']=summary
    assert validate_summary(response,detail)==response


def test_count_measurement_cannot_be_relabelled_as_an_unprovided_grade(normalized):
    from app.revit_feedback_quality import validate_summary
    _,detail=current(normalized,['M06']);response=proposal(detail)
    response['summary']='M06: Đạt 10/10, đạt yêu cầu.'
    with pytest.raises(HTTPException):validate_summary(response,detail)
    response['summary']='M06: Đạt 1/1 tiêu chí theo điều kiện bộ đếm.'
    assert validate_summary(response,detail)==response


def test_a_summary_cannot_swap_the_measured_warning_count_with_its_threshold(normalized):
    from app.revit_feedback_quality import validate_summary
    _,detail=current(normalized,['M26']);response=proposal(detail)
    detail=deepcopy(detail);detail['criteria'][0].update(measured=3,status='failed')
    response['summary']='M26: Đã đạt 0 warning Revit, nhưng vượt quá mức tối đa 0.'
    with pytest.raises(HTTPException):validate_summary(response,detail)
    response['summary']='M26 ghi nhận 3 warning Revit; mục tiêu không quá 0.'
    assert validate_summary(response,detail)==response


def test_canonical_feedback_remains_accepted_for_all_65_criteria(normalized):
    from app.revit_feedback_quality import validate_summary
    for row in normalized['criteria']:
        _,detail=current(normalized,[row['id']]);response=proposal(detail)
        assert validate_summary(response,detail)==response


@pytest.mark.parametrize('always_wrong',[False,True])
def test_app_retries_wrong_summary_then_saves_only_a_valid_response(normalized,always_wrong):
    from app.revit_runtime import RevitStore
    normalized=unknown(normalized);before=deepcopy(normalized);calls=[];saved=[]
    class AI:
        config=None
        def require_runtime(self):pass
        def validate_metrics(self,*args):pass
        def model_provenance(self,*args,**kwargs):return {'id':'unit-test-only'}
        async def infer(self,request,messages,*args,**kwargs):
            value=json.loads(messages[1]['content'])['response_template']
            if always_wrong or not calls:value['summary']='M17: Không đạt yêu cầu.'
            calls.append(messages)
            return {'text':json.dumps(value,ensure_ascii=False),'metrics':{}}
    async def execute():
        ai=AI();ai.inspections=SimpleNamespace(slot=asyncio.Lock())
        store=RevitStore.__new__(RevitStore);store.ai=ai
        store.own_review=lambda identifier:{'id':identifier,'validated':normalized}
        def save(*args):saved.append(args);return {'proposal':args[4],'result':args[5]}
        store.save_analysis=save
        class Request:
            headers={'x-bim-session':'unit-test-only'}
            async def is_disconnected(self):return False
        payload=SimpleNamespace(analysis_type='criteria',criterion_ids=['M17'],model_mode='base')
        return await store.analyze(Request(),'a'*32,payload)
    if always_wrong:
        with pytest.raises(HTTPException):asyncio.run(execute())
        assert saved==[]
    else:
        result=asyncio.run(execute())
        assert len(saved)==1 and result['proposal']['summary']!='M17: Không đạt yêu cầu.'
        assert result['result']['feedback_validation']['summary_policy']=='1.0.0'
    assert len(calls)==2 and normalized==before
