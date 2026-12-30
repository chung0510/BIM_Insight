"""Bounded epoch-based QLoRA for source-grounded assistant feedback, not expert grading."""
import argparse
from collections import Counter
import hashlib
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import time

from backend.app.ai_adapter import PEFT_VERSION
from backend.app.qwen_worker import verify_files
from backend.research.pilot import adapter_round_trip, encode_completion, load_model, load_sft_cases, prepare_for_lora, run_logged, stratified_training_order, validate_config, validate_sft_dataset


LABELS = {"intersection", "no_clash", "insufficient_data"}


def manifest():
    return json.loads((Path(__file__).parents[1] / "app/qwen-model.json").read_text(encoding="utf-8"))


def windows(rows, size):
    if type(size) is not int or size <= 0:
        raise ValueError("A positive accumulation size is required")
    for start in range(0, len(rows), size):
        yield rows[start:start + size]


def validation_summary(rows):
    totals = {}
    for row in rows:
        label, tokens, loss = row["label"], row["tokens"], row["loss"]
        if label not in LABELS or type(tokens) is not int or tokens <= 0 or not math.isfinite(loss) or loss < 0:
            raise ValueError("Invalid completion validation observation")
        value = totals.setdefault(label, {"tokens": 0, "nll": 0., "examples": 0})
        value["tokens"] += tokens
        value["nll"] += tokens * loss
        value["examples"] += 1
    if not totals:
        raise ValueError("Validation cannot be empty")
    for value in totals.values():
        value["loss"] = value["nll"] / value["tokens"]
    return {"token_loss": sum(v["nll"] for v in totals.values()) / sum(v["tokens"] for v in totals.values()),
            "macro_loss": sum(v["loss"] for v in totals.values()) / len(totals), "by_label": totals,
            "missing_labels": sorted(LABELS - totals.keys())}


def validate_training_plan(config, training_examples, validation_examples):
    locked = manifest()
    validate_config({**config, "max_steps": 20}, external_dataset=True)
    for key, low, high in [("epochs", 1, 5), ("gradient_accumulation_steps", 1, 4), ("patience", 1, 5), ("max_optimizer_updates", 1, 10000), ("wall_time_seconds", 30, 7200), ("seed", 0, 2**32 - 1)]:
        if type(config.get(key)) is not int or not low <= config[key] <= high:
            raise ValueError("Invalid bounded training configuration: " + key)
    if config["model_id"] != locked["model_id"] or config["revision"] != locked["revision"] or config.get("weight_files") != {k:v for k,v in locked["files"].items() if k.endswith(".safetensors")}:
        raise ValueError("Use the pinned base model and weight manifest")
    if config.get("keep_frozen_fp16") is not True or config["patience"] > config["epochs"]:
        raise ValueError("Keep the laptop-tested frozen fp16 base and valid patience")
    for key, low, high in [("learning_rate", 1e-6, 5e-4), ("min_delta", 0., .1)]:
        value = config.get(key)
        if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
            raise ValueError("Invalid training parameter: " + key)
    if min(training_examples, validation_examples) <= 0:
        raise ValueError("Train and development validation are both required")
    planned = math.ceil(training_examples / config["gradient_accumulation_steps"]) * config["epochs"]
    if planned > config["max_optimizer_updates"]:
        raise ValueError("Planned epochs exceed update cap; do not silently drop examples")
    return planned


def validate_splits(train, validation):
    if not train or not validation:
        raise ValueError("Both splits must be nonempty")
    sources = [{s for row in rows for s in row["metadata"]["source_sha256"]} for rows in (train, validation)]
    families = [{row["metadata"]["project_family"] for row in rows} for rows in (train, validation)]
    if sources[0] & sources[1] or families[0] & families[1]:
        raise ValueError("Training and validation source/project overlap")
    prompts = [{hashlib.sha256(json.dumps(row["messages"][:-1], ensure_ascii=False, sort_keys=True).encode()).hexdigest() for row in rows} for rows in (train, validation)]
    if prompts[0] & prompts[1]:
        raise ValueError("Training and validation prompt overlap")


