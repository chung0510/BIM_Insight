import copy

import pytest

from app.revit65_contract import validate_report
from test_revit65 import candidate


def model_run(pack):
    from backend.research.revit65_benchmark_v2 import digest
    return {'variant':pack['variant'],'cases_sha256':digest(pack),
        'model':{'id':'Qwen/Qwen3-4B','fine_tuned':True,'adapter':{'scope':'revit65_feedback_v1'}},
        'weights_verified_before_after':True,'parameter_versions_unchanged':True,'training_performed':False}


def response_record(pack,case,*,text=None):
    import json
    from backend.research.revit65_benchmark_v2 import rule_response,digest,case_messages
    from backend.research.revit65_full_feedback import score_full_response
    if text is None:text=json.dumps(rule_response(case),ensure_ascii=False)
    return {'case_id':case['case_id'],'case_signature':case['signature'],
        'prompt_sha256':digest(case_messages(case,pack['variant'])),'error':None,
        'attempts':[{'validation':score_full_response(text,case),'text':text}]}


def expand(pack,records):
    from backend.research.revit65_benchmark_v2 import digest
    from backend.research.revit65_full_feedback import expand_full_results
    return expand_full_results(pack,records,run_metadata=model_run(pack),expected_cases_sha256=digest(pack))


def sources(candidate):
    output=[]
    for index in range(2):
        raw=copy.deepcopy(candidate)
        raw['source']['sha256']=str(index+1)*64
        output.append({'building_id':f'TEST-{index+1:03}',
            'report_sha256':str(index+3)*64,'original_sha256':str(index+5)*64,
            'normalized':validate_report(raw),'scope_exception':None,
            'split':'test','import_eligible':True})
    return output


def test_full_pack_keeps_65_slots_per_building_and_does_not_call_feedback_professional_grades(candidate):
    from backend.research.revit65_full_feedback import build_full_pack
    pack=build_full_pack(sources(candidate),expected_buildings=2)
    assert len(pack['assignments'])==130
    assert {r['criterion_id'] for r in pack['assignments'] if r['building_id']=='TEST-001'}=={
        f'D{i:02}' for i in range(1,32)}|{f'M{i:02}' for i in range(1,35)}
    assert pack['professional_accuracy'] is None and pack['independent_expert_reference'] is False
    assert pack['training_eligible'] is False


def test_identical_prompts_reuse_only_one_model_call_and_still_preserve_all_source_slots(candidate):
    from backend.research.revit65_full_feedback import build_full_pack,expand_full_results
    pack=build_full_pack(sources(candidate),expected_buildings=2)
    assert len(pack['cases'])==65
    assert all(len({r['building_id'] for r in pack['assignments'] if r['unique_case_id']==c['case_id']})==2 for c in pack['cases'])
    results=[response_record(pack,c) for c in pack['cases']]
    expanded=expand(pack,results)
    assert len(expanded['items'])==130
    assert expanded['unique_model_calls']==65 and expanded['cached_slot_reuses']==65
    assert expanded['inference_completed_slots']==130
    assert expanded['professional_accuracy'] is None


def test_interrupted_evaluation_reports_missing_slots_instead_of_shrinking_the_denominator(candidate):
    from backend.research.revit65_full_feedback import build_full_pack,expand_full_results
    pack=build_full_pack(sources(candidate),expected_buildings=2)
    value=pack['cases'][0]
    row=response_record(pack,value);row.update(error='system_memory_reserve',attempts=[])
    expanded=expand(pack,[row])
    assert expanded['expected_slots']==130
    assert expanded['inference_completed_slots']==0
    assert expanded['missing_slots']==128
    assert expanded['failed_slots']==2
    assert all(r['professional_points'] is None for r in expanded['items'])


def test_failed_schema_or_unknown_status_is_not_promoted_to_a_correct_grade(candidate):
    from backend.research.revit65_full_feedback import build_full_pack,expand_full_results
    pack=build_full_pack(sources(candidate),expected_buildings=2)
    value=pack['cases'][0]
    row=response_record(pack,value,text='invalid response')
    result=expand(pack,[row])
    assert result['inference_completed_slots']==2 and result['contract_valid_slots']==0
    assert result['professional_accuracy'] is None
    assert result['failed_slots']==2 and result['contract_rejected_slots']==2
    assert result['failed_before_output_slots']==0


def test_training_sources_duplicate_buildings_or_tampered_mapping_are_rejected(candidate):
    from backend.research.revit65_full_feedback import build_full_pack,expand_full_results
    original=sources(candidate)
    wrong=copy.deepcopy(original);wrong[0]['split']='train'
    with pytest.raises(ValueError):build_full_pack(wrong,expected_buildings=2)
    with pytest.raises(ValueError):build_full_pack([original[0],original[0]],expected_buildings=2)
    pack=build_full_pack(original,expected_buildings=2)
    pack['assignments'][0]['criterion_id']='M99'
    with pytest.raises(ValueError):expand_full_results(pack,[])


def test_foreign_duplicate_or_mismatched_model_results_are_rejected(candidate):
    from backend.research.revit65_full_feedback import build_full_pack,expand_full_results
    pack=build_full_pack(sources(candidate),expected_buildings=2)
    row={'case_id':pack['cases'][0]['case_id'],'case_signature':'0'*64,'attempts':[],'error':'cancelled'}
    with pytest.raises(ValueError):expand(pack,[row])
    row['case_signature']=pack['cases'][0]['signature']
    with pytest.raises(ValueError):expand(pack,[row,row])


