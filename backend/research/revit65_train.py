"""Bounded, local Revit feedback LoRA experiment; never activates an app adapter."""
import argparse
from contextlib import nullcontext
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import time
from uuid import uuid4

from backend.research.pilot import encode_completion, run_logged


ROOT = Path(__file__).resolve().parents[2]
RUBRIC_SHA256 = '81e23e778541b2f0023c1303e99e2b4cc3823c11ff2921b49d3b23fca6c8727c'
EVALUATION_SCOPE = 'heldout_building_agreement_with_delegated_ai_labels'
SPLITS = ('train', 'validation', 'test')
GIB = 1024**3


def _feedback():
    # The isolated AI environment reuses the existing backend's pure validator dependencies.
    site = ROOT / '.venv/Lib/site-packages'
    if site.is_dir() and str(site) not in sys.path:
        sys.path.append(str(site))
    return importlib.import_module('backend.app.revit_feedback')


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def _file_hash(path):
    with Path(path).open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _sha(value):
    return isinstance(value, str) and bool(re.fullmatch(r'[a-f0-9]{64}', value))


def _locked():
    return json.loads((ROOT / 'backend/app/qwen-model.json').read_text(encoding='utf-8'))


def validate_config(config):
    locked = _locked()
    fields = {'model_id', 'revision', 'model_directory', 'weight_files', 'device', 'dtype', 'lora_rank',
              'lora_last_layers', 'context_length', 'max_optimizer_updates', 'gradient_accumulation_steps',
              'train_examples', 'validation_examples', 'test_examples', 'validation_interval', 'learning_rate',
              'seed', 'wall_time_seconds', 'max_rss_bytes', 'min_available_bytes', 'threads', 'max_new_tokens',
              'cuda_memory_fraction','mode','epochs','checkpoint_interval'}
    _require(isinstance(config, dict) and not set(config) - fields, 'Unknown configuration; existing adapters are forbidden')
    _require(config.get('model_id') == locked['model_id'] and config.get('revision') == locked['revision']
             and config.get('weight_files') == {k: v for k, v in locked['files'].items() if k.endswith('.safetensors')},
             'Use the pinned Qwen base and weight hashes')
    _require(isinstance(config.get('model_directory'), str) and bool(config['model_directory']), 'Missing local model directory')
    corpus=config.get('mode','pilot')=='corpus'
    _require(config.get('mode','pilot') in ('pilot','corpus'),'Unknown training mode')
    if corpus:
        _require(type(config.get('epochs')) is int and 1<=config['epochs']<=3,'Bound corpus training to one through three epochs')
        _require(type(config.get('checkpoint_interval')) is int and 1<=config['checkpoint_interval']<=100,'Invalid checkpoint interval')
    else:
        _require('epochs' not in config and 'checkpoint_interval' not in config,'Epoch/checkpoint settings require corpus mode')
    _require((config.get('device'), config.get('dtype')) in {('cpu', 'float16'), ('cuda', 'nf4')},
             'Use explicit CPU float16 or CUDA NF4; no automatic device fallback')
    for key, low, high in [('lora_rank', 2, 4), ('lora_last_layers', 1, 4), ('context_length', 512, 4096),
                          ('max_optimizer_updates', 1, 30000 if corpus else 8), ('gradient_accumulation_steps', 1, 2),
                          ('train_examples', 1, 10000 if corpus else 16), ('validation_examples', 1, 10000 if corpus else 8), ('test_examples', 1, 16 if corpus else 8),
                          ('validation_interval', 1, 1000 if corpus else 8), ('seed', 0, 2**32 - 1),
                          ('wall_time_seconds', 60, 7200), ('max_rss_bytes', GIB, 14 * GIB),
                          ('min_available_bytes', 0, 8 * GIB), ('threads', 1, 8), ('max_new_tokens', 128, 1536)]:
        _require(type(config.get(key)) is int and low <= config[key] <= high, 'Invalid bounded configuration: ' + key)
    rate = config.get('learning_rate')
    _require(type(rate) in (int, float) and math.isfinite(rate) and 1e-6 <= rate <= 5e-4, 'Invalid learning_rate')
    fraction = config.get('cuda_memory_fraction', .96)
    _require(type(fraction) in (int, float) and math.isfinite(fraction) and .80 <= fraction <= .97, 'Invalid CUDA memory fraction')


