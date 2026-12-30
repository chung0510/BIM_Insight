"""Comparison controls, frozen prompts and failures must stay visible."""
from copy import deepcopy
import json

import pytest
from test_revit65 import candidate
from test_revit_feedback import normalized
from research.revit65_benchmark_v2 import (
    build_case, case_messages, verify_case, rule_response, score_response,
    summarize_results, retry_prompt,
)


def case(normalized, identifier='D15'):
    return build_case(normalized, identifier, case_id='development:'+identifier,
                      cohort='development', building_id='development-one', source_report_sha256='a'*64)


def test_base_adapter_share_the_exact_prompt_and_rag_is_an_explicit_ablation(normalized):
    value=case(normalized)
    assert case_messages(value,'qwen3_base')==case_messages(value,'qwen3_adapter500')
    assert case_messages(value,'qwen3_rag')==case_messages(value,'qwen25_rag')
    plain=json.loads(case_messages(value,'qwen3_base')[1]['content'])
    rag=json.loads(case_messages(value,'qwen3_rag')[1]['content'])
    assert 'response_template' not in plain and 'retrieved_knowledge' not in plain
    assert rag.pop('retrieved_knowledge') and rag==plain


def test_tampered_evidence_or_cached_guidance_cannot_be_used(normalized):
    value=case(normalized);verify_case(value)
    corrupted=deepcopy(value);corrupted['guidance']['criteria'][0]['measured']=999
    with pytest.raises(ValueError,match='tamper'):
        case_messages(corrupted,'qwen3_base')
    corrupted=deepcopy(value);corrupted['building_id']='fake-other-building'
    with pytest.raises(ValueError,match='tamper'):
        verify_case(corrupted)


def test_scoring_allows_grounded_paraphrases_without_v1_exact_sentence_matching(normalized):
    value=case(normalized)
    response=rule_response(value)
    row=value['guidance']['criteria'][0]
    response['findings'][0]['observation']=f"D15 có {row['measured']} bảng cửa đi, yêu cầu ít nhất {row['threshold']}; cần đối chiếu nội dung."
    scored=score_response(json.dumps(response,ensure_ascii=False),value)
    assert scored['valid'] and scored['numeric_state_grounding']
    assert scored['canonical_copy'] is False and scored['domain_accuracy'] is None


def test_unknown_without_object_id_cannot_claim_a_new_object_or_score(normalized):
    data=deepcopy(normalized)
    row=next(r for r in data['criteria'] if r['id']=='D22')
    row.update(status='not_assessable',measured=None,points=None,evidence=[])
    value=case(data,'D22');response=rule_response(value)
    assert score_response(json.dumps(response,ensure_ascii=False),value)['unknown_acknowledgement'] is True
    response['findings'][0]['evidence_ids'].append('D22:element:999999999')
    scored=score_response(json.dumps(response,ensure_ascii=False),value)
    assert not scored['valid'] and not scored['citation_validity']
    assert scored['domain_accuracy'] is None


def test_extra_unsupported_number_is_not_counted_as_numeric_grounding(normalized):
    value=case(normalized);response=rule_response(value)
    response['findings'][0]['observation']+=' Chiều cao 999999999 mm.'
    scored=score_response(json.dumps(response,ensure_ascii=False),value)
    assert not scored['valid'] and not scored['numeric_state_grounding']


def test_rejected_model_text_is_never_replaced_with_the_rule_answer(normalized):
    value=case(normalized)
    failed={'case_id':value['case_id'],'attempts':[{'text':'not JSON','validation':score_response('not JSON',value),'generation_seconds':1.0}], 'error':None}
    summary=summarize_results([value],[failed])
    assert summary['expected_cases']==1 and summary['completed_cases']==1
    assert summary['first_pass_valid']==summary['eventual_valid']==0
    assert summary['failed_cases']==1 and failed['attempts'][0]['text']=='not JSON'
    assert summary['domain_accuracy'] is None


def test_retry_and_missing_results_keep_the_original_denominator(normalized):
    first=case(normalized)
    second=case(normalized,'D13')
    ok=json.dumps(rule_response(first),ensure_ascii=False)
    attempts=[{'text':'bad','validation':score_response('bad',first),'generation_seconds':2.0},
              {'text':ok,'validation':score_response(ok,first),'generation_seconds':3.0}]
    summary=summarize_results([first,second],[{'case_id':first['case_id'],'attempts':attempts,'error':None}])
    assert summary['expected_cases']==2 and summary['missing_cases']==1
    assert summary['first_pass_valid']==0 and summary['eventual_valid']==1
    assert summary['eventual_valid_rate']==.5 and summary['retry_cases']==1
    assert summary['total_generation_seconds']==5


def test_retry_instruction_is_fixed_does_not_echo_rejected_text_or_change_case(normalized):
    value=case(normalized);before=deepcopy(value)
    initial=case_messages(value,'qwen3_base')
    retry=retry_prompt(initial,'citations')
    assert retry[1:]==initial[1:] and retry[0]['content']!=initial[0]['content']
    assert value==before


def test_duplicate_results_or_foreign_cases_cannot_inflate_success(normalized):
    value=case(normalized)
    row={'case_id':value['case_id'],'attempts':[],'error':'ai_out_of_memory'}
    with pytest.raises(ValueError):summarize_results([value],[row,row])
    row['case_id']='foreign'
    with pytest.raises(ValueError):summarize_results([value],[row])


def test_primary_worker_rejects_unsealed_or_modified_source_files(tmp_path):
    from research.revit65_benchmark_worker import validate_job
    source=tmp_path/'snapshot.json';source.write_text('{}',encoding='utf-8')
    import hashlib
    pinned=hashlib.sha256(source.read_bytes()).hexdigest()
    config={'variant':'qwen3_base','phase':'primary','max_input_tokens':4096,'max_new_tokens':1536,
            'seed':42,'minimum_available_bytes':1024**3,'code_hashes':{str(source):pinned},'sealed':False}
    with pytest.raises(ValueError,match='sealed'):validate_job(config)
    config['sealed']=True;validate_job(config)
    source.write_text('changed',encoding='utf-8')
    with pytest.raises(ValueError,match='fingerprint'):validate_job(config)


def test_worker_cannot_enable_an_adapter_in_base_or_other_model():
    from research.revit65_benchmark_worker import validate_model_choice
    manifest={'model_id':'Qwen/Qwen3-4B'}
    validate_model_choice('qwen3_base',manifest,None)
    with pytest.raises(ValueError):validate_model_choice('qwen3_base',manifest,{'scope':'pair_feedback_pilot'})
    with pytest.raises(ValueError):validate_model_choice('qwen25_rag',manifest,None)
    with pytest.raises(ValueError):validate_model_choice('qwen3_adapter500',manifest,{'scope':'pair_feedback_pilot'})
