"""Hash-pinned LoRA adapter configuration shared with the isolated AI worker."""
import hashlib
import json
import math
import os
from pathlib import Path
import re


PEFT_VERSION = "0.21.2"
FILES = {"adapter_config.json", "adapter_model.safetensors"}
REVIT_SCOPE = 'revit65_feedback_v1'
REVIT_RUBRIC = '81e23e778541b2f0023c1303e99e2b4cc3823c11ff2921b49d3b23fca6c8727c'
RELEASE_POLICY = json.loads(Path(__file__).with_name('revit65-release.json').read_text(encoding='utf-8'))


def _pinned_json(path, expected):
    path = Path(path)
    if not isinstance(expected, str) or not re.fullmatch(r'[a-f0-9]{64}', expected) or not 0 < path.stat().st_size <= 16 * 1024**2:
        raise ValueError('ai_adapter_hash_mismatch')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('ai_adapter_hash_mismatch')
    return json.loads(raw)


def verify_revit_training(settings, manifest):
    """Deployment gate for this local weak-label experiment, not grading accuracy."""
    try:
        report = _pinned_json(settings['training_report'], settings['training_report_sha256'])
        config_hash=hashlib.sha256(json.dumps(report['config'],sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        if (report['status'] != 'completed' or report['training_mode'] != 'corpus'
                or report['purpose'] != 'experimental_revit65_feedback_lora'
                or report['prompt_contract'] != 'revit65_compact_v1' or report['rubric_sha256'] != REVIT_RUBRIC
                or report['heldout_evaluation_role'] != 'fixed_regression_after_pilot'
                or report['domain_accuracy'] is not None or report['expert_accuracy'] is not None
                or report['test_opened_for_selection'] is not False or report['reload_status'] != 'passed'
                or report['readiness_sha256'] != RELEASE_POLICY['readiness_sha256']
                or config_hash != RELEASE_POLICY['training_config_sha256']
                or any(report[key] is not True for key in ('full_corpus_trained', 'base_files_unchanged', 'base_tensors_unchanged'))):
            raise ValueError
        training = report['selection']['train']
        for split in ('train', 'validation'):
            selection = report['selection'][split]
            canonical=RELEASE_POLICY[split+'_case_ids']
            count = selection['selected_examples']
            if (type(count) is not int or count != len(canonical) or count != selection['available_examples']
                    or set(selection['selected_case_ids']) != set(canonical)
                    or len(selection['selected_case_ids']) != count or len(set(selection['selected_case_ids'])) != count
                    or selection['truncated_examples'] != 0 or any(selection['excluded_case_ids'].values())):
                raise ValueError
        coverage = report['epoch_coverage']
        if len(coverage) != report['config']['epochs']:
            raise ValueError
        for index, epoch in enumerate(coverage, 1):
            if (epoch['epoch'] != index or epoch['complete'] is not True
                    or epoch['examples'] != training['selected_examples'] or epoch['unique_examples'] != epoch['examples']
                    or len(epoch['case_ids']) != epoch['examples']
                    or set(epoch['case_ids']) != set(training['selected_case_ids'])):
                raise ValueError
        saved = _pinned_json(report['manifest'], report['manifest_sha256'])
        if (saved['files'] != settings['files'] or report['adapter_hash'] != settings['files']['adapter_model.safetensors']
                or saved['fine_tuned_scope'] != 'revit65_source_grounded_feedback_only'
                or saved['model_id'] != manifest['model_id'] or saved['base_revision'] != manifest['revision']
                or saved['optimizer_steps'] != report['optimizer_steps']
                or saved['selected_optimizer_step'] != report['selected_optimizer_step']):
            raise ValueError
        processed=report['processed_case_ids_per_update'];step=report['selected_optimizer_step']
        if (report['optimizer_steps'] != report['config']['max_optimizer_updates']
                or len(processed) != report['optimizer_steps'] or type(step) is not int or not 0<step<=len(processed)
                or any(not isinstance(window,list) or len(window)!=1 for window in processed)
                or [case for window in processed for case in window] != coverage[0]['case_ids']):
            raise ValueError
        prefix=[case for window in processed[:step] for case in window]
        exposure={'optimizer_steps':step,'examples':len(prefix),'unique_examples':len(set(prefix)),
                  'all_training_cases_seen':set(prefix)==set(training['selected_case_ids'])}
        if (saved['full_corpus_trained'] is not exposure['all_training_cases_seen']
                or saved.get('run_full_corpus_trained',report['full_corpus_trained']) is not True
                or any(record.get('selected_training_exposure',exposure)!=exposure for record in (report,saved))):
            raise ValueError
        selection = report['test_selection']
        cases = selection['selected_case_ids']
        if (cases != RELEASE_POLICY['regression_case_ids'] or len(cases) != selection['selected_examples']
                or selection['selected_group_ids'] != RELEASE_POLICY['regression_group_ids']
                or selection['sampling'] != RELEASE_POLICY['regression_sampling']
                or any(selection['category_counts'].get(key, 0) < 1 for key in ('passed', 'failed', 'manual_pending'))
                or sum(selection['category_counts'].values()) != len(cases)):
            raise ValueError
        comparison = report['heldout_comparison']
        times = {}
        for name in ('base', 'adapter'):
            rows = comparison[name]['generation']
            if ([row['case_id'] for row in rows] != cases
                    or any(type(row['seconds']) not in (float, int) or not math.isfinite(row['seconds']) or row['seconds'] <= 0 for row in rows)):
                raise ValueError
            times[name] = sum(row['seconds'] for row in rows) / len(rows)
        if any(row['validator_pass'] is not True for row in comparison['adapter']['generation']) or times['adapter'] > times['base'] * 1.5:
            raise ValueError
        before, after = report['baseline_validation']['token_loss'], report['selected_adapter_validation']['token_loss']
        if any(type(value) not in (float, int) or not math.isfinite(value) or value < 0 for value in (before, after)) or after > before * 1.05:
            raise ValueError
        return {'scope': REVIT_SCOPE, 'regression_cases': len(cases), 'validation_loss': after,
                'run_full_corpus_trained':True,'selected_training_exposure':exposure,
                'domain_accuracy': None, 'expert_accuracy': None}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise ValueError('ai_adapter_revit_not_accepted') from None


def verify_adapter(settings, manifest, base_directory):
    try:
        if settings.get('scope', 'pair_feedback_pilot') not in ('pair_feedback_pilot', REVIT_SCOPE):
            raise ValueError
        if settings.get('scope') == 'pair_feedback_pilot' and settings.get('files') not in RELEASE_POLICY['pair_adapter_files']:
            raise ValueError
        if settings["base_model_id"] != manifest["model_id"] or settings["base_revision"] != manifest["revision"] or settings["peft_version"] != PEFT_VERSION:
            raise ValueError
        if set(settings["files"]) != FILES:
            raise ValueError
        directory = Path(settings["directory"]).resolve(strict=True)
        base = Path(base_directory).resolve()
        if directory == base or directory.is_relative_to(base):
            raise ValueError
        if any(not p.is_file() or p.resolve().parent != directory or p.name not in FILES | {"README.md"} for p in directory.iterdir()):
            raise ValueError
        for name, expected in settings["files"].items():
            path = directory / name
            if not isinstance(expected, str) or not re.fullmatch(r"[a-f0-9]{64}", expected) or not 0 < path.stat().st_size <= 200 * 1024 ** 2:
                raise ValueError
            with path.open("rb") as handle:
                if hashlib.file_digest(handle, "sha256").hexdigest() != expected:
                    raise ValueError
        if (directory / "adapter_config.json").stat().st_size > 32768:
            raise ValueError
        data = json.loads((directory / "adapter_config.json").read_text(encoding="utf-8"))
        model_name = data.get("base_model_name_or_path")
        base_matches = False
        if isinstance(model_name, str):
            hint = Path(model_name)
            # The loader uses the explicit hash-pinned base; this is only a path hint.
            if model_name == manifest["model_id"]:
                base_matches = True
            elif hint.is_absolute():
                base_matches = hint.resolve() == base
            elif hint.parts and ".." not in hint.parts and len(hint.parts) <= len(base.parts):
                base_matches = tuple(map(os.path.normcase, base.parts[-len(hint.parts):])) == tuple(map(os.path.normcase, hint.parts))
        if (data.get("peft_type") != "LORA" or data.get("task_type") != "CAUSAL_LM"
                or type(data.get("r")) is not int or not 1 <= data["r"] <= 8
                or not isinstance(data.get("target_modules"), list) or not data["target_modules"]
                or not set(data["target_modules"]) <= {"q_proj", "v_proj"}
                or data.get("bias") != "none" or data.get("modules_to_save") is not None
                or data.get("auto_mapping") is not None
                or data.get("revision") not in {None, manifest["revision"]}
                or not base_matches):
            raise ValueError
        if settings.get('scope') == REVIT_SCOPE:
            verify_revit_training(settings, manifest)
        return data
    except (OSError, ValueError, KeyError, TypeError):
        raise ValueError("ai_adapter_hash_mismatch") from None


def adapter_settings(directory, manifest, base_directory):
    directory = Path(directory).resolve()
    settings = {"directory": str(directory), "base_model_id": manifest["model_id"], "base_revision": manifest["revision"], "peft_version": PEFT_VERSION, "files": {}}
    for name in sorted(FILES):
        with (directory / name).open("rb") as handle:
            settings["files"][name] = hashlib.file_digest(handle, "sha256").hexdigest()
    verify_adapter(settings, manifest, base_directory)
    return settings


def pair_adapter_settings(directory, manifest, base_directory):
    settings=adapter_settings(directory,manifest,base_directory)
    settings['scope']='pair_feedback_pilot'
    verify_adapter(settings,manifest,base_directory)
    return settings


def model_provenance(manifest, adapter=None):
    details = {"name": Path(adapter["directory"]).name, "files": dict(adapter["files"]),
               "scope": adapter.get('scope', 'pair_feedback_pilot')} if adapter else None
    if adapter and adapter.get('scope') == REVIT_SCOPE:
        report = _pinned_json(adapter['training_report'], adapter['training_report_sha256'])
        try:
            count = report['selection']['train']['selected_examples']
            step = report['selected_optimizer_step']
            windows = report['processed_case_ids_per_update']
            if type(count) is not int or count < 1 or type(step) is not int or not 0 < step <= len(windows):
                raise ValueError
            selected = {case for window in windows[:step] for case in window}
            details.update(training_examples=count, selected_training_examples=len(selected),
                           training_report_sha256=adapter['training_report_sha256'])
        except (KeyError, TypeError, ValueError):
            raise ValueError('ai_adapter_revit_not_accepted') from None
    return {"id": manifest["model_id"], "revision": manifest["revision"], "quantization": "NF4", "fine_tuned": adapter is not None,
            "adapter": details,
            "file_hashes": manifest["files"]}


def revit_adapter_settings(directory, training_report, manifest, base_directory):
    settings = adapter_settings(directory, manifest, base_directory)
    path = Path(training_report).resolve()
    with path.open('rb') as handle:
        digest = hashlib.file_digest(handle, 'sha256').hexdigest()
    settings.update(scope=REVIT_SCOPE, training_report=str(path), training_report_sha256=digest)
    verify_adapter(settings, manifest, base_directory)
    return settings


def load_verified_adapter(model, settings):
    import torch
    from peft import PeftModel, get_peft_model_state_dict
    from safetensors.torch import load_file
    try:
        checkpoint = load_file(str(Path(settings["directory"]) / "adapter_model.safetensors"), device="cpu")
        if not checkpoint or any(not re.fullmatch(r"base_model\.model\..+\.(q_proj|v_proj)\.lora_[AB]\.weight", key) or not value.is_floating_point() or not torch.isfinite(value).all() for key, value in checkpoint.items()):
            raise ValueError
        loaded = PeftModel.from_pretrained(model, settings["directory"], is_trainable=False, local_files_only=True)
        actual = get_peft_model_state_dict(loaded)
        if actual.keys() != checkpoint.keys() or any(not torch.equal(actual[key].detach().cpu(), value) for key, value in checkpoint.items()):
            raise ValueError
        return loaded
    except (OSError, ValueError, RuntimeError, KeyError, TypeError):
        raise ValueError("ai_adapter_hash_mismatch") from None
