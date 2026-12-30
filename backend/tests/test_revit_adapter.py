import copy
import hashlib
import json
from pathlib import Path

import pytest

from app.ai import AiConfig, AiService, MODEL
from test_ai_adapter import files

POLICY = json.loads((Path(__file__).resolve().parents[1] / 'app/revit65-release.json').read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def candidate_files(tmp_path):
    directory = files(tmp_path)
    base = tmp_path / 'base'
    base.mkdir()
    hashes = {name: sha(directory / name) for name in ('adapter_config.json', 'adapter_model.safetensors')}
    cases = list(POLICY['regression_case_ids'])
    generation = [{'case_id': case, 'validator_pass': True, 'seconds': 2.} for case in cases]
    train_count = len(POLICY['train_case_ids'])
    selection = {split: {'selected_examples': count, 'available_examples': count,
                         'selected_case_ids': list(POLICY[split+'_case_ids']),
                         'excluded_case_ids': {'over_context': [], 'bounded_sample': []}, 'truncated_examples': 0}
                 for split, count in [('train', train_count), ('validation', len(POLICY['validation_case_ids']))]}
    manifest = tmp_path / 'manifest.json'
    manifest.write_text(json.dumps({'files': hashes, 'fine_tuned_scope': 'revit65_source_grounded_feedback_only',
                                    'full_corpus_trained': True, 'base_revision': MODEL['revision'],
                                    'model_id': MODEL['model_id'],'optimizer_steps':train_count,'selected_optimizer_step':train_count}))
    report = {'status': 'completed', 'purpose': 'experimental_revit65_feedback_lora',
              'training_mode': 'corpus', 'prompt_contract': 'revit65_compact_v1',
              'full_corpus_trained': True, 'base_files_unchanged': True, 'base_tensors_unchanged': True,
              'reload_status': 'passed', 'adapter_hash': hashes['adapter_model.safetensors'],
              'domain_accuracy': None, 'expert_accuracy': None,
              'rubric_sha256': '81e23e778541b2f0023c1303e99e2b4cc3823c11ff2921b49d3b23fca6c8727c',
              'readiness_sha256':POLICY['readiness_sha256'],
              'config':json.loads((Path(__file__).resolve().parents[1]/'research/configs/revit65-corpus.json').read_text()),
              'heldout_evaluation_role': 'fixed_regression_after_pilot', 'test_opened_for_selection': False,
              'selection': selection,
              'optimizer_steps':train_count,'selected_optimizer_step':train_count,
              'processed_case_ids_per_update':[[case] for case in selection['train']['selected_case_ids']],
              'epoch_coverage': [{'epoch': 1, 'examples': train_count, 'unique_examples': train_count,
                                  'case_ids': list(selection['train']['selected_case_ids']), 'complete': True}],
              'baseline_validation': {'token_loss': .1}, 'selected_adapter_validation': {'token_loss': .09},
              'test_selection': {'selected_case_ids': cases, 'selected_examples': 12,
                                 'selected_group_ids': list(POLICY['regression_group_ids']),
                                 'sampling':POLICY['regression_sampling'],
                                 'category_counts': {'passed': 4, 'failed': 4, 'manual_pending': 4}},
              'heldout_comparison': {name: {'generation': copy.deepcopy(generation)} for name in ('base', 'adapter')},
              'manifest': str(manifest), 'manifest_sha256': sha(manifest)}
    path = tmp_path / 'training.json'
    path.write_text(json.dumps(report))
    return directory, base, path, report


@pytest.mark.parametrize('selected_step', [100, None])
def test_revit_provenance_identifies_dataset_and_actual_selected_exposure(tmp_path, selected_step):
    from app.ai_adapter import revit_adapter_settings, model_provenance
    directory, base, path, report = candidate_files(tmp_path)
    count = len(POLICY['train_case_ids'])
    step = selected_step or count
    exposure = {'optimizer_steps': step, 'examples': step, 'unique_examples': step,
                'all_training_cases_seen': step == count}
    manifest_path = Path(report['manifest'])
    saved = json.loads(manifest_path.read_text())
    saved.update(run_full_corpus_trained=True, full_corpus_trained=step == count,
                 selected_optimizer_step=step, selected_training_exposure=exposure)
    manifest_path.write_text(json.dumps(saved))
    report.update(selected_optimizer_step=step, selected_training_exposure=exposure,
                  manifest_sha256=sha(manifest_path))
    path.write_text(json.dumps(report))
    settings = revit_adapter_settings(directory, path, MODEL, base)
    provenance = model_provenance(MODEL, settings)['adapter']
    assert provenance['name'] == directory.name
    assert provenance['training_examples'] == count
    assert provenance['selected_training_examples'] == step
    assert provenance['training_report_sha256'] == sha(path)


def test_revit_worker_cannot_claim_a_different_training_sample_count(tmp_path):
    from app.ai_adapter import revit_adapter_settings, model_provenance
    directory, base, path, _ = candidate_files(tmp_path)
    settings = revit_adapter_settings(directory, path, MODEL, base)
    service = object.__new__(AiService)
    service.config = AiConfig(python='python.exe', model_directory=str(base), revit_adapter=settings)
    expected = model_provenance(MODEL, settings)
    claimed = copy.deepcopy(expected)
    claimed['adapter']['training_examples'] = 1
    with pytest.raises(Exception) as error:
        service.model_provenance({'model': claimed, 'metrics': {'adapter_verified': True}}, use_adapter='revit65')
    assert getattr(error.value, 'detail', None) == 'ai_unavailable'


def test_revit_provenance_rejects_a_report_changed_after_configuration(tmp_path):
    from app.ai_adapter import revit_adapter_settings, model_provenance
    directory, base, path, _ = candidate_files(tmp_path)
    settings = revit_adapter_settings(directory, path, MODEL, base)
    path.write_bytes(b'changed report after configuration')
    with pytest.raises(ValueError, match='ai_adapter_'):
        model_provenance(MODEL, settings)


@pytest.mark.parametrize('change', ['changed', 'removed'])
def test_revit_service_reports_unavailable_when_pinned_training_receipt_changes(tmp_path, change):
    from fastapi import HTTPException
    from app.ai_adapter import revit_adapter_settings
    directory, base, path, _ = candidate_files(tmp_path)
    settings = revit_adapter_settings(directory, path, MODEL, base)
    service = object.__new__(AiService)
    service.config = AiConfig(python='python.exe', model_directory=str(base), revit_adapter=settings)
    if change == 'removed':
        path.unlink()
    else:
        path.write_bytes(b'changed report after successful inference')
    with pytest.raises(HTTPException) as error:
        service.model_provenance({'metrics': {'adapter_verified': True}}, use_adapter='revit65')
    assert error.value.status_code == 503
    assert error.value.detail == 'ai_adapter_hash_mismatch'


def test_revit_adapter_is_hash_bound_to_full_training_and_fixed_regression(tmp_path):
    from app.ai_adapter import revit_adapter_settings, verify_adapter, model_provenance
    directory, base, report_path, _ = candidate_files(tmp_path)
    settings = revit_adapter_settings(directory, report_path, MODEL, base)
    verify_adapter(settings, MODEL, base)
    assert settings['scope'] == 'revit65_feedback_v1'
    assert model_provenance(MODEL, settings)['adapter']['scope'] == 'revit65_feedback_v1'
    report_path.write_bytes(b'changed')
    with pytest.raises(ValueError, match='ai_adapter_'):
        verify_adapter(settings, MODEL, base)


@pytest.mark.parametrize('failure', ['pilot', 'corpus', 'reload', 'scores', 'coverage', 'subset',
                                     'quality', 'latency', 'loss', 'cases', 'manifest',
                                     'corpus_identity','regression_identity','selected_partial','smaller_corpus'])
def test_revit_adapter_refuses_incomplete_unbound_or_regressed_candidates(tmp_path, failure):
    from app.ai_adapter import revit_adapter_settings
    directory, base, path, report = candidate_files(tmp_path)
    if failure == 'pilot': report['training_mode'] = 'pilot'
    if failure == 'corpus': report['full_corpus_trained'] = False
    if failure == 'reload': report['reload_status'] = 'failed'
    if failure == 'scores': report['domain_accuracy'] = 1.
    if failure == 'coverage': report['epoch_coverage'][0]['case_ids'][0] = 'another-case'
    if failure == 'subset': report['selection']['train']['available_examples'] = 356
    if failure == 'quality': report['heldout_comparison']['adapter']['generation'][0]['validator_pass'] = False
    if failure == 'latency': report['heldout_comparison']['adapter']['generation'][0]['seconds'] = 20.
    if failure == 'loss': report['selected_adapter_validation']['token_loss'] = .2
    if failure == 'cases': report['heldout_comparison']['adapter']['generation'][0]['case_id'] = 'uncompared'
    if failure == 'corpus_identity':report['readiness_sha256']='f'*64
    if failure == 'regression_identity':
        report['test_selection']['selected_case_ids'][0]='substitute-case'
        for name in ('base','adapter'):report['heldout_comparison'][name]['generation'][0]['case_id']='substitute-case'
    if failure == 'selected_partial':report['selected_optimizer_step']=100
    if failure == 'smaller_corpus':
        for split in ('train','validation'):
            report['selection'][split].update(selected_examples=1,available_examples=1,selected_case_ids=[split+'-only'])
        report['epoch_coverage']=[{'epoch':1,'examples':1,'unique_examples':1,'case_ids':['train-only'],'complete':True}]
    if failure == 'manifest':
        manifest = directory.parent / 'manifest.json'
        manifest.write_bytes(b'changed')
    path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match='ai_adapter_'):
        revit_adapter_settings(directory, path, MODEL, base)