def _validate_inventory(ready):
    _require(isinstance(ready, dict) and ready.get('training_ready') is True and not ready.get('blocked_reasons')
             and ready.get('domain_accuracy') is None and ready.get('evaluation_scope') == EVALUATION_SCOPE
             and ready.get('rubric_sha256') == RUBRIC_SHA256, 'Dataset is not accepted for this weak-label experiment')
    for name in ('split_group_ids', 'split_case_ids', 'split_prompt_hashes'):
        inventory = ready.get(name)
        _require(isinstance(inventory, dict) and all(isinstance(inventory.get(s), list) and inventory[s]
                 and all(isinstance(value, str) and value for value in inventory[s]) for s in SPLITS),
                 'Missing sealed split inventory: ' + name)
        for index, split in enumerate(SPLITS):
            _require(all(not set(inventory[split]) & set(inventory[other]) for other in SPLITS[index + 1:]),
                     'Cross-split overlap in ' + name)
    files = ready.get('files', {})
    _require(all(_sha(files.get(split + '.jsonl')) for split in SPLITS), 'Missing pinned split file hashes')
    lineage, source_splits, group_splits = {}, {}, {}
    sources = ready.get('sources')
    _require(isinstance(sources, list) and sources, 'Missing original building lineage inventory')
    for source in sources:
        split, group = source.get('split'), source.get('group_id')
        count = source.get('prepared_case_count')
        _require(split in (*SPLITS, 'development') and isinstance(group, str) and bool(group), 'Source split/group mismatch')
        _require('prepared_case_count' not in source or type(count) is int and count >= 0, 'Invalid prepared source count')
        _require(group in ready['split_group_ids'].get(split, []) or type(count) is int and count == 0, 'Source missing from prepared groups without an explicit zero count')
        _require(group not in group_splits or group_splits[group] == split, 'Building source inventory crosses splits')
        group_splits[group] = split
        for key in ('source_sha256', 'origin_sha256'):
            sha = source.get(key)
            _require(_sha(sha), 'Invalid source/original lineage hash')
            _require(sha not in lineage or lineage[sha] == group, 'Original/source lineage crosses building groups')
            lineage[sha] = group
        source_splits[source['source_sha256']] = (split, group, source['origin_sha256'])
    return source_splits


def load_dataset(directory, *, include_test=False):
    """Inspect sealed test metadata only, until the selected adapter has been saved."""
    directory = Path(directory)
    readiness_path = directory / 'readiness.json'
    raw_ready = readiness_path.read_bytes()
    _require(0 < len(raw_ready) <= 16 * 1024**2, 'Unbounded readiness manifest')
    ready = json.loads(raw_ready)
    sources = _validate_inventory(ready)
    validator = _feedback()
    from backend.research.revit65_dataset import training_messages
    rows = {}
    for split in SPLITS if include_test else SPLITS[:2]:
        path = directory / (split + '.jsonl')
        _require(path.is_file() and 0 < path.stat().st_size <= 32 * 1024**2, 'A bounded nonempty split is required')
        raw = path.read_bytes()
        _require(hashlib.sha256(raw).hexdigest() == ready['files'][path.name], 'Dataset fingerprint mismatch: ' + path.name)
        values = []
        for line in raw.decode('utf-8').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            metadata, messages = row.get('metadata', {}), row.get('messages', [])
            _require(isinstance(metadata, dict) and isinstance(messages, list)
                     and [m.get('role') for m in messages] == ['system', 'user', 'assistant']
                     and all(isinstance(m.get('content'), str) and m['content'].strip() for m in messages),
                     'A complete system/user/assistant example is required')
            _require(metadata.get('train_eligible') is True and metadata.get('split') == split
                     and metadata.get('rubric_sha256') == RUBRIC_SHA256, 'Ineligible training record')
            _require(metadata.get('label_provenance') in ('ai_delegated', 'human'), 'Unaccepted label provenance')
            if metadata['label_provenance'] == 'ai_delegated':
                _require(metadata.get('expert_accepted', False) is False and metadata.get('independent_test_eligible', False) is False,
                         'Delegated AI labels cannot claim independent expert truth')
            group, case, source = metadata.get('group_id'), metadata.get('case_id'), metadata.get('source_sha256')
            _require(group in ready['split_group_ids'][split] and case in ready['split_case_ids'][split]
                     and sources.get(source) == (split, group, metadata.get('origin_sha256')), 'Record lineage/split mismatch')
            prompt_sha = _digest(messages[:-1])
            _require(prompt_sha == metadata.get('prompt_sha256') and prompt_sha in ready['split_prompt_hashes'][split], 'Prompt fingerprint mismatch')
            evidence = row.get('evidence')
            _require(isinstance(evidence, dict) and evidence.get('source', {}).get('sha256') == source, 'Missing bound Revit evidence')
            try:
                _require(messages[:-1] == training_messages(evidence), 'Prompt does not match canonical Revit evidence')
                validator.validate_feedback(messages[-1]['content'], evidence)
            except ValueError:
                raise
            except Exception as error:
                raise ValueError('Invalid grounded Revit target') from error
            values.append(row)
        cases = [row['metadata']['case_id'] for row in values]
        _require(values and len(cases) == len(set(cases)) and set(cases) == set(ready['split_case_ids'][split]), 'Split case inventory mismatch')
        _require({row['metadata']['group_id'] for row in values} == set(ready['split_group_ids'][split])
                 and {row['metadata']['prompt_sha256'] for row in values} == set(ready['split_prompt_hashes'][split]), 'Split group/prompt inventory mismatch')
        for source in ready['sources']:
            if source['split'] == split and 'prepared_case_count' in source:
                _require(sum(row['metadata']['source_sha256'] == source['source_sha256'] for row in values) == source['prepared_case_count'], 'Prepared source count does not match the opened split')
        rows[split] = values
    return {'rows': rows, 'readiness': ready, 'readiness_sha256': hashlib.sha256(raw_ready).hexdigest()}


