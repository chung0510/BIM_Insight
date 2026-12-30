"""Training safety contracts; tiny tensors never load the configured 4B model."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[2]
SCOPE = 'heldout_building_agreement_with_delegated_ai_labels'


def config(**changes):
    locked = json.loads((ROOT / 'backend/app/qwen-model.json').read_text(encoding='utf-8'))
    return {'model_id': locked['model_id'], 'revision': locked['revision'],
            'model_directory': str(ROOT / 'local-test-model'),
            'weight_files': {k: v for k, v in locked['files'].items() if k.endswith('.safetensors')},
            'device': 'cpu', 'dtype': 'float16', 'lora_rank': 4, 'lora_last_layers': 2,
            'context_length': 1536, 'max_optimizer_updates': 4, 'gradient_accumulation_steps': 1,
            'train_examples': 4, 'validation_examples': 2, 'test_examples': 2,
            'validation_interval': 2, 'learning_rate': 0.0001, 'seed': 20261123,
            'wall_time_seconds': 3600, 'max_rss_bytes': 12 * 1024**3,
            'min_available_bytes': 2 * 1024**3, 'threads': 4, 'max_new_tokens': 768, **changes}


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def example(split, token, criterion):
    from backend.app.revit_feedback import build_evidence, prompt_messages
    from backend.research.revit65 import validate_report
    from backend.research.revit65_dataset import training_messages
    report = json.loads((ROOT / 'data/exports/revit_duplex_2026-11-21/native/report.json').read_text(encoding='utf-8'))
    normalized = validate_report(report)
    normalized['source']['sha256'] = token * 64
    evidence = build_evidence(normalized, [criterion])
    prompt = training_messages(evidence)
    target = json.loads(prompt_messages(evidence)[1]['content'])['response_template']
    return {'messages': [*prompt, {'role': 'assistant', 'content': json.dumps(target, ensure_ascii=False, separators=(',', ':'))}],
            'evidence': evidence,
            'metadata': {'case_id': split + ':' + criterion, 'group_id': split + '-building', 'split': split,
                         'source_sha256': token * 64, 'origin_sha256': token * 64,
                         'rubric_sha256': evidence['rubric']['sha256'], 'prompt_sha256': digest(prompt),
                         'train_eligible': True, 'label_provenance': 'ai_delegated',
                         'expert_accepted': False, 'independent_test_eligible': False}}


def dataset(tmp_path):
    rows = {'train': [example('train', 'a', 'M01')],
            'validation': [example('validation', 'b', 'M02')],
            'test': [example('test', 'c', 'M03')]}
    ready = {'schema': 'bim_insight_revit65_dataset_readiness_v1', 'training_ready': True,
             'blocked_reasons': [], 'domain_accuracy': None, 'evaluation_scope': SCOPE,
             'rubric_sha256': rows['train'][0]['metadata']['rubric_sha256'], 'files': {},
             'split_group_ids': {}, 'split_case_ids': {}, 'split_prompt_hashes': {}, 'sources': []}
    for split, values in rows.items():
        path = tmp_path / (split + '.jsonl')
        path.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in values), encoding='utf-8')
        ready['files'][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        ready['split_group_ids'][split] = [values[0]['metadata']['group_id']]
        ready['split_case_ids'][split] = [values[0]['metadata']['case_id']]
        ready['split_prompt_hashes'][split] = [values[0]['metadata']['prompt_sha256']]
        ready['sources'].append({key: values[0]['metadata'][key] for key in ('split', 'group_id', 'source_sha256', 'origin_sha256')})
    (tmp_path / 'readiness.json').write_text(json.dumps(ready), encoding='utf-8')
    return ready, rows


def test_plan_rejects_unbounded_runs_and_any_existing_adapter_configuration():
    from backend.research.revit65_train import validate_config
    validate_config(config())
    validate_config(config(device='cuda', dtype='nf4', cuda_memory_fraction=.96))
    for changes in ({'device': 'cuda'}, {'dtype': 'float32'}, {'max_optimizer_updates': 9},
                    {'max_optimizer_updates': 0}, {'lora_last_layers': 36}, {'lora_rank': 16},
                    {'learning_rate': float('nan')}, {'adapter': 'ARCH-STR'}, {'revision': '0' * 40},
                    {'wall_time_seconds': 999999}, {'max_rss_bytes': 99 * 1024**3}):
        with pytest.raises(ValueError):
            validate_config(config(**changes))


def test_preparation_verifies_train_and_validation_without_opening_test(tmp_path, monkeypatch):
    from backend.research.revit65_train import load_dataset
    dataset(tmp_path)
    original = Path.read_bytes
    def read_bytes(path):
        if path.name == 'test.jsonl':
            raise AssertionError('sealed test was opened during preparation')
        return original(path)
    monkeypatch.setattr(Path, 'read_bytes', read_bytes)
    result = load_dataset(tmp_path)
    assert set(result['rows']) == {'train', 'validation'}
    assert result['readiness']['domain_accuracy'] is None
    assert result['readiness']['evaluation_scope'] == SCOPE


@pytest.mark.parametrize('kind', ['group', 'origin', 'prompt', 'hash', 'provenance'])
def test_leakage_tampering_and_ai_expert_claims_fail_before_tokenizer_load(tmp_path, kind):
    from backend.research.revit65_train import load_dataset
    ready, rows = dataset(tmp_path)
    if kind == 'group':
        ready['split_group_ids']['test'] = ready['split_group_ids']['train']
    elif kind == 'origin':
        ready['sources'][2]['origin_sha256'] = 'a' * 64
    elif kind == 'prompt':
        ready['split_prompt_hashes']['test'] = ready['split_prompt_hashes']['validation']
    elif kind == 'hash':
        (tmp_path / 'train.jsonl').write_text('changed', encoding='utf-8')
    else:
        rows['train'][0]['metadata']['expert_accepted'] = True
        path = tmp_path / 'train.jsonl'
        path.write_text(json.dumps(rows['train'][0]) + '\n', encoding='utf-8')
        ready['files']['train.jsonl'] = hashlib.sha256(path.read_bytes()).hexdigest()
    (tmp_path / 'readiness.json').write_text(json.dumps(ready), encoding='utf-8')
    with pytest.raises(ValueError):
        load_dataset(tmp_path)


def test_test_content_is_hash_checked_only_when_explicitly_opened_for_comparison(tmp_path):
    from backend.research.revit65_train import load_dataset
    dataset(tmp_path)
    (tmp_path / 'test.jsonl').write_text('tampered', encoding='utf-8')
    assert 'test' not in load_dataset(tmp_path)['rows']
    with pytest.raises(ValueError, match='fingerprint'):
        load_dataset(tmp_path, include_test=True)


def test_unrelated_development_sources_in_export_inventory_are_not_training_inputs(tmp_path):
    from backend.research.revit65_train import load_dataset
    ready, _ = dataset(tmp_path)
    ready['split_group_ids']['development'] = ['reference-building']
    ready['sources'].append({'split': 'development', 'group_id': 'reference-building',
                             'source_sha256': 'd' * 64, 'origin_sha256': 'd' * 64})
    (tmp_path / 'readiness.json').write_text(json.dumps(ready), encoding='utf-8')
    assert set(load_dataset(tmp_path)['rows']) == {'train', 'validation'}


def test_explicitly_deduplicated_source_can_have_zero_prepared_cases(tmp_path):
    from backend.research.revit65_train import load_dataset
    ready, _ = dataset(tmp_path)
    extra = {'split': 'train', 'group_id': 'excluded-building', 'source_sha256': 'd' * 64,
             'origin_sha256': 'd' * 64, 'prepared_case_count': 0}
    ready['sources'].append(extra)
    (tmp_path / 'readiness.json').write_text(json.dumps(ready), encoding='utf-8')
    assert len(load_dataset(tmp_path)['rows']['train']) == 1
    for count in (1, -1, False, None):
        extra['prepared_case_count'] = count
        (tmp_path / 'readiness.json').write_text(json.dumps(ready), encoding='utf-8')
        with pytest.raises(ValueError):
            load_dataset(tmp_path)


def test_prepared_source_count_must_match_rows_in_the_opened_split(tmp_path):
    from backend.research.revit65_train import load_dataset
    ready, _ = dataset(tmp_path)
    ready['sources'][0]['prepared_case_count'] = 2
    (tmp_path / 'readiness.json').write_text(json.dumps(ready), encoding='utf-8')
    with pytest.raises(ValueError, match='source count'):
        load_dataset(tmp_path)


class LengthTokenizer:
    eos_token_id = 99
    def apply_chat_template(self, messages, **_kwargs):
        return [1] * len(messages[1]['content'])
    def encode(self, content, **_kwargs):
        return [2] * len(content)


def test_short_complete_examples_are_selected_without_truncating_json():
    from backend.research.revit65_train import select_examples
    rows = []
    for case, group, prompt, answer in [('large', 'a', 'x' * 10, '{}'), ('a-short', 'a', 'x', '{}'), ('b-short', 'b', 'xx', '{}')]:
        rows.append({'messages': [{'role': 'system', 'content': 'rules'}, {'role': 'user', 'content': prompt}, {'role': 'assistant', 'content': answer}],
                     'metadata': {'case_id': case, 'group_id': group}})
    original = copy.deepcopy(rows)
    selected, encoded, report = select_examples(LengthTokenizer(), rows, limit=2, context_length=8)
    assert [row['metadata']['case_id'] for row in selected] == ['a-short', 'b-short']
    assert len(encoded['a-short']['input_ids']) == 4
    assert encoded['a-short']['labels'] == [-100, 2, 2, 99]
    assert report['excluded_case_ids']['over_context'] == ['large']
    assert report['truncated_examples'] == 0
    assert rows == original


def test_output_quality_distinguishes_bad_citations_and_unsupported_claims():
    from backend.research.revit65_train import quality_metrics
    row = example('test', 'c', 'M03')
    target = row['messages'][-1]['content']
    assert quality_metrics(target, row)['validator_pass'] is True
    altered = json.loads(target)
    altered['findings'][0]['evidence_ids'] = ['M99']
    result = quality_metrics(json.dumps(altered), row)
    assert result['format_pass'] is True and result['citations_pass'] is False
    assert result['validator_pass'] is False and result['reason'] == 'citations'
    altered = json.loads(target)
    altered['findings'][0]['observation'] = 'A new unsupported observation.'
    result = quality_metrics(json.dumps(altered), row)
    assert result['grounding_pass'] is False and result['reason'] == 'unsupported_claim'
    assert quality_metrics('unfinished {', row)['format_pass'] is False
    duplicated = target.replace('"requires_review":true', '"requires_review":true,"requires_review":true')
    result = quality_metrics(duplicated, row)
    assert result['format_pass'] is False and result['reason'] == 'json'


def test_watchdog_terminates_an_overdue_process():
    from backend.research.revit65_train import run_bounded_process
    result = run_bounded_process([sys.executable, '-c', 'import time; time.sleep(5)'],
                                 wall_seconds=.3, max_rss_bytes=512 * 1024**2,
                                 min_available_bytes=0, poll_seconds=.02)
    assert result['limit_reason'] == 'wall_time_limit'
    assert result['returncode'] != 0
    assert result['wall_seconds'] < 3
    assert result['process_tree_rss_peak_bytes'] > 0


def test_completion_only_suffix_loss_matches_full_shifted_labels():
    torch = pytest.importorskip('torch')
    from transformers import Qwen3Config, Qwen3ForCausalLM
    from backend.research.revit65_train import completion_loss
    torch.manual_seed(7)
    model = Qwen3ForCausalLM(Qwen3Config(vocab_size=32, hidden_size=16, intermediate_size=24,
                                        num_hidden_layers=2, num_attention_heads=2,
                                        num_key_value_heads=1, head_dim=8)).eval()
    encoded = {'input_ids': [1, 4, 5, 6, 7], 'attention_mask': [1] * 5, 'labels': [-100, -100, -100, 6, 7]}
    tensors = {k: torch.tensor([v]) for k, v in encoded.items()}
    expected = model(**tensors).loss
    measured = completion_loss(model, encoded)
    assert float(measured.detach()) == pytest.approx(float(expected.detach()), rel=1e-6)


def test_two_real_optimizer_updates_change_only_tiny_lora_tensors():
    torch = pytest.importorskip('torch')
    from transformers import Qwen3Config, Qwen3ForCausalLM
    from peft import LoraConfig, get_peft_model, get_peft_model_state_dict
    from backend.research.revit65_train import completion_loss, fit_steps, tensor_fingerprint
    torch.manual_seed(7)
    base = Qwen3ForCausalLM(Qwen3Config(vocab_size=32, hidden_size=16, intermediate_size=24,
                                       num_hidden_layers=2, num_attention_heads=2,
                                       num_key_value_heads=1, head_dim=8))
    model = get_peft_model(base, LoraConfig(r=2, lora_alpha=4, target_modules=['q_proj', 'v_proj'],
                                           layers_to_transform=[1], task_type='CAUSAL_LM', lora_dropout=0., bias='none'))
    before_base = tensor_fingerprint(model, adapter=False)
    before = {k: v.clone() for k, v in get_peft_model_state_dict(model).items()}
    rows = [{'metadata': {'case_id': 'tiny', 'group_id': 'tiny-building'}}]
    encoded = {'tiny': {'input_ids': [1, 4, 5, 6, 7], 'attention_mask': [1] * 5, 'labels': [-100, -100, -100, 6, 7]}}
    def evaluate():
        with torch.no_grad():
            return {'token_loss': float(completion_loss(model.eval(), encoded['tiny']))}
    result, state = fit_steps(model, rows, encoded, config(max_optimizer_updates=2, validation_interval=1), evaluate)
    assert result['optimizer_steps'] == 2
    assert result['adapter_changed'] is True
    assert len(result['losses']) == 2 and all(loss > 0 for loss in result['losses'])
    assert tensor_fingerprint(model, adapter=False) == before_base
    assert any(not torch.equal(before[k], state[k]) for k in before)


def test_cli_refuses_to_overwrite_configuration_before_model_io(tmp_path):
    path = tmp_path / 'config.json'
    path.write_bytes(b'{"preserve":true}')
    result = subprocess.run([sys.executable, '-m', 'backend.research.revit65_train', '--config', str(path),
                             '--dataset', str(tmp_path / 'absent'), '--output', str(path),
                             '--adapter-dir', str(tmp_path / 'adapter'), '--validate-only'],
                            cwd=ROOT, capture_output=True, timeout=20)
    assert result.returncode == 2
    assert b'overwrite' in result.stderr.lower()
    assert path.read_bytes() == b'{"preserve":true}'
    assert not (tmp_path / 'adapter').exists()