def test_revit_and_arch_str_adapters_have_separate_configuration_and_provenance(tmp_path):
    from app.ai_adapter import adapter_settings, revit_adapter_settings, model_provenance
    directory, base, path, _ = candidate_files(tmp_path)
    pair_parent=tmp_path/'pair';pair_parent.mkdir()
    pair_directory=files(pair_parent)
    (pair_directory/'adapter_model.safetensors').write_bytes(b'distinct ARCH STR fixture')
    pair = adapter_settings(pair_directory, MODEL, base)
    pair['scope']='pair_feedback_pilot'
    revit = revit_adapter_settings(directory, path, MODEL, base)
    service = object.__new__(AiService)
    service.config = AiConfig(python='python.exe', model_directory=str(base), adapter=pair, revit_adapter=revit)
    for mode, settings in [(False, None), (True, pair), ('revit65', revit)]:
        expected = model_provenance(MODEL, settings)
        result = {'model': expected, 'metrics': {'adapter_verified': bool(settings)}}
        assert service.model_provenance(result, use_adapter=mode) == expected
    expected = model_provenance(MODEL, pair)
    with pytest.raises(Exception):
        service.model_provenance({'model': expected, 'metrics': {'adapter_verified': True}}, use_adapter='revit65')


def test_compact_prompt_stays_identical_to_frozen_training_examples():
    from pathlib import Path
    from app.revit_feedback import compact_prompt_messages, retry_messages
    from backend.research.revit65_dataset import training_messages
    dataset = Path(__file__).resolve().parents[2] / 'data/datasets/revit65_corpus_2026-11-23/dataset'
    for split in ('train', 'validation'):
        for line in (dataset / (split + '.jsonl')).read_text(encoding='utf-8').splitlines():
            row = json.loads(line)
            messages = compact_prompt_messages(row['evidence'])
            assert messages == row['messages'][:-1] == training_messages(row['evidence'])
    assert 'response_template' not in retry_messages(messages, 'citations', compact=True)[0]['content']