def select_examples(tokenizer, rows, *, limit, context_length,require_complete=False):
    measured, encoded, buckets, over = [], {}, {}, []
    for row in rows:
        case = row['metadata']['case_id']
        tokens = encode_completion(tokenizer, row['messages'], 2**31 - 1)
        length = len(tokens['input_ids'])
        measured.append({'case_id': case, 'total_tokens': length, 'completion_tokens': sum(t != -100 for t in tokens['labels'])})
        if length > context_length:
            over.append(case)
            continue
        encoded[case] = tokens
        buckets.setdefault(row['metadata']['group_id'], []).append(row)
    for bucket in buckets.values():
        bucket.sort(key=lambda r: (len(encoded[r['metadata']['case_id']]['input_ids']), r['metadata']['case_id']))
    selected = []
    while buckets and len(selected) < limit:
        for group in sorted(list(buckets), key=lambda g: (len(encoded[buckets[g][0]['metadata']['case_id']]['input_ids']), g)):
            selected.append(buckets[group].pop(0))
            if not buckets[group]:
                del buckets[group]
            if len(selected) == limit:
                break
    _require(bool(selected), 'No complete examples fit the context cap; do not truncate JSON')
    if require_complete:
        _require(not over and len(selected)==len(rows),'Every corpus example must fit without truncation or sampling')
    selected_ids = {row['metadata']['case_id'] for row in selected}
    capped = [row['metadata']['case_id'] for values in buckets.values() for row in values]
    return selected, {case: value for case, value in encoded.items() if case in selected_ids}, {
        'available_examples': len(rows), 'selected_examples': len(selected), 'selected_case_ids': [r['metadata']['case_id'] for r in selected],
        'selected_group_ids': sorted({r['metadata']['group_id'] for r in selected}),
        'sampling': 'shortest_complete_examples_round_robin_by_building', 'context_length': context_length,
        'token_lengths': measured, 'excluded_case_ids': {'over_context': over, 'bounded_sample': capped}, 'truncated_examples': 0}


def quality_metrics(text, row):
    validator = _feedback()
    result = {'format_pass': False, 'citations_pass': False, 'grounding_pass': False,
              'validator_pass': False, 'weak_label_exact_agreement': False, 'reason': None}
    try:
        proposal = validator.FeedbackProposal.model_validate_json(text).model_dump()
        result['format_pass'] = True
        criteria = {c['id']: c for c in row['evidence']['criteria']}
        findings = proposal['findings']
        coverage = len(findings) == len(criteria) and {f['criterion_id'] for f in findings} == set(criteria)
        result['citations_pass'] = coverage and all(len(f['evidence_ids']) == len(set(f['evidence_ids']))
            and set(f['evidence_ids']) == set(criteria[f['criterion_id']]['evidence_ids']) for f in findings)
        result['grounding_pass'] = coverage and all(f['observation'] == criteria[f['criterion_id']]['observation']
            and f['suggestion'] in criteria[f['criterion_id']]['suggestion_options'] for f in findings)
        result['grounding_pass'] = result['grounding_pass'] and proposal['summary'] in row['evidence']['summary_options']
        result['grounding_pass'] = result['grounding_pass'] and len(proposal['limitations']) == len(set(proposal['limitations'])) and set(proposal['limitations']) == set(row['evidence']['limitations'])
    except Exception:
        pass
    try:
        proposal = validator.validate_feedback(text, row['evidence'])
        result['validator_pass'] = True
        result['weak_label_exact_agreement'] = proposal == json.loads(row['messages'][-1]['content'])
    except Exception as error:
        result['reason'] = getattr(error, 'headers', {}).get('X-BIM-AI-Reason', 'schema')
        if result['reason'] in ('json', 'schema'):
            result['format_pass'] = False
    return result


def tensor_fingerprint(model, *, adapter):
    """Hash actual tensor bytes in small CPU chunks, never a second full base copy."""
    import torch
    digest = hashlib.sha256()
    for name, value in model.named_parameters():
        if ('.lora_' in name) != adapter:
            continue
        digest.update(name.encode())
        digest.update(str(value.dtype).encode())
        digest.update(str(tuple(value.shape)).encode())
        raw = value.detach().reshape(-1).view(torch.uint8)
        for start in range(0, raw.numel(), 16 * 1024**2):
            digest.update(raw[start:start + 16 * 1024**2].cpu().numpy().tobytes())
    return digest.hexdigest()


