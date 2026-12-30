import copy
import json

import pytest

from test_revit65 import candidate
from test_revit65_full_feedback import sources, response_record


@pytest.fixture
def recovery_pack(candidate):
    from backend.research.revit65_full_feedback import build_full_pack
    return build_full_pack(sources(candidate), expected_buildings=2)


def checkpoint(pack, index=0, *, text=None):
    from backend.research.revit65_checkpoints import seal_record
    from backend.research.revit65_benchmark_v2 import case_messages, digest
    value = pack['cases'][index]
    row = response_record(pack, value, text=text)
    row.update(criterion_id=value['criterion_id'], cohort=value['cohort'], state=value['state'])
    row['attempts'][0]['prompt_sha256'] = digest(case_messages(value, pack['variant']))
    return seal_record(pack, 'a' * 64, row, {
        'parameter_versions_unchanged': True, 'training_performed': False,
        'all_parameters_frozen': True, 'weights_verified_before_load': True,
        'model_id': 'Qwen/Qwen3-4B', 'adapter_scope': 'revit65_feedback_v1',
    })


def test_resume_skips_both_valid_and_rejected_completed_cases(recovery_pack):
    from backend.research.revit65_checkpoints import pending_cases
    records = [checkpoint(recovery_pack), checkpoint(recovery_pack, 1, text='invalid JSON')]
    pending = pending_cases(recovery_pack, 'a' * 64, records, limit=3)
    assert [value['case_id'] for value in pending] == [v['case_id'] for v in recovery_pack['cases'][2:5]]
    assert records[1]['attempts'][0]['validation']['valid'] is False


def test_partial_v3_outputs_cannot_be_promoted_to_attested_primary_records(recovery_pack):
    from backend.research.revit65_checkpoints import pending_cases
    legacy = response_record(recovery_pack, recovery_pack['cases'][0])
    with pytest.raises(ValueError, match='checkpoint'):
        pending_cases(recovery_pack, 'a' * 64, [legacy], limit=64)


@pytest.mark.parametrize('mutation', ['text', 'protocol', 'runtime', 'duplicate'])
def test_resume_rejects_tampering_scope_changes_and_duplicate_results(recovery_pack, mutation):
    from backend.research.revit65_checkpoints import pending_cases
    row = checkpoint(recovery_pack)
    records = [row]
    if mutation == 'text': row['attempts'][0]['text'] = 'changed'
    if mutation == 'protocol': row['checkpoint']['protocol_signature'] = 'b' * 64
    if mutation == 'runtime': row['checkpoint']['runtime']['parameter_versions_unchanged'] = False
    if mutation == 'duplicate': records.append(copy.deepcopy(row))
    with pytest.raises(ValueError): pending_cases(recovery_pack, 'a' * 64, records, limit=64)


def test_checkpoint_recomputes_validation_instead_of_trusting_valid_flags(recovery_pack):
    from backend.research.revit65_checkpoints import seal_record
    from backend.research.revit65_benchmark_v2 import case_messages, digest
    case = recovery_pack['cases'][0]
    row = response_record(recovery_pack, case, text='not JSON')
    row.update(criterion_id=case['criterion_id'], cohort=case['cohort'], state=case['state'])
    row['attempts'][0]['prompt_sha256'] = digest(case_messages(case, recovery_pack['variant']))
    row['attempts'][0]['validation']['valid'] = True
    proof = {'parameter_versions_unchanged': True, 'training_performed': False,
             'all_parameters_frozen': True, 'weights_verified_before_load': True,
             'model_id': 'Qwen/Qwen3-4B', 'adapter_scope': 'revit65_feedback_v1'}
    with pytest.raises(ValueError): seal_record(recovery_pack, 'a' * 64, row, proof)


def test_atomic_checkpoint_does_not_replace_existing_evidence_or_treat_pending_file_as_complete(tmp_path):
    from backend.research.revit65_checkpoints import write_atomic_checkpoint
    path = tmp_path / 'case.json'
    path.with_suffix('.json.pending').write_text('{interrupted', encoding='utf-8')
    with pytest.raises(FileExistsError): write_atomic_checkpoint(path, {'attempt': 1})
    assert not path.exists()
    other = tmp_path / 'complete.json'
    write_atomic_checkpoint(other, {'attempt': 1})
    with pytest.raises(FileExistsError): write_atomic_checkpoint(other, {'attempt': 2})
    assert json.loads(other.read_text(encoding='utf-8')) == {'attempt': 1}