def test_configure_revit_adapter_preserves_existing_pair_adapter_and_only_current_workspace(tmp_path, monkeypatch):
    import sys
    from app import ai, settings
    from app.__main__ import main
    from app.ai_adapter import adapter_settings
    directory, base, path, _ = candidate_files(tmp_path)
    (base / 'config.json').write_bytes(b'base fixture')
    monkeypatch.setattr(ai, 'MODEL', {**MODEL, 'files': {'config.json': sha(base / 'config.json')}})
    pair_parent=tmp_path/'pair';pair_parent.mkdir()
    pair_directory=files(pair_parent)
    (pair_directory/'adapter_model.safetensors').write_bytes(b'distinct ARCH STR fixture')
    pair = adapter_settings(pair_directory, MODEL, base)
    pair['scope']='pair_feedback_pilot'
    from app.ai_adapter import RELEASE_POLICY
    monkeypatch.setitem(RELEASE_POLICY,'pair_adapter_files',[pair['files']])
    original = {'python': sys.executable, 'model_directory': str(base), 'adapter': pair}
    monkeypatch.setattr(ai, 'load_settings', lambda *_: copy.deepcopy(original))
    written = []
    monkeypatch.setattr(settings, 'save_settings', lambda *values: written.append(values))
    current = tmp_path / 'current'
    monkeypatch.setenv('BIM_DATA_DIR', str(current))
    monkeypatch.setattr(sys, 'argv', ['bim', '--configure-ai', '--ai-revit-adapter', str(directory),
                                     '--ai-revit-training-report', str(path)])
    main()
    assert len(written) == 1 and written[0][:2] == (current, 'ai')
    assert written[0][2]['adapter'] == pair
    assert written[0][2]['revit_adapter']['scope'] == 'revit65_feedback_v1'
    original = written[0][2]
    # Configuring the other slot must also preserve the newly activated Revit slot.
    monkeypatch.setattr(sys,'argv',['bim','--configure-ai','--ai-python',sys.executable,'--ai-model',str(base),'--ai-adapter',str(pair_directory)])
    main()
    assert written[-1][2]['revit_adapter']==original['revit_adapter']
    original=written[-1][2]
    monkeypatch.setattr(sys, 'argv', ['bim', '--configure-ai', '--clear-ai-revit-adapter'])
    main()
    assert len(written) == 3 and written[-1][2]['adapter']['files'] == pair['files']
    assert 'revit_adapter' not in written[-1][2]