def completion_loss(model, encoded):
    """Exact supervised suffix CE, projecting only 16 positions at once to bound VRAM."""
    import torch
    from torch.utils.checkpoint import checkpoint
    base = model.get_base_model() if hasattr(model, 'peft_config') else model
    device = next(base.parameters()).device
    ids = torch.tensor([encoded['input_ids']], dtype=torch.long, device=device)
    mask = torch.tensor([encoded['attention_mask']], dtype=torch.long, device=device)
    count = sum(token != -100 for token in encoded['labels'])
    _require(0 < count < ids.shape[1] and encoded['labels'][-count:] == encoded['input_ids'][-count:]
             and all(token == -100 for token in encoded['labels'][:-count]), 'Completion labels must be one complete contiguous suffix')
    hidden = base.model(input_ids=ids, attention_mask=mask, use_cache=False).last_hidden_state[:, -(count + 1):-1, :]
    targets = ids[:, -count:]
    loss = None
    for start in range(0, count, 16):
        chunk = hidden[:, start:start + 16]
        wanted = targets[:, start:start + 16]
        def project(values, labels=wanted):
            logits = base.lm_head(values).float()
            return torch.nn.functional.cross_entropy(logits.reshape(-1, logits.shape[-1]), labels.reshape(-1), reduction='sum')
        value = checkpoint(project, chunk, use_reentrant=False) if torch.is_grad_enabled() and chunk.requires_grad else project(chunk)
        loss = value if loss is None else loss + value
    return loss / count


def _evaluate_loss(model, rows, encoded):
    import torch
    model.eval()
    observations, started = [], time.perf_counter()
    with torch.no_grad():
        for row in rows:
            case = row['metadata']['case_id']
            loss = float(completion_loss(model, encoded[case]))
            _require(math.isfinite(loss) and loss >= 0, 'Non-finite validation/test completion loss')
            observations.append({'case_id': case, 'tokens': sum(t != -100 for t in encoded[case]['labels']), 'loss': loss})
    count = sum(v['tokens'] for v in observations)
    return {'token_loss': sum(v['loss'] * v['tokens'] for v in observations) / count,
            'completion_tokens': count, 'examples': len(rows), 'observations': observations, 'seconds': time.perf_counter() - started}


def fit_steps(model, rows, encoded, config, evaluate, on_progress=None):
    import torch
    from peft import get_peft_model_state_dict, set_peft_model_state_dict
    before = {k: v.detach().cpu().clone() for k, v in get_peft_model_state_dict(model).items()}
    parameters = [p for p in model.parameters() if p.requires_grad]
    _require(bool(parameters), 'No trainable LoRA parameters')
    optimizer = torch.optim.AdamW(parameters, lr=config['learning_rate'])
    scaler = torch.amp.GradScaler('cuda', enabled=config['device'] == 'cuda', init_scale=128.)
    updates, losses, processed, history, skipped = [], [], [], [], 0
    hook = optimizer.register_step_post_hook(lambda *_: updates.append(1))
    order = list(rows)
    random.Random(config['seed']).shuffle(order)
    best_score, best_state, best_step = math.inf, None, None
    started = time.perf_counter()
    try:
        for index in range(config['max_optimizer_updates']):
            window = [order[(index * config['gradient_accumulation_steps'] + j) % len(order)] for j in range(config['gradient_accumulation_steps'])]
            for attempt in range(3):
                model.train()
                previous, values = len(updates), []
                optimizer.zero_grad(set_to_none=True)
                for row in window:
                    loss = completion_loss(model, encoded[row['metadata']['case_id']])
                    _require(bool(torch.isfinite(loss)), 'Non-finite training loss')
                    values.append(float(loss.detach()))
                    scaler.scale(loss / len(window)).backward()
                scaler.unscale_(optimizer)
                norm = torch.nn.utils.clip_grad_norm_(parameters, 1.)
                if config['device'] == 'cpu':
                    _require(bool(torch.isfinite(norm)), 'Non-finite LoRA gradients')
                scaler.step(optimizer)
                scaler.update()
                if len(updates) == previous + 1:
                    losses.append(sum(values) / len(values))
                    processed.append([r['metadata']['case_id'] for r in window])
                    break
                skipped += 1
            else:
                raise RuntimeError('Optimizer skipped the same batch three times')
            print(json.dumps({'optimizer_steps': len(updates), 'target_steps': config['max_optimizer_updates'], 'loss': losses[-1]}), flush=True)
            if on_progress:
                on_progress({'optimizer_steps':len(updates),'target_steps':config['max_optimizer_updates'],'loss':losses[-1]})
            if (index + 1) % config['validation_interval'] == 0 or index + 1 == config['max_optimizer_updates']:
                measured = evaluate()
                score = measured['token_loss']
                _require(math.isfinite(score) and score >= 0, 'Non-finite checkpoint selection loss')
                selected = score < best_score
                if selected:
                    best_score, best_step = score, index + 1
                    best_state = {k: v.detach().cpu().clone() for k, v in get_peft_model_state_dict(model).items()}
                history.append({'optimizer_step': index + 1, 'validation': measured, 'selected': selected})
    finally:
        hook.remove()
    _require(len(updates) == config['max_optimizer_updates'] and best_state is not None, 'Real optimizer update evidence is incomplete')
    set_peft_model_state_dict(model, best_state)
    actual = get_peft_model_state_dict(model)
    _require(actual.keys() == best_state.keys() and all(torch.equal(v.detach().cpu(), best_state[k]) for k, v in actual.items()), 'Selected adapter restore mismatch')
    changed = any(not torch.equal(before[k], best_state[k]) for k in before)
    _require(changed and all(bool(torch.isfinite(v).all()) for v in best_state.values()), 'Adapter unchanged or non-finite')
    return {'optimizer_steps': len(updates), 'amp_skipped_attempts': skipped, 'losses': losses,
            'processed_case_ids_per_update': processed, 'validation_history': history, 'selected_optimizer_step': best_step,
            'adapter_changed': changed, 'train_seconds': time.perf_counter() - started}, best_state


