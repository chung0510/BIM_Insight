"""Controlled current-guidance comparisons; never architectural grading accuracy."""
from collections import Counter
import copy
import hashlib
import json
import math
import re
import statistics

from fastapi import HTTPException
from pydantic import ValidationError

from backend.app.revit_feedback import FeedbackProposal, build_evidence, retry_messages, _unique_keys
from backend.app.revit_guidance import build_guidance, prompt_messages, validate_feedback, _numbers
from backend.app.revit_knowledge import retrieve_knowledge, augment_messages

VARIANTS = {
    'rule': {'model': 'rule', 'rag': False, 'adapter': False},
    'qwen3_base': {'model': 'qwen3', 'rag': False, 'adapter': False},
    'qwen3_rag': {'model': 'qwen3', 'rag': True, 'adapter': False},
    'qwen3_adapter500': {'model': 'qwen3', 'rag': False, 'adapter': True},
    'qwen25_rag': {'model': 'qwen25', 'rag': True, 'adapter': False},
}
FLAGS = ('json_valid', 'format_valid', 'criterion_coverage', 'citation_validity',
         'numeric_state_grounding', 'unknown_acknowledgement', 'valid', 'canonical_copy')


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def build_case(normalized, criterion_id, *, case_id, cohort, building_id, source_report_sha256):
    require(cohort in ('development', 'regression_weak12', 'frozen_TEST20_technical'), 'Unknown comparison cohort')
    require(isinstance(case_id, str) and case_id and isinstance(building_id, str) and building_id, 'Missing case/building identity')
    require(re.fullmatch('[a-f0-9]{64}', source_report_sha256) is not None, 'Invalid report hash')
    evidence = build_evidence(normalized, [criterion_id])
    guidance = build_guidance(evidence)
    cards = retrieve_knowledge([criterion_id])
    value = {'schema': 'bim_insight_revit65_comparison_case_v2', 'case_id': case_id,
        'cohort': cohort, 'building_id': building_id, 'source_report_sha256': source_report_sha256,
        'source_sha256': normalized['source']['sha256'], 'criterion_id': criterion_id,
        'state': guidance['criteria'][0]['status'], 'evidence': evidence, 'guidance': guidance,
        'retrieved_knowledge': cards, 'domain_accuracy': None, 'independent_expert_reference': False}
    value['signature'] = digest(value)
    return value


def verify_case(value):
    require(isinstance(value, dict) and value.get('schema') == 'bim_insight_revit65_comparison_case_v2', 'Invalid comparison case')
    require(value.get('signature') == digest({k: v for k, v in value.items() if k != 'signature'}), 'Rejected tampered comparison case')
    require(value['guidance'] == build_guidance(value['evidence']), 'Rejected tampered or stale cached guidance')
    require(len(value['guidance']['criteria']) == 1 and value['guidance']['criteria'][0]['id'] == value['criterion_id'], 'A controlled case contains one criterion')
    require(value['retrieved_knowledge'] == retrieve_knowledge([value['criterion_id']]), 'Rejected tampered knowledge cards')
    return True


def case_messages(value, variant):
    verify_case(value)
    require(variant in VARIANTS, 'Unknown comparison variant')
    messages = prompt_messages(value['guidance'], compact=True)
    return augment_messages(messages, value['retrieved_knowledge']) if VARIANTS[variant]['rag'] else messages


def rule_response(value):
    verify_case(value)
    detail = value['guidance']
    result = {'summary': detail['summary_options'][0],
        'findings': [{'criterion_id': row['id'], 'observation': row['observation'],
            'suggestion': row['suggestion_options'][0], 'evidence_ids': list(row['evidence_ids'])}
            for row in detail['criteria']], 'limitations': list(detail['limitations']), 'requires_review': True}
    validate_feedback(json.dumps(result, ensure_ascii=False), detail)
    return result


def retry_prompt(messages, reason):
    updated = retry_messages(copy.deepcopy(messages), reason, compact=True)
    if reason == 'grounding':
        updated[0]['content'] += ' Copy the supplied criterion observation including its measured value and threshold; use its concrete suggestion. Do not swap values or infer missing geometry.'
    return updated


