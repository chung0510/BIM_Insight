"""Full-rubric feedback evaluation with exact-prompt reuse and explicit denominators.

Feedback quality and contract validity are not architectural grading accuracy.
Original missing observations, grades, training splits and app settings are immutable.
"""
from collections import Counter
import copy
import json
from pathlib import Path
import re

from fastapi import HTTPException

from backend.app.revit65_contract import load_profile
from backend.research.revit65_benchmark_v2 import (
    VARIANTS,build_case,case_messages,digest,require,verify_case,
)


def choose_batch_size(input_lengths,*,kv_bytes_per_token,cache_budget_bytes,max_new_tokens=1536):
    """Choose at most two sequences using padded length plus the full output cap.

    The caller subtracts a separate activation/reserve margin from GPU headroom.
    Returning zero means admission is unsafe; this never truncates an input.
    """
    lengths=list(input_lengths)[:2]
    require(all(type(n) is int and 0<n<=4096 for n in lengths),'Invalid input token length')
    require(type(kv_bytes_per_token) is int and kv_bytes_per_token>0,'Invalid KV-cache size')
    require(type(cache_budget_bytes) is int and cache_budget_bytes>=0,'Invalid GPU cache budget')
    require(type(max_new_tokens) is int and 0<max_new_tokens<=1536,'Invalid output token cap')
    for size in range(len(lengths),0,-1):
        needed=(max(lengths[:size])+max_new_tokens)*kv_bytes_per_token*size
        if needed<=cache_budget_bytes:return size
    return 0


def score_full_response(text,case):
    """Evaluate the old contract and the current app summary policy separately."""
    from backend.research.revit65_benchmark_v2 import score_response
    from backend.app.revit_feedback_quality import validate_summary
    from backend.app.revit_guidance import validate_feedback
    scored=score_response(text,case)
    scored.update(frozen_contract_valid=scored['valid'],summary_guard_valid=None)
    if scored['valid']:
        proposal=validate_feedback(text,case['guidance'])
        try:
            validate_summary(proposal,case['guidance'])
            scored['summary_guard_valid']=True
        except HTTPException as error:
            scored.update(valid=False,summary_guard_valid=False,
                reason=(error.headers or {}).get('X-BIM-AI-Reason','unsupported_claim'))
    return scored


def build_full_pack(sources,*,expected_buildings=20,variant='qwen3_adapter500'):
    sources=list(sources)
    require(type(expected_buildings) is int and expected_buildings>0,'Expected building count must be positive')
    require(variant in VARIANTS and variant!='rule','Choose a language-model evaluation branch')
    require(len(sources)==expected_buildings,'Expected all frozen TEST buildings')
    profile,rubric_sha=load_profile()
    codes=[row['id'] for row in profile['criteria']]
    seen=set();unique={};assignments=[];bindings=[]
    for source in sources:
        identifier=source['building_id']
        require(isinstance(identifier,str) and identifier and identifier not in seen,'Duplicate or missing building identity')
        require(source['split']=='test','Only frozen TEST sources belong in the full-rubric evaluation')
        seen.add(identifier)
        for field in ('report_sha256','original_sha256'):
            require(re.fullmatch('[a-f0-9]{64}',source.get(field,'')) is not None,'Missing source/report fingerprint')
        normalized=source['normalized']
        require(normalized.get('rubric_sha256')==rubric_sha,'Frozen rubric mismatch')
        require({row['id'] for row in normalized['criteria']}==set(codes),'Source must include the complete rubric')
        bindings.append({k:copy.deepcopy(v) for k,v in source.items() if k!='normalized'})
        for code in codes:
            case=build_case(normalized,code,case_id=f'FULL65:{identifier}:{code}',
                cohort='frozen_TEST20_technical',building_id=identifier,
                source_report_sha256=source['report_sha256'])
            messages=case_messages(case,variant)
            prompt_sha=digest(messages)
            first=unique.setdefault(prompt_sha,case)
            assignments.append({'case_id':case['case_id'],'building_id':identifier,'criterion_id':code,
                'source_sha256':normalized['source']['sha256'],'original_sha256':source['original_sha256'],
                'source_report_sha256':source['report_sha256'],'source_case_signature':case['signature'],
                'unique_case_id':first['case_id'],'prompt_sha256':prompt_sha,'native_status':case['state'],
                'scope_exception':source.get('scope_exception'),'import_eligible':source.get('import_eligible'),
                'professional_points':None,'training_eligible':False})
    pack={'schema':'bim_insight_full65_feedback_pack_v1','variant':variant,'rubric_sha256':rubric_sha,
        'expected_buildings':expected_buildings,'expected_slots':expected_buildings*65,
        'cases':list(unique.values()),'assignments':assignments,'source_bindings':bindings,
        'prompt_reuse_policy':'Exact full message digest only; preserve each source slot and disclose dependent reuse.',
        'evaluated_task':'source-grounded feedback, not grade prediction',
        'professional_accuracy':None,'independent_expert_reference':False,'training_eligible':False}
    pack['signature']=digest(pack)
    return pack