def run_bounded_process(command, *, wall_seconds, max_rss_bytes, min_available_bytes, poll_seconds=.2):
    """Parent watchdog bounds model loading and individual native forward/backward calls."""
    import psutil
    started = time.perf_counter()
    child = subprocess.Popen(command, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    process = psutil.Process(child.pid)
    peak, system_peak, reason = 0, 0, None
    def members():
        try:
            return [process, *process.children(recursive=True)]
        except psutil.NoSuchProcess:
            return [process]
    def stop_tree():
        for member in reversed(members()):
            try:
                member.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        child.wait(timeout=10)
    try:
        while child.poll() is None:
            rss = 0
            for member in members():
                try:
                    rss += member.memory_info().rss
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            memory = psutil.virtual_memory()
            peak, system_peak = max(peak, rss), max(system_peak, memory.used)
            elapsed = time.perf_counter() - started
            reason = 'wall_time_limit' if elapsed > wall_seconds else 'process_rss_limit' if rss > max_rss_bytes else 'system_memory_reserve' if memory.available < min_available_bytes else None
            if reason:
                stop_tree()
                break
            time.sleep(poll_seconds)
    finally:
        if child.poll() is None:
            stop_tree()
    return {'returncode': child.returncode, 'limit_reason': reason, 'wall_seconds': time.perf_counter() - started,
            'process_tree_rss_peak_bytes': peak, 'system_used_peak_bytes': system_peak,
            'sampling_interval_seconds': poll_seconds, 'max_rss_bytes': max_rss_bytes,
            'minimum_system_available_bytes': min_available_bytes, 'wall_time_limit_seconds': wall_seconds}


def _prepare(config, directory):
    from backend.research.feedback_train import check_runtime
    from transformers import AutoTokenizer
    validate_config(config)
    check_runtime(config)
    _require(not any((Path(config['model_directory']) / name).exists() for name in ('adapter_config.json', 'adapter_model.safetensors')), 'Base directory must not contain any adapter')
    data = load_dataset(directory)
    tokenizer = AutoTokenizer.from_pretrained(config['model_directory'], local_files_only=True, trust_remote_code=False)
    data['selection'], data['encoded'], selected = {}, {}, {}
    for split in SPLITS[:2]:
        rows, tokens, report = select_examples(tokenizer, data['rows'][split], limit=config[split + '_examples'], context_length=config['context_length'],require_complete=config.get('mode')=='corpus')
        selected[split], data['encoded'][split], data['selection'][split] = rows, tokens, report
    data['selected'] = selected
    if config.get('mode')=='corpus':
        from backend.research.revit65_epochs import epoch_schedule
        _require(config['train_examples']==len(selected['train']) and config['validation_examples']==len(selected['validation']),'Corpus counts must match the complete sealed splits')
        epoch_schedule(selected['train'],config)
    return data, tokenizer


def _load_base(config):
    import psutil
    import torch
    from transformers import AutoModelForCausalLM, BitsAndBytesConfig
    from backend.app.qwen_attention import attention_backend
    torch.manual_seed(config['seed'])
    torch.set_num_threads(config['threads'])
    torch.use_deterministic_algorithms(True)
    preflight = {'available_ram_bytes': psutil.virtual_memory().available, 'requested_device': config['device'], 'offload': False}
    if config['device'] == 'cpu':
        needed = sum((Path(config['model_directory']) / name).stat().st_size for name in config['weight_files']) + GIB
        _require(psutil.virtual_memory().available >= needed + config['min_available_bytes'], 'Insufficient available RAM for explicit CPU fp16 loading')
        quantization = None
        device = 'cpu'
    else:
        _require(torch.cuda.is_available() and torch.cuda.mem_get_info()[0] >= 3 * GIB, 'At least 3 GiB free CUDA memory is required after context initialization; no CPU offload fallback')
        torch.cuda.set_per_process_memory_fraction(config.get('cuda_memory_fraction', .96), 0)
        torch.cuda.reset_peak_memory_stats()
        free, total = torch.cuda.mem_get_info()
        preflight.update(cuda_free_bytes=free, cuda_total_bytes=total, cuda_allocator_fraction=config.get('cuda_memory_fraction', .96), cuda_minimum_free_bytes=3*GIB)
        quantization = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16)
        device = 0
    started = time.perf_counter()
    model = AutoModelForCausalLM.from_pretrained(config['model_directory'], local_files_only=True, trust_remote_code=False,
        use_safetensors=True, quantization_config=quantization, device_map={'': device}, torch_dtype=torch.float16,
        low_cpu_mem_usage=True, attn_implementation=attention_backend())
    _require(not getattr(model, 'peft_config', None) and not any('lora_' in name for name, _ in model.named_parameters()), 'Existing adapter was unexpectedly loaded')
    _require(all(p.device.type == config['device'] for p in model.parameters()), 'Device placement changed; CPU/disk offload is forbidden')
    model.config.use_cache = False
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    return model, time.perf_counter() - started, preflight