def fit_epochs(config, train_epoch, evaluate, save):
    baseline = evaluate()
    best_score, best_epoch, best_checkpoint, best_validation = math.inf, None, None, None
    history, stale = [], 0
    for epoch in range(1, config["epochs"] + 1):
        training = train_epoch(epoch)
        measured = evaluate()
        score = measured["macro_loss"]
        if not math.isfinite(score) or score < 0:
            raise ValueError("Validation loss must be finite and nonnegative")
        checkpoint = str(save(epoch))
        improved = score < best_score - config["min_delta"]
        if improved:
            best_score, best_epoch, best_checkpoint, best_validation, stale = score, epoch, checkpoint, measured, 0
        else:
            stale += 1
        history.append({"epoch": epoch, "training": training, "validation": measured, "checkpoint": checkpoint, "selected": improved})
        print(json.dumps({"epoch": epoch, "validation_macro_loss": score, "best_epoch": best_epoch}), flush=True)
        if stale >= config["patience"]:
            break
    return {"baseline_validation": baseline, "best_validation": best_validation, "best_epoch": best_epoch, "best_checkpoint": best_checkpoint, "epochs": history, "stopped_early": len(history) < config["epochs"]}


def check_runtime(config):
    locked = manifest()
    for name, expected in {**locked["packages"], "peft": PEFT_VERSION}.items():
        if version(name) != expected:
            raise ValueError("Training runtime differs from lock: " + name)
    verify_files(Path(config["model_directory"]), locked)


