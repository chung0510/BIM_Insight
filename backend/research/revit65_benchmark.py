"""Offline rule/base-Qwen output checks. Never report these as architectural accuracy."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import statistics
import subprocess
import tempfile
import time

from fastapi import HTTPException
from pydantic import ValidationError
import psutil

from backend.app.ai import AiService, MODEL, configured_ai
from backend.app.ai_adapter import model_provenance
from backend.app.revit_feedback import FeedbackProposal, INPUT_TOKENS, OUTPUT_TOKENS, build_evidence, prompt_messages, retry_messages, validate_feedback
from backend.research.revit65 import fingerprint, read_json, require, validate_report


ROOT = Path(__file__).resolve().parents[2]
OFFLINE_ENV = {'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'HF_DATASETS_OFFLINE': '1', 'TOKENIZERS_PARALLELISM': 'false', 'PYTHONNOUSERSITE': '1'}


def _write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write('\n')


def prepare_cases(report_path):
    """Select two native criteria per status, without consulting any AI-generated answer."""
    report_path = Path(report_path).resolve()
    normalized = validate_report(read_json(report_path))
    cases = []
    for state in ('passed', 'failed', 'not_assessable', 'manual_pending'):
        identifiers = [row['id'] for row in normalized['criteria'] if row['status'] == state][:2]
        if identifiers:
            evidence = build_evidence(normalized, identifiers)
            cases.append({'case_id': 'native-' + state, 'state': state, 'evidence': evidence, 'messages': prompt_messages(evidence)})
    return {'schema': 'bim_insight_revit65_benchmark_cases_v1', 'source_report': str(report_path),
            'source_report_sha256': fingerprint(report_path), 'source_sha256': normalized['source']['sha256'],
            'rubric_sha256': normalized['rubric_sha256'], 'cases': cases, 'independent_verified_answers': 0,
            'scope': 'native_report_technical_output_subset_not_domain_accuracy_or_independent_test'}


def rule_baseline(evidence):
    """A rule answer is always identified as rule_baseline, never as a Qwen fallback."""
    proposal = {'summary': evidence['summary_options'][0],
                'findings': [{'criterion_id': row['id'], 'observation': row['observation'],
                              'suggestion': row['suggestion_options'][0], 'evidence_ids': list(row['evidence_ids'])}
                             for row in evidence['criteria']],
                'limitations': list(evidence['limitations']), 'requires_review': True}
    return validate_feedback(json.dumps(proposal, ensure_ascii=False), evidence)


def score_response(text, evidence):
    """Separate parse/schema/citations from compliance with supplied statements."""
    result = {'json_valid': False, 'format_valid': False, 'criterion_coverage': False, 'citation_validity': False,
              'grounded_statement_compliance': False, 'explicit_unknowns': False, 'valid': False, 'reason': None, 'domain_accuracy': None}
    try:
        stripped = text.strip()
        if stripped.startswith('```json') and stripped.endswith('```'):
            stripped = stripped[7:-3].strip()
        raw = json.loads(stripped)
        result['json_valid'] = True
        proposal = FeedbackProposal.model_validate(raw).model_dump()
        result['format_valid'] = True
        criteria = {row['id']: row for row in evidence['criteria']}
        selected = [row['criterion_id'] for row in proposal['findings']]
        result['criterion_coverage'] = len(selected) == len(set(selected)) and set(selected) == set(criteria)
        result['citation_validity'] = all(finding['criterion_id'] in criteria
            and len(finding['evidence_ids']) == len(set(finding['evidence_ids']))
            and set(finding['evidence_ids']) == set(criteria[finding['criterion_id']]['evidence_ids']) for finding in proposal['findings'])
        result['explicit_unknowns'] = set(proposal['limitations']) == set(evidence['limitations']) and all(
            finding['criterion_id'] in criteria and finding['observation'] == criteria[finding['criterion_id']]['observation']
            for finding in proposal['findings'] if finding['criterion_id'] in criteria and
            (criteria[finding['criterion_id']]['status'] in ('not_assessable', 'manual_pending') or not criteria[finding['criterion_id']]['has_object_references']))
        validate_feedback(text, evidence)
        result.update(valid=True, grounded_statement_compliance=True)
    except HTTPException as error:
        result['reason'] = (error.headers or {}).get('X-BIM-AI-Reason', error.detail)
    except ValidationError:
        result['reason'] = 'schema'
    except (ValueError, TypeError, AttributeError):
        result['reason'] = 'json'
    return result


def base_worker_config(ai_config, messages):
    """The unrelated ARCH-STR adapter can never flow into this worker payload."""
    return {'model_directory': ai_config['model_directory'], 'manifest': MODEL, 'messages': messages, 'adapter': None,
            'enable_thinking': False, 'max_input_tokens': INPUT_TOKENS, 'max_new_tokens': OUTPUT_TOKENS}


def _run_qwen(ai_config, worker_config, output_parent):
    require(Path(ai_config['python']).is_file() and Path(ai_config['model_directory']).is_dir(), 'Configured local AI runtime is missing')
    with tempfile.TemporaryDirectory(prefix='revit65-qwen-', dir=output_parent) as temporary:
        directory = Path(temporary)
        config, output = directory / 'input.json', directory / 'output.json'
        config.write_text(json.dumps(worker_config, ensure_ascii=False, allow_nan=False), encoding='utf-8')
        try:
            process = subprocess.run([ai_config['python'], str(ROOT / 'backend/app/qwen_worker.py'), str(config), str(output), '--parent-pid', str(os.getpid())],
                                     cwd=ROOT, env={**os.environ, **OFFLINE_ENV}, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=240)
        except subprocess.TimeoutExpired:
            return {'error': 'ai_timeout'}
        if not output.is_file():
            return {'error': 'ai_worker_failed', 'exit_code': process.returncode}
        return read_json(output)


def run_benchmark(cases, mode, output, *, ai_config=None):
    """Measure technical output behavior; a rejected Qwen response remains rejected."""
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError('Choose a new benchmark output file')
    require(mode in ('rule', 'local-qwen'), 'Unknown benchmark mode')
    require(isinstance(cases, dict) and cases.get('schema') == 'bim_insight_revit65_benchmark_cases_v1' and isinstance(cases.get('cases'), list)
            and 1 <= len(cases['cases']) <= 4 and len({case['case_id'] for case in cases['cases']}) == len(cases['cases']), 'Invalid bounded benchmark cases')
    for case in cases['cases']:
        require(case['messages'] == prompt_messages(case['evidence']), 'Rejected tampered cached prompt')
    if mode == 'local-qwen':
        require(isinstance(ai_config, dict), 'Configured local AI settings are required')
    output.parent.mkdir(parents=True, exist_ok=True)
    results = []
    started = time.perf_counter()
    for case in cases['cases']:
        evidence, messages = case['evidence'], list(case['messages'])
        attempts = []
        before = psutil.Process().memory_info().rss
        case_start = time.perf_counter()
        for attempt in range(1 if mode == 'rule' else 2):
            generated = {'text': json.dumps(rule_baseline(evidence), ensure_ascii=False), 'metrics': {}} if mode == 'rule' else _run_qwen(ai_config, base_worker_config(ai_config, messages), output.parent)
            text = generated.get('text', '') if isinstance(generated, dict) else ''
            runtime_error = generated.get('error') if isinstance(generated, dict) else 'ai_worker_failed'
            if mode == 'local-qwen' and not runtime_error:
                try:
                    AiService.validate_metrics(generated, INPUT_TOKENS, OUTPUT_TOKENS)
                    require(generated.get('model') == model_provenance(MODEL, None) and generated['metrics'].get('adapter_verified') is False, 'ai_base_provenance_invalid')
                except (HTTPException, ValueError):
                    runtime_error = 'ai_base_provenance_invalid'
            validation = score_response(text, evidence)
            if runtime_error:
                validation.update(valid=False, reason=runtime_error)
            attempts.append({'attempt': attempt + 1, 'text': text, 'validation': validation, 'metrics': generated.get('metrics', {}) if isinstance(generated, dict) else {}, 'runtime_error': runtime_error})
            if validation['valid'] or runtime_error:
                break
            # Only a finite validation code is reflected back; rejected model prose is never promoted to instructions.
            reason = validation['reason'] if validation['reason'] in {'json', 'schema', 'coverage', 'citations', 'unsupported_claim', 'limitations'} else 'schema'
            messages=retry_messages(messages,reason)
        last = attempts[-1]
        metrics = {**last['metrics'], 'case_wall_seconds': time.perf_counter() - case_start,
                   'process_rss_before_bytes': before, 'process_rss_after_bytes': psutil.Process().memory_info().rss,
                   'rss_scope': 'orchestrator_before_after_not_peak_or_worker_rss'}
        results.append({'case_id': case['case_id'], 'state': case['state'], 'criterion_ids': [row['id'] for row in evidence['criteria']],
                        'evidence_signature': evidence['signature'], 'text': last['text'], 'validation': last['validation'],
                        'metrics': metrics, 'attempts': attempts, 'fallback_used': False})
    passed = sum(row['validation']['valid'] for row in results)
    report = {'schema': 'bim_insight_revit65_benchmark_v1', 'recorded_at': datetime.now(timezone.utc).isoformat(),
              'status': 'completed' if passed == len(results) else 'completed_with_rejections', 'mode': mode,
              'model': {'id': 'rule_baseline', 'inference': False, 'fine_tuned': False} if mode == 'rule' else model_provenance(MODEL, None),
              'source_report_sha256': cases['source_report_sha256'], 'source_sha256': cases['source_sha256'], 'rubric_sha256': cases['rubric_sha256'],
              'case_count': len(results), 'technical_pass_count': passed,
              'first_attempt_pass_count': sum(row['attempts'][0]['validation']['valid'] for row in results),
              'median_case_wall_seconds': statistics.median(row['metrics']['case_wall_seconds'] for row in results),
              'total_wall_seconds': time.perf_counter() - started, 'domain_accuracy': None, 'independent_verified_answers': 0,
              'accuracy_scope': 'format_citations_and_supplied_statement_compliance_only_no_semantic_expert_accuracy',
              'training_started': False, 'cases': results}
    _write(output, report)
    return report


def cache_manifest(settings_directory, *, verify_hashes=False):
    """Read only AI settings; record pinned cache facts without loading Torch or the GPU."""
    config = configured_ai(settings_directory)
    require(config is not None, 'Local AI is not configured')
    directory = Path(config.model_directory)
    files = {}
    for name, expected in MODEL['files'].items():
        path = directory / name
        files[name] = {'present': path.is_file(), 'size_bytes': path.stat().st_size if path.is_file() else None, 'expected_sha256': expected}
        if verify_hashes and path.is_file():
            files[name]['actual_sha256'] = fingerprint(path)
            files[name]['hash_matched'] = files[name]['actual_sha256'] == expected
    return {'schema': 'bim_insight_revit65_base_cache_v1', 'python': config.python, 'model_directory': config.model_directory,
            'model': model_provenance(MODEL, None), 'use_adapter': False, 'existing_adapter_excluded': bool(config.adapter),
            'gpu_loaded': False, 'files': files, 'weights_verified': verify_hashes and all(row.get('hash_matched') is True for row in files.values()),
            'verification_scope': 'read_only_disk_cache_no_inference_or_gpu_runtime_validation'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='command', required=True)
    prepare = modes.add_parser('prepare')
    prepare.add_argument('--report', type=Path, required=True)
    prepare.add_argument('--output', type=Path, required=True)
    run = modes.add_parser('run')
    run.add_argument('--cases', type=Path, required=True)
    run.add_argument('--mode', choices=('rule', 'local-qwen'), required=True)
    run.add_argument('--settings-dir', type=Path, default=ROOT / 'data/inspections')
    run.add_argument('--output', type=Path, required=True)
    cache = modes.add_parser('cache')
    cache.add_argument('--settings-dir', type=Path, default=ROOT / 'data/inspections')
    cache.add_argument('--verify-hashes', action='store_true')
    cache.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'prepare':
        result = prepare_cases(args.report)
        _write(args.output, result)
        print(json.dumps({'case_count': len(result['cases']), 'output': str(args.output), 'independent_verified_answers': 0}))
    elif args.command == 'cache':
        result = cache_manifest(args.settings_dir, verify_hashes=args.verify_hashes)
        _write(args.output, result)
        print(json.dumps({key: result[key] for key in ('use_adapter', 'existing_adapter_excluded', 'gpu_loaded', 'weights_verified')}))
    else:
        config = configured_ai(args.settings_dir) if args.mode == 'local-qwen' else None
        result = run_benchmark(read_json(args.cases), args.mode, args.output, ai_config=config.model_dump() if config else None)
        print(json.dumps({key: result[key] for key in ('status', 'mode', 'case_count', 'technical_pass_count', 'first_attempt_pass_count', 'domain_accuracy', 'independent_verified_answers')}))


if __name__ == '__main__':
    main()