def _compare(model, tokenizer, rows, encoded, config):
    import torch
    reports = {}
    for name in ('base', 'adapter'):
        results = []
        with model.disable_adapter() if name == 'base' else nullcontext():
            measured = _evaluate_loss(model, rows, encoded)
            for row in rows:
                prefix = tokenizer.apply_chat_template(row['messages'][:-1], tokenize=True, add_generation_prompt=True, enable_thinking=False)
                device = next(model.parameters()).device
                ids = torch.tensor([prefix], dtype=torch.long, device=device)
                if device.type == 'cuda':
                    torch.cuda.synchronize()
                started = time.perf_counter()
                with torch.no_grad():
                    output = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids), max_new_tokens=config['max_new_tokens'],
                        do_sample=False, use_cache=True, pad_token_id=tokenizer.eos_token_id, temperature=None, top_p=None, top_k=None,logits_to_keep=1)
                if device.type == 'cuda':
                    torch.cuda.synchronize()
                elapsed = time.perf_counter() - started
                generated = output[0, len(prefix):]
                text = tokenizer.decode(generated, skip_special_tokens=True)
                results.append({'case_id': row['metadata']['case_id'], 'seconds': elapsed, 'generated_tokens': len(generated),
                    'tokens_per_second': len(generated) / elapsed, 'hit_output_cap': len(generated) == config['max_new_tokens'],
                    'text': text, **quality_metrics(text, row)})
        reports[name] = {'completion_loss': measured, 'generation': results,
            'pass_counts': {key: sum(bool(r[key]) for r in results) for key in ('format_pass', 'citations_pass', 'grounding_pass', 'validator_pass', 'weak_label_exact_agreement')},
            'mean_generation_seconds': sum(r['seconds'] for r in results) / len(results)}
    return reports