def test_pair_slot_rejects_revit_weights_and_identical_adapter_slots(tmp_path):
    from app.ai_adapter import pair_adapter_settings, revit_adapter_settings
    directory,base,path,_=candidate_files(tmp_path)
    with pytest.raises(ValueError,match='ai_adapter_'):
        pair_adapter_settings(directory,MODEL,base)
    revit=revit_adapter_settings(directory,path,MODEL,base)
    pair={key:value for key,value in revit.items() if key in ('directory','base_model_id','base_revision','peft_version','files')}
    with pytest.raises(ValueError):
        AiConfig(python='python.exe',model_directory=str(base),adapter=pair,revit_adapter=revit)


def test_validation_winner_reports_its_partial_exposure_without_claiming_full_selected_training(tmp_path):
    from app.ai_adapter import revit_adapter_settings, verify_revit_training
    directory,base,path,report=candidate_files(tmp_path)
    step=100
    exposure={'optimizer_steps':step,'examples':step,'unique_examples':step,'all_training_cases_seen':False}
    manifest_path=Path(report['manifest'])
    manifest=json.loads(manifest_path.read_text())
    manifest.update(run_full_corpus_trained=True,full_corpus_trained=False,selected_optimizer_step=step,selected_training_exposure=exposure)
    manifest_path.write_text(json.dumps(manifest))
    report.update(selected_optimizer_step=step,selected_training_exposure=exposure,manifest_sha256=sha(manifest_path))
    path.write_text(json.dumps(report))
    settings=revit_adapter_settings(directory,path,MODEL,base)
    assert verify_revit_training(settings,MODEL)['selected_training_exposure']==exposure


def test_base_configuration_preserves_disabled_revit_slot_in_mirrored_target(tmp_path,monkeypatch):
    import sys
    from app import ai,settings
    from app.ai_adapter import revit_adapter_settings
    from app.__main__ import main
    directory,base,path,_=candidate_files(tmp_path)
    (base/'config.json').write_bytes(b'base fixture')
    monkeypatch.setattr(ai,'MODEL',{**MODEL,'files':{'config.json':sha(base/'config.json')}})
    current=tmp_path/'current';local=tmp_path/'localappdata'
    monkeypatch.setenv('BIM_DATA_DIR',str(current));monkeypatch.setenv('LOCALAPPDATA',str(local))
    source={'python':sys.executable,'model_directory':str(base),'revit_adapter':revit_adapter_settings(directory,path,MODEL,base)}
    monkeypatch.setattr(ai,'load_settings',lambda directory,*_:copy.deepcopy(source) if directory==current else {'python':sys.executable,'model_directory':str(base)})
    written=[];monkeypatch.setattr(settings,'save_settings',lambda *args:written.append(args))
    monkeypatch.setattr(sys,'argv',['bim','--configure-ai','--ai-python',sys.executable,'--ai-model',str(base)])
    main()
    assert len(written)==2 and 'revit_adapter' in written[0][2]
    assert 'revit_adapter' not in written[1][2]