def test_attested_records_can_reach_the_frozen_full_expander_without_forging_legacy_proof(recovery_pack):
    from backend.research.revit65_checkpoints import aggregate_checkpoint_results
    from test_revit65_full_feedback import model_run
    result = aggregate_checkpoint_results(recovery_pack, 'a' * 64, [checkpoint(recovery_pack)],
        cases_sha256='b' * 64, model=model_run(recovery_pack)['model'], final_model_files_verified=True)
    assert result['coverage']['inference_completed_slots'] == 2
    assert result['coverage']['missing_slots'] == 128
    assert result['provenance']['proof_scope'] == 'per_case_parameters_and_model_files_before_load_and_at_aggregate'
    assert result['provenance']['case_checkpoint_count'] == 1


def test_aggregate_cannot_claim_disk_verification_or_use_unattested_legacy(recovery_pack):
    from backend.research.revit65_checkpoints import aggregate_checkpoint_results
    from test_revit65_full_feedback import model_run
    with pytest.raises(ValueError):
        aggregate_checkpoint_results(recovery_pack, 'a' * 64, [checkpoint(recovery_pack)],
            cases_sha256='b' * 64, model=model_run(recovery_pack)['model'], final_model_files_verified=False)


@pytest.mark.parametrize('field', ['manifest', 'adapter', 'code_hashes'])
def test_worker_rejects_configuration_that_weakens_the_sealed_protocol(field):
    from backend.research.revit65_checkpoints import validate_job_binding
    protocol={'variant':'qwen3_adapter500','model_manifest':{'files':{'weights':'a'*64}},
              'adapter':{'scope':'revit65_feedback_v1','files':{'adapter':'b'*64}},'code_hashes':{'worker':'c'*64}}
    job={'variant':protocol['variant'],'manifest':copy.deepcopy(protocol['model_manifest']),
         'adapter':copy.deepcopy(protocol['adapter']),'code_hashes':copy.deepcopy(protocol['code_hashes']),
         'max_input_tokens':4096,'max_new_tokens':1536,'seed':42,'minimum_available_bytes':1024**3,'phase':'primary','sealed':True}
    validate_job_binding(job,protocol)
    job[field]={}
    with pytest.raises(ValueError):validate_job_binding(job,protocol)


def test_interrupted_empty_segment_setup_does_not_block_resume(tmp_path):
    from backend.research.revit65_checkpoints import segment_ready
    segment=tmp_path/'0001';segment.mkdir()
    assert segment_ready(segment) is False
    (segment/'cases.json').write_text('{}',encoding='utf-8')
    assert segment_ready(segment) is False
    (segment/'job.json').write_text('{}',encoding='utf-8')
    assert segment_ready(segment) is True


def test_missing_segment_metadata_with_case_evidence_is_an_integrity_error(tmp_path):
    from backend.research.revit65_checkpoints import segment_ready
    segment=tmp_path/'0001';(segment/'output/cases').mkdir(parents=True)
    (segment/'output/cases/one.json').write_text('{}',encoding='utf-8')
    with pytest.raises(ValueError):segment_ready(segment)


def test_resume_snapshot_is_collected_only_after_exclusive_ownership(tmp_path):
    from backend.research.revit65_checkpoints import locked_resume_snapshot
    lock=tmp_path/'runner.lock';seen=[]
    with locked_resume_snapshot(lock,lambda: seen.append('outer') or ['fresh']):
        with pytest.raises(RuntimeError):
            with locked_resume_snapshot(lock,lambda: seen.append('stale')):
                pass
    with locked_resume_snapshot(lock,lambda: seen.append('next') or ['updated']) as snapshot:
        assert snapshot==['updated']
    assert seen==['outer','next']


def test_global_deadline_is_enforced_even_for_a_recent_segment():
    from backend.research.revit65_checkpoints import runtime_stop_reason
    assert runtime_stop_reason(elapsed_total=28800.1,elapsed_segment=10,available=5*1024**3,rss=1024**3,native=False)=='job_timeout'
    assert runtime_stop_reason(elapsed_total=20,elapsed_segment=10,available=5*1024**3,rss=1024**3,native=False) is None