def verify_full_pack(pack):
    require(pack.get('schema')=='bim_insight_full65_feedback_pack_v1','Invalid full-rubric pack')
    require(pack.get('signature')==digest({k:v for k,v in pack.items() if k!='signature'}),'Full-rubric pack was changed after sealing')
    cases={value['case_id']:value for value in pack['cases']}
    require(len(cases)==len(pack['cases']),'Duplicate model call identity')
    prompts={}
    for key,value in cases.items():
        verify_case(value)
        prompts[key]=digest(case_messages(value,pack['variant']))
    seen=set();counts=Counter()
    for assignment in pack['assignments']:
        key=(assignment['building_id'],assignment['criterion_id'])
        require(key not in seen and assignment['unique_case_id'] in cases,'Duplicate or foreign source slot')
        seen.add(key);counts[key[0]]+=1
        unique=cases[assignment['unique_case_id']]
        require(unique['criterion_id']==assignment['criterion_id'],'Reused output belongs to a different criterion')
        require(prompts[unique['case_id']]==assignment['prompt_sha256'],'Exact prompt binding mismatch')
        require(assignment['professional_points'] is None and assignment['training_eligible'] is False,'Evaluation cannot create professional grades or train labels')
    require(len(seen)==pack['expected_slots']==pack['expected_buildings']*65,'Full-rubric denominator mismatch')
    require(len(counts)==pack['expected_buildings'] and set(counts.values())=={65},'All buildings require 65 slots')
    return True