def experiment(config, directory, adapter_directory, manifest_path, *, validate_only=False,resume_from=None):
    progress_path=Path(manifest_path).with_suffix('.progress.json')
    def phase(stage,values=None):
        import psutil
        record={'stage':stage,'timestamp':time.time(),'process_rss_bytes':psutil.Process().memory_info().rss,
                'available_ram_bytes':psutil.virtual_memory().available,**(values or {})}
        progress_path.parent.mkdir(parents=True,exist_ok=True)
        temporary=progress_path.with_suffix('.tmp')
        temporary.write_text(json.dumps(record,allow_nan=False),encoding='utf-8')
        temporary.replace(progress_path)
    phase('validating_dataset')
    data, tokenizer = _prepare(config, directory)
    # The selected examples and sealed inventory suffice; do not retain every parsed input during model loading.
    del data['rows']
    import gc
    gc.collect()
    phase('dataset_ready')
    common = {'purpose': 'experimental_revit65_feedback_lora', 'evaluation_scope': EVALUATION_SCOPE, 'domain_accuracy': None,
              'training_mode':config.get('mode','pilot'),'prompt_contract':'revit65_compact_v1',
              'heldout_evaluation_role':'fixed_regression_after_pilot' if config.get('mode')=='corpus' else 'pilot_heldout_weak_labels',
              'expert_accuracy': None, 'activated': False, 'rubric_sha256': RUBRIC_SHA256,
              'readiness_sha256': data['readiness_sha256'], 'selection': data['selection'],
              'completion_only_loss': True, 'truncated_examples': 0, 'weights_verified': True,
              'test_opened_for_selection': False}
    if validate_only:
        return {**common, 'model_loaded': False, 'optimizer_steps': 0, 'adapter_saved': False, 'test_opened': False}
    import torch
    from peft import LoraConfig, get_peft_model
    from backend.research.pilot import adapter_round_trip
    from backend.app.qwen_worker import verify_files
    _require(not Path(adapter_directory).exists() and not Path(manifest_path).exists(), 'Use fresh adapter and manifest paths')
    phase('loading_base')
    model, load_seconds, preflight = _load_base(config)
    phase('baseline_validation')
    baseline = _evaluate_loss(model, data['selected']['validation'], data['encoded']['validation'])
    layers = list(range(model.config.num_hidden_layers - config['lora_last_layers'], model.config.num_hidden_layers))
    model = get_peft_model(model, LoraConfig(r=config['lora_rank'], lora_alpha=2 * config['lora_rank'],
        target_modules=['q_proj', 'v_proj'], layers_to_transform=layers, layers_pattern='layers',
        lora_dropout=0., bias='none', task_type='CAUSAL_LM'))
    if config.get('mode')=='corpus':
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
    trainable = [(name, p) for name, p in model.named_parameters() if p.requires_grad]
    for name, parameter in trainable:
        match = re.search(r'\.layers\.(\d+)\.self_attn\.(q_proj|v_proj)\.lora_[AB]\.default\.weight$', name)
        _require(bool(match) and int(match[1]) in layers and parameter.dtype == torch.float32, 'Unexpected trainable base parameter or adapter dtype')
    _require(len(trainable) == len(layers) * 4, 'LoRA target count mismatch')
    # Frozen early layers have no input gradients; backpropagation starts at the selected LoRA layers.
    _require(not model.get_input_embeddings().weight.requires_grad, 'Frozen embedding unexpectedly requires gradients')
    before_base = tensor_fingerprint(model, adapter=False)
    before_adapter = tensor_fingerprint(model, adapter=True)
    phase('training',{'optimizer_steps':0})
    if config.get('mode')=='corpus':
        from backend.research.revit65_epochs import fit_epochs
        binding={'config_sha256':_digest(config),'readiness_sha256':data['readiness_sha256'],'rubric_sha256':RUBRIC_SHA256,
                 'case_ids':[r['metadata']['case_id'] for r in data['selected']['train']],
                 'validation_case_ids':[r['metadata']['case_id'] for r in data['selected']['validation']]}
        progress,_state=fit_epochs(model,data['selected']['train'],data['encoded']['train'],config,
            lambda:_evaluate_loss(model,data['selected']['validation'],data['encoded']['validation']),
            Path(adapter_directory).with_name(Path(adapter_directory).name+'-checkpoints'),binding,
            resume_from=resume_from,on_progress=lambda values:phase('training',values))
    else:
        _require(resume_from is None,'Pilot mode does not accept corpus checkpoints')
        progress, _state = fit_steps(model, data['selected']['train'], data['encoded']['train'], config,
            lambda: _evaluate_loss(model, data['selected']['validation'], data['encoded']['validation']),
            lambda values:phase('training',values))
    after_base = tensor_fingerprint(model, adapter=False)
    _require(before_base == after_base, 'Frozen base tensors changed')
    after_validation = _evaluate_loss(model, data['selected']['validation'], data['encoded']['validation'])
    after_adapter = tensor_fingerprint(model, adapter=True)
    phase('saving_selected_adapter',{'optimizer_steps':progress['optimizer_steps']})
    model, reloaded = adapter_round_trip(model, adapter_directory)
    verify_files(Path(config['model_directory']), _locked())
    manifest = {**common, 'fine_tuned': True, 'fine_tuned_scope': 'revit65_source_grounded_feedback_only',
        'run_full_corpus_trained':bool(progress.get('full_corpus_trained')),
        'full_corpus_trained':bool(progress.get('selected_training_exposure',{}).get('all_training_cases_seen')),
        'selected_training_exposure':progress.get('selected_training_exposure'),
        'model_id': config['model_id'], 'base_revision': config['revision'], 'device': config['device'], 'base_dtype': config['dtype'],
        'trainable_layers': layers, 'trainable_parameters': sum(p.numel() for _, p in trainable),
        'optimizer_steps': progress['optimizer_steps'], 'selected_optimizer_step': progress['selected_optimizer_step'],
        'adapter_tensor_sha256_before': before_adapter, 'adapter_tensor_sha256_after': after_adapter,
        'frozen_base_tensor_sha256_before': before_base, 'frozen_base_tensor_sha256_after': after_base,
        'base_files_unchanged': True, 'activated': False, 'test_used_for_checkpoint_selection': False,
        'files': {name: _file_hash(Path(adapter_directory) / name) for name in ('adapter_config.json', 'adapter_model.safetensors')}}
    with Path(manifest_path).open('x', encoding='utf-8') as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2, allow_nan=False)
    manifest_sha256=_file_hash(Path(manifest_path))
    # The selected adapter is immutable before any held-out prompt/answer is opened.
    _require(_file_hash(Path(directory) / 'readiness.json') == data['readiness_sha256'], 'Dataset readiness changed during training')
    phase('final_heldout_comparison',{'optimizer_steps':progress['optimizer_steps']})
    final_data = load_dataset(directory, include_test=True)
    if config.get('mode')=='corpus':
        from backend.research.revit65_epochs import select_regression
        test_rows,test_encoded,selection=select_regression(tokenizer,final_data['rows']['test'],config)
    else:
        test_rows, test_encoded, selection = select_examples(tokenizer, final_data['rows']['test'], limit=config['test_examples'], context_length=config['context_length'])
    comparison = _compare(model, tokenizer, test_rows, test_encoded, config)
    _require(all(_file_hash(Path(adapter_directory) / name) == sha for name, sha in manifest['files'].items()), 'Saved adapter changed during comparison')
    verify_files(Path(config['model_directory']), _locked())
    phase('completed',{'optimizer_steps':progress['optimizer_steps']})
    return {**common, **progress, **reloaded, 'model_loaded': True, 'load_seconds': load_seconds, 'hardware_preflight': preflight,
        'baseline_validation': baseline, 'selected_adapter_validation': after_validation, 'heldout_comparison': comparison,
        'test_selection': selection, 'test_opened': True, 'fine_tuned': True, 'activated': False, 'adapter_saved': True,
        'manifest': str(manifest_path),'manifest_sha256':manifest_sha256, 'base_files_unchanged': True, 'base_tensors_unchanged': True,
        'trainable_parameters': manifest['trainable_parameters'], 'trainable_layers': layers,
        'cuda_allocated_peak_bytes': torch.cuda.max_memory_allocated() if config['device'] == 'cuda' else 0,
        'cuda_reserved_peak_bytes': torch.cuda.max_memory_reserved() if config['device'] == 'cuda' else 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--dataset', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--adapter-dir', type=Path, required=True)
    parser.add_argument('--validate-only', action='store_true')
    parser.add_argument('--resume-from',type=Path)
    parser.add_argument('--_worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    config_path, directory, output, adapter = (p.resolve() for p in (args.config, args.dataset, args.output, args.adapter_dir))
    manifest_path = adapter.with_name(adapter.name + '-manifest.json')
    if output == config_path or output.is_relative_to(directory) or adapter.is_relative_to(directory) or output.is_relative_to(adapter) or output.suffix != '.json' or adapter == config_path or manifest_path == config_path or manifest_path == output:
        parser.error('Outputs must not overwrite configuration, dataset or adapter files')
    config = json.loads(config_path.read_text(encoding='utf-8'))
    validate_config(config)
    if args.resume_from and config.get('mode')!='corpus':parser.error('Only corpus mode supports resuming')
    base = Path(config['model_directory']).resolve()
    if any(p.is_relative_to(base) or base.is_relative_to(p) for p in (output, adapter, manifest_path)) or output.exists() or adapter.exists() or manifest_path.exists():
        parser.error('Use fresh output paths outside the base model; do not overwrite existing artifacts')
    for key in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'HF_HUB_DISABLE_TELEMETRY'):
        os.environ[key] = '1'
    os.environ['TOKENIZERS_PARALLELISM'] = 'false'
    os.environ['CUBLAS_WORKSPACE_CONFIG'] = ':4096:8'
    output.parent.mkdir(parents=True, exist_ok=True)
    if args._worker:
        report = run_logged(lambda: experiment(config, directory, adapter, manifest_path, validate_only=args.validate_only,resume_from=args.resume_from), output,
            {'mode': 'revit65_validate_only' if args.validate_only else 'revit65_training_and_final_comparison', 'config': config})
    else:
        worker_report = output.with_name(output.stem + '-worker-' + uuid4().hex + '.json')
        command = [sys.executable, '-m', 'backend.research.revit65_train', '--config', str(config_path), '--dataset', str(directory),
                   '--output', str(worker_report), '--adapter-dir', str(adapter), '--_worker']
        if args.validate_only:
            command.append('--validate-only')
        if args.resume_from:
            command.extend(['--resume-from',str(args.resume_from.resolve())])
        bounded = run_bounded_process(command, wall_seconds=config['wall_time_seconds'], max_rss_bytes=config['max_rss_bytes'], min_available_bytes=config['min_available_bytes'])
        try:
            report = json.loads(worker_report.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            report = {'status': 'failed', 'activated': False, 'domain_accuracy': None}
        report['hard_limits'] = bounded
        progress_path=manifest_path.with_suffix('.progress.json')
        if progress_path.exists():
            report['last_progress']=json.loads(progress_path.read_text('utf-8'))
        if bounded['limit_reason'] or bounded['returncode'] != 0:
            report['status'] = 'failed'
            report.setdefault('error_code', bounded['limit_reason'] or 'worker_failed')
        with output.open('x', encoding='utf-8') as handle:
            json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
    print(json.dumps({key: report[key] for key in ('status', 'optimizer_steps', 'activated', 'domain_accuracy', 'error_code') if key in report}), flush=True)
    raise SystemExit(0 if report['status'] == 'completed' else 1)


if __name__ == '__main__':
    main()