def test_batch_plan_accounts_for_left_padding_and_full_generation_cache():
    from backend.research.revit65_full_feedback import choose_batch_size
    assert choose_batch_size([1000,1100],kv_bytes_per_token=147456,cache_budget_bytes=800*1024**2)==2
    assert choose_batch_size([3000,1000],kv_bytes_per_token=147456,cache_budget_bytes=800*1024**2)==1
    assert choose_batch_size([1000],kv_bytes_per_token=147456,cache_budget_bytes=64*1024**2)==0
    with pytest.raises(ValueError):choose_batch_size([4097],kv_bytes_per_token=147456,cache_budget_bytes=2**30)
    with pytest.raises(ValueError):choose_batch_size([True],kv_bytes_per_token=147456,cache_budget_bytes=2**30)


def test_full_feedback_scoring_uses_the_current_app_summary_guard(candidate):
    import json
    from backend.research.revit65_benchmark_v2 import rule_response,score_response
    from backend.research.revit65_full_feedback import build_full_pack,score_full_response
    pack=build_full_pack(sources(candidate),expected_buildings=2)
    case=next(c for c in pack['cases'] if c['criterion_id']=='M34')
    answer=rule_response(case)
    assert score_full_response(json.dumps(answer,ensure_ascii=False),case)['valid'] is True
    answer['summary']='M34: Không đạt yêu cầu.'
    text=json.dumps(answer,ensure_ascii=False)
    assert score_response(text,case)['valid'] is True
    scored=score_full_response(text,case)
    assert scored['frozen_contract_valid'] is True
    assert scored['summary_guard_valid'] is False and scored['valid'] is False
    assert scored['reason']=='unsupported_claim'


def test_imported_results_bind_prompt_variant_model_and_retry_limits(candidate):
    from backend.research.revit65_benchmark_v2 import digest
    from backend.research.revit65_full_feedback import build_full_pack,expand_full_results
    pack=build_full_pack(sources(candidate),expected_buildings=2)
    row=response_record(pack,pack['cases'][0])
    changed=copy.deepcopy(row);changed['prompt_sha256']='0'*64
    with pytest.raises(ValueError):expand(pack,[changed])
    run=model_run(pack);run['variant']='qwen3_rag'
    with pytest.raises(ValueError):expand_full_results(pack,[row],run_metadata=run,expected_cases_sha256=digest(pack))
    run=model_run(pack);run['model']['id']='Qwen/Qwen2.5-3B-Instruct'
    with pytest.raises(ValueError):expand_full_results(pack,[row],run_metadata=run,expected_cases_sha256=digest(pack))
    changed=copy.deepcopy(row);changed['attempts']*=3
    with pytest.raises(ValueError):expand(pack,[changed])
    changed=copy.deepcopy(row);changed['attempts']*=2
    with pytest.raises(ValueError):expand(pack,[changed])
    with pytest.raises(ValueError):expand_full_results(pack,[row])


def test_imported_validation_is_recalculated_instead_of_trusting_stored_flags(candidate):
    from backend.research.revit65_full_feedback import build_full_pack
    pack=build_full_pack(sources(candidate),expected_buildings=2)
    row=response_record(pack,pack['cases'][0])
    row['attempts'][0]['text']='{}'
    with pytest.raises(ValueError):expand(pack,[row])


def test_preparation_preserves_existing_coverage_and_rejects_another_pack(candidate,tmp_path):
    import json
    from backend.research.revit65_full_feedback import build_full_pack,ensure_initial_coverage
    from backend.research.revit65_benchmark_v2 import digest
    pack=build_full_pack(sources(candidate),expected_buildings=2)
    file=tmp_path/'coverage.json'
    initial=ensure_initial_coverage(file,pack)
    assert initial['expected_slots']==130 and initial['missing_slots']==130
    saved={**initial,'inference_completed_slots':130,'completion_marker':'existing verified coverage'}
    file.write_text(json.dumps(saved))
    before=file.read_bytes()
    assert ensure_initial_coverage(file,pack)==saved
    assert file.read_bytes()==before
    saved['source_pack_sha256']='0'*64;file.write_text(json.dumps(saved))
    with pytest.raises(ValueError):ensure_initial_coverage(file,pack)


@pytest.mark.parametrize('status',['completed','deferred_by_user','running'])
def test_preflight_preserves_execution_status_results_and_operator_choice(status):
    from backend.research.revit65_full_feedback import merge_preflight_state
    prior={'status':status,'cases_sha256':'a'*64,'result_sha256':'b'*64,'worker_pid':123,
        'user_choice':'defer','inference_completed_slots':1300 if status=='completed' else 0}
    before=copy.deepcopy(prior)
    current={'status':'blocked_available_memory','cases_sha256':'a'*64,'physical_available_bytes':1024}
    merged=merge_preflight_state(prior,current)
    assert merged['status']==status and merged['result_sha256']=='b'*64
    assert merged['user_choice']=='defer' and merged['worker_pid']==123
    assert merged['last_preflight']==current and prior==before


def test_preflight_cannot_rebind_old_completion_to_a_different_case_pack():
    from backend.research.revit65_full_feedback import merge_preflight_state
    with pytest.raises(ValueError):merge_preflight_state({'status':'completed','cases_sha256':'a'*64},
        {'status':'ready','cases_sha256':'c'*64})