def expand_full_results(pack,results,*,run_metadata=None,expected_cases_sha256=None):
    verify_full_pack(pack)
    results=list(results)
    if results:
        require(isinstance(run_metadata,dict),'A verified model-run envelope is required')
        require(isinstance(expected_cases_sha256,str) and re.fullmatch('[a-f0-9]{64}',expected_cases_sha256) is not None,'Expected case file fingerprint is required')
        require(run_metadata.get('variant')==pack['variant'] and run_metadata.get('cases_sha256')==expected_cases_sha256,'Run branch or case-file binding mismatch')
        branch=VARIANTS[pack['variant']]
        model=run_metadata.get('model',{})
        expected_model='Qwen/Qwen3-4B' if branch['model']=='qwen3' else 'Qwen/Qwen2.5-3B-Instruct'
        require(model.get('id')==expected_model and model.get('fine_tuned') is branch['adapter'],'Model branch provenance mismatch')
        require(not branch['adapter'] or (model.get('adapter') or {}).get('scope')=='revit65_feedback_v1','Adapter provenance mismatch')
        require(run_metadata.get('weights_verified_before_after') is True and run_metadata.get('parameter_versions_unchanged') is True and run_metadata.get('training_performed') is False,'Evaluation must prove immutable model weights')
    cases={value['case_id']:value for value in pack['cases']}
    prompts={case['case_id']:digest(case_messages(case,pack['variant'])) for case in pack['cases']}
    completed={}
    for row in results:
        key=row.get('case_id')
        require(key in cases and key not in completed,'Duplicate or foreign result')
        require(row.get('case_signature')==cases[key]['signature'],'Result signature does not match the sealed case')
        require(row.get('prompt_sha256')==prompts[key],'Result prompt does not match the sealed branch')
        attempts=row.get('attempts')
        require(isinstance(attempts,list) and len(attempts)<=2,'At most one static repair is allowed')
        for index,attempt in enumerate(attempts):
            require(isinstance(attempt,dict) and isinstance(attempt.get('text'),str),'Invalid generation record')
            recomputed=score_full_response(attempt['text'],cases[key])
            require(attempt.get('validation')==recomputed,'Stored validation does not match the actual response')
            if index:require(attempts[index-1]['validation']['valid'] is False,'A successful answer cannot be regenerated and selected')
        completed[key]=row
    items=[]
    for assignment in pack['assignments']:
        record=completed.get(assignment['unique_case_id'])
        last=record['attempts'][-1] if record and record['attempts'] else None
        valid=bool(last and last['validation'].get('valid') is True)
        state='not_run' if record is None else 'failed_before_output' if last is None else 'accepted' if valid else 'contract_rejected'
        items.append({**assignment,'evaluation_status':state,'inference_completed':last is not None,
            'contract_valid':valid,'error':record.get('error') if record else 'not_run',
            'output_sha256':digest(last['text']) if last else None})
    output_calls=sum(bool(row['attempts']) for row in completed.values())
    completed_slots=sum(row['inference_completed'] for row in items)
    return {'schema':'bim_insight_full65_feedback_results_v1','expected_slots':pack['expected_slots'],
        'expected_unique_model_calls':len(cases),'unique_model_calls':len(completed),
        'unique_calls_with_output':output_calls,'actual_generation_attempts':sum(len(row['attempts']) for row in completed.values()),
        'cached_slot_reuses':completed_slots-output_calls,'inference_completed_slots':completed_slots,
        'contract_valid_slots':sum(row['contract_valid'] for row in items),
        'failed_before_output_slots':sum(row['evaluation_status']=='failed_before_output' for row in items),
        'contract_rejected_slots':sum(row['evaluation_status']=='contract_rejected' for row in items),
        'failed_slots':sum(row['evaluation_status'] in ('failed_before_output','contract_rejected') for row in items),
        'missing_slots':sum(row['evaluation_status']=='not_run' for row in items),
        'items':items,'source_pack_sha256':digest(pack),'professional_accuracy':None,
        'independent_expert_reference':False,'training_eligible':False}


def ensure_initial_coverage(path,pack):
    """Create an empty coverage ledger once; never reset saved inference progress."""
    path=Path(path)
    def existing():
        value=json.loads(path.read_text(encoding='utf-8'))
        require(value.get('source_pack_sha256')==digest(pack),'Existing coverage belongs to another case pack')
        return value
    if path.exists():return existing()
    value=expand_full_results(pack,[])
    path.parent.mkdir(parents=True,exist_ok=True)
    try:
        with path.open('x',encoding='utf-8') as stream:json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    except FileExistsError:return existing()
    return value


def merge_preflight_state(previous,readiness):
    """Checking readiness must not reset a completed/running/deferred execution."""
    require(isinstance(readiness,dict) and readiness.get('status') in ('ready','blocked_available_memory'),'Invalid preflight state')
    if previous is None:return copy.deepcopy(readiness)
    require(isinstance(previous,dict),'Invalid existing execution state')
    old_cases,new_cases=previous.get('cases_sha256'),readiness.get('cases_sha256')
    require(not old_cases or not new_cases or old_cases==new_cases,'Execution state belongs to another case pack')
    if previous.get('status') in ('ready','blocked_available_memory'):return copy.deepcopy(readiness)
    value=copy.deepcopy(previous)
    value['last_preflight']=copy.deepcopy(readiness)
    return value