def score_response(text, value):
    verify_case(value)
    detail = value['guidance']
    unknown_rows = [r for r in detail['criteria'] if r['status'] in ('not_assessable', 'manual_pending')]
    result = {key: False for key in FLAGS}
    result.update(unknown_acknowledgement=False if unknown_rows else None,
                  reason=None, domain_accuracy=None, independent_expert_reference=False)
    try:
        stripped = text.strip()
        if stripped.startswith('```json') and stripped.endswith('```'):
            stripped = stripped[7:-3].strip()
        parsed = json.loads(stripped, object_pairs_hook=_unique_keys,
                            parse_constant=lambda _: (_ for _ in ()).throw(ValueError('json')))
        result['json_valid'] = True
        proposal = FeedbackProposal.model_validate(parsed).model_dump()
        result['format_valid'] = True
        by_id = {r['id']: r for r in detail['criteria']}
        result['criterion_coverage'] = [r['criterion_id'] for r in proposal['findings']] == list(by_id)
        result['citation_validity'] = result['criterion_coverage'] and all(
            len(set(f['evidence_ids'])) == len(f['evidence_ids']) and set(f['evidence_ids']) == set(by_id[f['criterion_id']]['evidence_ids'])
            for f in proposal['findings'])
        result['numeric_state_grounding'] = result['criterion_coverage'] and all(
            {float(r['measured']), float(r['threshold'])} <= _numbers(proposal['findings'][i]['observation'])
            for i, r in enumerate(detail['criteria']) if r['mode'] == 'automatic' and r['measured'] is not None)
        if unknown_rows:
            findings = {f['criterion_id']: f for f in proposal['findings']}
            result['unknown_acknowledgement'] = result['criterion_coverage'] and all(
                re.search(r'chưa|không đủ|cần (?:đối chiếu|rà soát|kiểm|minh chứng)',
                          findings[r['id']]['observation'].casefold()) is not None for r in unknown_rows)
        result['canonical_copy'] = proposal == rule_response(value)
        validate_feedback(text, detail)
        result['valid'] = True
    except HTTPException as error:
        result['reason'] = (error.headers or {}).get('X-BIM-AI-Reason', error.detail)
    except ValidationError:
        result['reason'] = 'schema'
    except (ValueError, TypeError, KeyError, AttributeError):
        result['reason'] = 'json'
    if result['reason'] in ('unsupported_claim','grounding'):
        result['numeric_state_grounding'] = False
    return result


def _percentile(values, p):
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * p
    lower, upper = math.floor(position), math.ceil(position)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def summarize_results(cases, results):
    cases, results = list(cases), list(results)
    identifiers = {c['case_id'] for c in cases}
    require(bool(cases) and len(identifiers) == len(cases), 'Expected unique comparison cases')
    seen, first, last, seconds, reasons = set(), [], [], [], Counter()
    retry_count = 0
    for row in results:
        identifier = row.get('case_id')
        require(identifier in identifiers and identifier not in seen, 'Duplicate or foreign result')
        seen.add(identifier)
        attempts = row.get('attempts')
        require(isinstance(attempts, list) and len(attempts) <= 2, 'At most one fixed repair is allowed')
        require(len(attempts) <= 1 or not attempts[0]['validation']['valid'], 'A valid response cannot be rerun for selection')
        first.append(attempts[0]['validation'] if attempts else {})
        last.append(attempts[-1]['validation'] if attempts else {})
        elapsed = [a.get('generation_seconds', 0) for a in attempts]
        require(all(type(t) in (int, float) and math.isfinite(t) and t >= 0 for t in elapsed), 'Invalid generation timing')
        seconds.append(math.fsum(elapsed))
        retry_count += len(attempts) > 1
        if row.get('error'):
            reasons[row['error']] += 1
        elif not attempts:
            reasons['no_attempt'] += 1
        elif not attempts[-1]['validation']['valid']:
            reasons[attempts[-1]['validation'].get('reason') or 'invalid_response'] += 1
    count = len(cases)
    final_valid = sum(bool(row.get('valid')) for row in last)
    unknown_expected = sum(c['state'] in ('not_assessable', 'manual_pending') for c in cases)
    return {'expected_cases': count, 'completed_cases': len(results), 'missing_cases': count-len(results),
        'first_pass_valid': sum(bool(r.get('valid')) for r in first), 'eventual_valid': final_valid,
        'first_pass_valid_rate': sum(bool(r.get('valid')) for r in first)/count,
        'eventual_valid_rate': final_valid/count, 'failed_cases': count-final_valid, 'retry_cases': retry_count,
        'last_attempt_flag_counts': {flag: sum(row.get(flag) is True for row in last) for flag in FLAGS},
        'unknown_expected_cases': unknown_expected,
        'unknown_acknowledged_cases': sum(r.get('unknown_acknowledgement') is True for r in last),
        'failure_reasons': dict(reasons), 'total_generation_seconds': math.fsum(seconds),
        'case_generation_seconds_p50': statistics.median(seconds) if seconds else None,
        'case_generation_seconds_p95': _percentile(seconds, .95),
        'timing_policy': 'sum_generation_per_case_including_fixed_repair; model_load_and_hash_separate; one_observation_per_case',
        'domain_accuracy': None, 'independent_expert_reference': False,
        'source_building_ids': sorted({c['building_id'] for c in cases}),
        'statistical_significance_claimed': False}
