"""Resume only attested immutable feedback records; preserve every model outcome."""
from copy import deepcopy
from contextlib import contextmanager
import json
import os
from pathlib import Path

from backend.research.revit65_benchmark_v2 import case_messages, digest, retry_prompt, require
from backend.research.revit65_full_feedback import score_full_response, expand_full_results


def _validate_row(pack, row):
    case = next((value for value in pack['cases'] if value['case_id'] == row.get('case_id')), None)
    require(case is not None, 'Foreign checkpoint case')
    require(row.get('case_signature') == case['signature'], 'Checkpoint case signature mismatch')
    messages = case_messages(case, pack['variant'])
    require(row.get('prompt_sha256') == digest(messages), 'Checkpoint prompt mismatch')
    require(row.get('criterion_id') == case['criterion_id'], 'Checkpoint criterion mismatch')
    attempts = row.get('attempts')
    require(isinstance(attempts, list) and len(attempts) <= 2, 'One static repair maximum')
    for index, attempt in enumerate(attempts):
        validation = score_full_response(attempt['text'], case)
        require(attempt.get('validation') == validation, 'Recomputed checkpoint validation differs')
        require(attempt.get('prompt_sha256') == digest(messages), 'Attempt prompt mismatch')
        if index == 0 and len(attempts) > 1:
            require(validation['valid'] is False, 'Never regenerate a valid completed answer')
            messages = retry_prompt(messages, validation['reason'])
    return case


def _validate_runtime(proof):
    require(proof.get('parameter_versions_unchanged') is True, 'Missing post-case parameter attestation')
    require(proof.get('training_performed') is False and proof.get('all_parameters_frozen') is True, 'Training is forbidden')
    require(proof.get('weights_verified_before_load') is True, 'Model file hashes were not verified')
    require(proof.get('model_id') == 'Qwen/Qwen3-4B' and proof.get('adapter_scope') == 'revit65_feedback_v1', 'Wrong model/adapter')


def seal_record(pack, protocol_signature, row, runtime_proof):
    _validate_row(pack, row)
    _validate_runtime(runtime_proof)
    result = deepcopy(row)
    require('checkpoint' not in result, 'Checkpoint already sealed')
    result['checkpoint'] = {'schema': 'bim_insight_feedback_case_checkpoint_v1',
        'protocol_signature': protocol_signature, 'full_pack_signature': pack['signature'],
        'runtime': deepcopy(runtime_proof)}
    result['checkpoint_signature'] = digest(result)
    return result


def verify_record(pack, protocol_signature, row):
    proof = row.get('checkpoint')
    require(isinstance(proof, dict), 'Missing checkpoint; do not promote interrupted legacy results')
    require(proof.get('schema') == 'bim_insight_feedback_case_checkpoint_v1', 'Unknown checkpoint')
    require(proof.get('protocol_signature') == protocol_signature and proof.get('full_pack_signature') == pack['signature'], 'Checkpoint scope changed')
    require(row.get('checkpoint_signature') == digest({k: v for k, v in row.items() if k != 'checkpoint_signature'}), 'Checkpoint content changed')
    _validate_runtime(proof['runtime'])
    _validate_row(pack, row)


def pending_cases(pack, protocol_signature, records, *, limit=64):
    require(type(limit) is int and 1 <= limit <= 64, 'Segment limit is 1–64 cases')
    completed = set()
    for row in records:
        require(row.get('case_id') not in completed, 'Duplicate checkpoint result')
        verify_record(pack, protocol_signature, row)
        completed.add(row['case_id'])
    return [value for value in pack['cases'] if value['case_id'] not in completed][:limit]


def write_atomic_checkpoint(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.pending')
    if path.exists() or temporary.exists():
        raise FileExistsError('Existing checkpoint or interrupted draft must be preserved')
    with temporary.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    # A hard-link publication is atomic and never replaces a competing final file.
    os.link(temporary, path)
    temporary.unlink()


def validate_job_binding(job, protocol):
    for job_key, protocol_key in [('manifest', 'model_manifest'), ('adapter', 'adapter'), ('code_hashes', 'code_hashes')]:
        require(job.get(job_key) == protocol[protocol_key], 'Job differs from sealed protocol: ' + job_key)
    require(job.get('variant') == protocol['variant'], 'Wrong recovery model branch')
    require(job.get('phase') == 'primary' and job.get('sealed') is True, 'Sealed primary job required')
    require(job.get('seed') == 42 and job.get('max_input_tokens') == 4096 and job.get('max_new_tokens') == 1536
            and job.get('minimum_available_bytes') == 1024**3, 'Serving/seed/reserve settings changed')


def segment_ready(directory):
    directory = Path(directory)
    ready = (directory / 'cases.json').is_file() and (directory / 'job.json').is_file()
    if not ready:
        evidence = list((directory / 'output/cases').glob('*')) + list((directory / 'output').glob('result.json*'))
        require(not evidence, 'Segment metadata is missing alongside case evidence')
    return ready


@contextmanager
def locked_resume_snapshot(path, collector):
    import msvcrt
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+b') as stream:
        stream.seek(0, 2)
        if stream.tell() == 0:
            stream.write(b'1'); stream.flush()
        stream.seek(0)
        try: msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError: raise RuntimeError('Recovery job already owned; no stale snapshot collected') from None
        try: yield collector()
        finally:
            stream.seek(0); msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def runtime_stop_reason(*, elapsed_total, elapsed_segment, available, rss, native):
    if native: return 'native_started_no_overlap'
    if available < 1024**3: return 'system_memory_reserve'
    if rss > 6*1024**3: return 'owned_rss_limit'
    if elapsed_total >= 8*3600: return 'job_timeout'
    if elapsed_segment >= 3600: return 'segment_timeout'
    return None


def aggregate_checkpoint_results(pack, protocol_signature, records, *, cases_sha256, model, final_model_files_verified):
    require(final_model_files_verified is True, 'Final model file checks must actually succeed')
    records = list(records)
    pending_cases(pack, protocol_signature, records, limit=64)
    provenance = {'variant': pack['variant'], 'cases_sha256': cases_sha256, 'model': model,
        'proof_scope': 'per_case_parameters_and_model_files_before_load_and_at_aggregate',
        'case_checkpoint_count': len(records), 'weights_verified_before_after': True,
        'parameter_versions_unchanged': True, 'training_performed': False}
    coverage = expand_full_results(pack, records, run_metadata=provenance, expected_cases_sha256=cases_sha256)
    return {'coverage': coverage, 'provenance': provenance}