def train(config, train_rows, val_rows, directory, checkpoints):
    import torch
    from peft import LoraConfig, get_peft_model, get_peft_model_state_dict, set_peft_model_state_dict
    from safetensors.torch import load_file

    if directory.exists() or checkpoints.exists():
        raise FileExistsError("Use new adapter/checkpoint directories")
    if not torch.cuda.is_available() or torch.cuda.mem_get_info()[0] < 3 * 1024 ** 3:
        raise MemoryError("At least 3 GiB free CUDA memory is required before loading the training model")
    started = time.perf_counter()
    def deadline():
        if time.perf_counter() - started > config["wall_time_seconds"]:
            raise TimeoutError("Bounded training wall time exceeded")
    check_runtime(config)
    model, tokenizer, load_seconds = load_model(config)
    model = prepare_for_lora(model, keep_frozen_fp16=True)
    model = get_peft_model(model, LoraConfig(r=config["lora_rank"], lora_alpha=config["lora_rank"] * 2, target_modules=["q_proj", "v_proj"], lora_dropout=0., task_type="CAUSAL_LM"))
    before = {k:v.detach().cpu().clone() for k,v in get_peft_model_state_dict(model).items()}
    encoded = {id(row): encode_completion(tokenizer, row["messages"], config["context_length"]) for row in train_rows + val_rows}
    parameters = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(parameters, lr=config["learning_rate"])
    scaler = torch.amp.GradScaler("cuda")
    updates, skipped = [], []
    hook = optimizer.register_step_post_hook(lambda *_args: updates.append(1))
    checkpoints.mkdir(parents=True, exist_ok=False)

    def tensors(row):
        return {k:torch.tensor([v], dtype=torch.long, device="cuda") for k,v in encoded[id(row)].items()}

    def evaluate():
        model.eval()
        observations = []
        for index, row in enumerate(val_rows):
            deadline()
            with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16):
                loss = float(model(**tensors(row)).loss)
            observations.append({"label":row["metadata"]["geometry_label"], "tokens":sum(x != -100 for x in encoded[id(row)]["labels"]), "loss":loss})
            if (index + 1) % 10 == 0:
                print(f"Validation {index + 1}/{len(val_rows)}", flush=True)
        return validation_summary(observations)

    def train_epoch(epoch):
        model.train()
        order = stratified_training_order(train_rows, config["seed"] + epoch)
        losses, processed, start_updates, start_skipped = [], [], len(updates), len(skipped)
        for window in windows(order, config["gradient_accumulation_steps"]):
            for retry in range(3):
                deadline()
                previous, window_losses = len(updates), []
                optimizer.zero_grad(set_to_none=True)
                for row in window:
                    with torch.autocast("cuda", dtype=torch.float16):
                        loss = model(**tensors(row)).loss
                    if not torch.isfinite(loss):
                        raise ValueError("Non-finite training loss")
                    window_losses.append(float(loss.detach()))
                    scaler.scale(loss / len(window)).backward()
                scaler.unscale_(optimizer)
                torch.nn.utils.clip_grad_norm_(parameters, 1.)
                scaler.step(optimizer)
                scaler.update()
                if len(updates) > previous:
                    losses.extend(window_losses)
                    processed.extend(window)
                    break
                skipped.append(1)
            else:
                raise RuntimeError("AMP skipped the same accumulation window three times")
            if len(updates) % 10 == 0:
                print(f"Epoch {epoch}: optimizer updates {len(updates)}, loss {sum(window_losses)/len(window_losses):.5f}", flush=True)
        if len(processed) != len(order) or len(updates) - start_updates != math.ceil(len(order) / config["gradient_accumulation_steps"]):
            raise RuntimeError("Epoch did not successfully process every example/window")
        return {"optimizer_updates":len(updates)-start_updates, "amp_skipped_attempts":len(skipped)-start_skipped, "examples":len(processed), "unique_cases":len({row['metadata']['case_id'] for row in processed}), "label_counts":dict(Counter(r['metadata']['geometry_label'] for r in processed)), "mean_example_loss":sum(losses)/len(losses)}

    def save(epoch):
        path = checkpoints / f"epoch-{epoch}"
        model.save_pretrained(path, safe_serialization=True)
        return path

    try:
        result = fit_epochs(config, train_epoch, evaluate, save)
    finally:
        hook.remove()
    selected = load_file(str(Path(result["best_checkpoint"]) / "adapter_model.safetensors"), device="cpu")
    set_peft_model_state_dict(model, selected)
    actual = get_peft_model_state_dict(model)
    if actual.keys() != selected.keys() or any(not torch.equal(actual[k].detach().cpu(), v) for k,v in selected.items()):
        raise ValueError("Best checkpoint restore did not match saved tensors")
    changed = any(not torch.equal(before[k], actual[k].detach().cpu()) for k in before)
    if not changed:
        raise ValueError("Training did not change the adapter")
    _, reloaded = adapter_round_trip(model, directory)
    verify_files(Path(config["model_directory"]), manifest())
    result.update(optimizer_steps=len(updates), amp_skipped_attempts=len(skipped), adapter_changed=changed, **reloaded, load_seconds=load_seconds, train_examples=len(train_rows), validation_examples=len(val_rows), completion_only_loss=True, truncated_examples=0, base_files_unchanged=True, sampling="shuffled_round_robin_without_replacement_per_epoch", purpose="assistant_feedback_sft_experiment", expert_accuracy="not_evaluated", independent_test=False)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--adapter-dir", type=Path, required=True)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    output, directory = args.output.resolve(), args.adapter_dir.resolve()
    checkpoints = output.parent / (output.stem + "-checkpoints")
    if output == args.config.resolve() or output.is_relative_to(args.dataset.resolve().parent) or output.is_relative_to(directory) or output.suffix != ".json":
        parser.error("Output must not overwrite configuration, dataset or adapter files")
    config = json.loads(args.config.read_text(encoding="utf-8"))
    base = Path(config["model_directory"]).resolve()
    if output.is_relative_to(base) or directory.is_relative_to(base) or base.is_relative_to(directory) or directory.is_relative_to(args.dataset.resolve().parent):
        parser.error("Outputs must not overwrite model or dataset directories")
    if output.exists() or directory.exists() or checkpoints.exists():
        parser.error("Use fresh report, adapter and checkpoint paths")
    train_rows = load_sft_cases(args.dataset)
    val_rows = load_sft_cases(args.dataset.with_name("development_validation.jsonl"), validation=True)
    validate_splits(train_rows, val_rows)
    planned = validate_training_plan(config, len(train_rows), len(val_rows))
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
        os.environ[key] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    def validate():
        check_runtime(config)
        return validate_sft_dataset(config, args.dataset)
    report = run_logged(validate if args.validate_only else lambda: train(config, train_rows, val_rows, directory, checkpoints), output,
                        {"mode":"epoch_dataset_validation" if args.validate_only else "epoch_feedback_train", "config":config, "planned_optimizer_updates":planned, "train_file_sha256":hashlib.sha256(args.dataset.read_bytes()).hexdigest(), "validation_file_sha256":hashlib.sha256(args.dataset.with_name("development_validation.jsonl").read_bytes()).hexdigest()})
    print(json.dumps({k:report[k] for k in ("status", "elapsed_seconds")}), flush=True)
    raise SystemExit(0 if report["status"] == "completed" else 1)


if __name__ == "__main__":
    main()
