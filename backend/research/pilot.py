"""Bounded Qwen3-4B checks and explicit assistant-labelled SFT pilots, not expert evaluation."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import random
import sys
import time

from backend.research.hardware_probe import ResourceMonitor


def validate_config(config, external_dataset=False):
    if config.get("model_id") != "Qwen/Qwen3-4B" or not re.fullmatch(r"[a-f0-9]{40}", config.get("revision", "")):
        raise ValueError("Use the approved Qwen3-4B with a pinned revision")
    maximum_context = 1024 if external_dataset else 512
    if not 20 <= config.get("max_steps", 0) <= 50 or not 256 <= config.get("context_length", 0) <= maximum_context:
        raise ValueError(f"The pilot requires 20-50 optimizer steps and context 256-{maximum_context}")
    if not 1 <= config.get("lora_rank", 0) <= 8:
        raise ValueError("Use a low LoRA rank for this feasibility pilot")


def validate_training_result(result, expected_steps):
    if (
        result.get("optimizer_steps") != expected_steps
        or not result.get("adapter_changed")
        or result.get("reload_status") != "passed"
        or not result.get("losses")
        or not all(math.isfinite(loss) for loss in result["losses"])
        or not re.fullmatch(r"[a-f0-9]{64}", result.get("adapter_hash", ""))
    ):
        raise ValueError("Training feasibility evidence is incomplete")


def run_logged(operation, output, metadata=None):
    started = time.perf_counter()
    report = {"status": "failed", "recorded_at": datetime.now(timezone.utc).isoformat()}
    report.update(metadata or {})
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as handle:
        with ResourceMonitor() as resources:
            try:
                report.update(operation())
                report["status"] = "completed"
            except Exception as error:
                report.update({
                    "status": "failed", "error_type": type(error).__name__,
                    "error_code": "out_of_memory" if isinstance(error, MemoryError) or "out of memory" in str(error).lower() else "experiment_failed",
                    "error_message": str(error)[:1500],
                })
        report["resources"] = resources.result()
        torch = sys.modules.get("torch")
        if torch is not None and torch.cuda.is_available():
            report["resources"].update({
                "cuda_allocated_peak_bytes": torch.cuda.max_memory_allocated(),
                "cuda_reserved_peak_bytes": torch.cuda.max_memory_reserved(),
            })
        report["elapsed_seconds"] = time.perf_counter() - started
        json.dump(report, handle, ensure_ascii=False, indent=2)
    return report


def verify_weights(config):
    directory = Path(config["model_directory"])
    for filename, expected in config["weight_files"].items():
        with (directory / filename).open("rb") as handle:
            actual = hashlib.file_digest(handle, "sha256").hexdigest()
        if actual != expected:
            raise ValueError(f"Weight hash mismatch: {filename}")


def download_model(config):
    from huggingface_hub import snapshot_download

    directory = Path(config["model_directory"])
    manifest = directory / "source-manifest.json"
    if manifest.exists():
        if json.loads(manifest.read_text(encoding="utf-8"))["revision"] != config["revision"]:
            raise ValueError("Use a separate directory for a different model revision")
    snapshot_download(
        repo_id=config["model_id"], revision=config["revision"], local_dir=directory,
        allow_patterns=["*.safetensors", "*.json", "*.txt", "*.jinja"], max_workers=2,
    )
    verify_weights(config)
    manifest.write_text(json.dumps({
        "model_id": config["model_id"], "revision": config["revision"], "weight_files": config["weight_files"],
    }, indent=2), encoding="utf-8")
    return {"model_id": config["model_id"], "revision": config["revision"], "weights_verified": True}


def load_model(config):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable; do not silently change the pilot to another device/model")
    verify_weights(config)
    torch.manual_seed(config["seed"])
    torch.set_num_threads(8)
    torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(config["model_directory"], local_files_only=True, trust_remote_code=False)
    model = AutoModelForCausalLM.from_pretrained(
        config["model_directory"], local_files_only=True, trust_remote_code=False,
        use_safetensors=True,
        quantization_config=BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16,
        ),
        device_map={"": 0}, torch_dtype=torch.float16, attn_implementation="sdpa",
    )
    model.config.use_cache = False
    return model, tokenizer, time.perf_counter() - started


def pilot_cases():
    # These are technical prompts without expert labels; never use them as research ground truth.
    pairs = ["ống nước–dầm", "ống gió–dầm", "máng cáp–ống gió", "ống–tường", "ống–sàn"]
    return [{
        "id": f"SMOKE-{index + 1:02}", "synthetic": True,
        "prompt": f"Tình huống thử {index + 1}: {pairs[index % len(pairs)]}. Chưa có hình học, số đo hay bản vẽ đã xác minh. Trả JSON missing_data và requires_review; không kết luận đã có xung đột.",
        "response": '{"missing_data":["verified_geometry","measurements"],"requires_review":true}',
    } for index in range(10)]


def load_sft_cases(path, *, validation=False):
    path = Path(path)
    manifest_path = path.parent / "dataset.json"
    if not manifest_path.is_file() or not 0 < path.stat().st_size <= 32 * 1024 * 1024:
        raise ValueError("A bounded dataset and its manifest are required")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    if manifest.get("files", {}).get(path.name) != checksum:
        raise ValueError("Dataset fingerprint mismatch")
    if manifest.get("schema") != "assistant_geometry_sft_dataset_v1" or manifest.get("purpose") not in {"pilot_feedback_sft_only", "assistant_feedback_sft_experiment"} or manifest.get("expert_accepted") is not False or manifest.get("target_schema_validated") is not True:
        raise ValueError("Use the explicitly validated assistant pilot dataset")
    split = "development_validation" if validation else "train"
    family = manifest.get(split) or {}
    if path.name != split + ".jsonl" or not family.get("family"):
        raise ValueError("Dataset split is not permitted for this operation")
    expected_sources = {s["sha256"] for s in family.get("sources", [])}
    records = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        metadata, messages = row.get("metadata", {}), row.get("messages", [])
        if metadata.get("origin") != "assistant_rule_geometry_verified" or metadata.get("train_eligible") is not True or metadata.get("expert_accepted") is not False or metadata.get("design_label") is not None or metadata.get("geometry_label") not in {"intersection", "no_clash", "insufficient_data"}:
            raise ValueError("Unaccepted label provenance or training scope")
        if metadata.get("project_family") != family["family"] or len(expected_sources) != 2 or set(metadata.get("source_sha256", [])) != expected_sources:
            raise ValueError("Dataset split family/source mismatch")
        if [m.get("role") for m in messages] != ["system", "user", "assistant"] or any(not isinstance(m.get("content"), str) or not m["content"].strip() for m in messages):
            raise ValueError("Use one complete system/user/assistant example")
        target = json.loads(messages[-1]["content"])
        if not isinstance(target, dict) or target.get("requires_review") is not True:
            raise ValueError("Training targets must retain review requirements")
        records.append(row)
    if not records:
        raise ValueError("Dataset is empty")
    return records


def stratified_training_order(records, seed):
    buckets, ordered = {}, []
    for row in records:
        buckets.setdefault(row["metadata"]["geometry_label"], []).append(row)
    generator = random.Random(seed)
    for label in sorted(buckets):
        generator.shuffle(buckets[label])
    while buckets:
        for label in sorted(list(buckets)):
            ordered.append(buckets[label].pop())
            if not buckets[label]:
                del buckets[label]
    return ordered


def encode_completion(tokenizer, messages, context_length):
    if not messages or messages[-1]["role"] != "assistant" or not messages[-1]["content"]:
        raise ValueError("A complete assistant target is required")
    prefix = tokenizer.apply_chat_template(messages[:-1], tokenize=True, add_generation_prompt=True, enable_thinking=False)
    completion = tokenizer.encode(messages[-1]["content"], add_special_tokens=False) + [tokenizer.eos_token_id]
    if len(prefix) + len(completion) > context_length:
        raise ValueError(f"Full prompt/completion exceeds context: {len(prefix) + len(completion)} > {context_length}")
    return {"input_ids": prefix + completion, "attention_mask": [1] * (len(prefix) + len(completion)), "labels": [-100] * len(prefix) + completion}


def validate_sft_dataset(config, path):
    from transformers import AutoTokenizer
    verify_weights(config)
    tokenizer = AutoTokenizer.from_pretrained(config["model_directory"], local_files_only=True, trust_remote_code=False)
    results = {}
    for split in [Path(path), Path(path).with_name("development_validation.jsonl")]:
        if not split.is_file() or not split.stat().st_size:
            continue
        records = load_sft_cases(split, validation=split.name == "development_validation.jsonl")
        encoded = [encode_completion(tokenizer, row["messages"], config["context_length"]) for row in records]
        results[split.name] = {"examples": len(records), "max_total_tokens": max(len(row["input_ids"]) for row in encoded), "min_completion_tokens": min(sum(token != -100 for token in row["labels"]) for row in encoded), "prompt_tokens_masked": True, "truncated_examples": 0}
    return {"purpose": "dataset_validation_only", "model_id": config["model_id"], "revision": config["revision"], "weights_verified": True, "splits": results, "optimizer_steps": 0, "adapter_saved": False, "expert_accuracy": "not_evaluated"}


def inference(config):
    import torch

    model, tokenizer, load_seconds = load_model(config)
    model.eval()
    results = []
    for case in pilot_cases():
        prompt = tokenizer.apply_chat_template(
            [{"role": "user", "content": case["prompt"]}], tokenize=False,
            add_generation_prompt=True, enable_thinking=False,
        )
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=config["context_length"]).to("cuda")
        started = time.perf_counter()
        with torch.inference_mode():
            output = model.generate(**inputs, max_new_tokens=config["max_new_tokens"], do_sample=False, use_cache=True)
        torch.cuda.synchronize()
        elapsed = time.perf_counter() - started
        generated = output[0, inputs.input_ids.shape[1]:]
        text = tokenizer.decode(generated, skip_special_tokens=True)
        results.append({"id": case["id"], "seconds": elapsed, "generated_tokens": len(generated), "text": text})
        print(f"Inference {len(results)}/10: {elapsed:.2f}s", flush=True)
    total_time = sum(item["seconds"] for item in results)
    return {
        "model_id": config["model_id"], "revision": config["revision"], "load_seconds": load_seconds,
        "purpose": "technical_smoke_only", "expert_accuracy": "not_evaluated", "cases": results,
        "tokens_per_second": sum(item["generated_tokens"] for item in results) / total_time,
    }


def adapter_round_trip(model, directory):
    import torch
    from peft import PeftModel, get_peft_model_state_dict

    before = {key: value.detach().cpu().clone() for key, value in get_peft_model_state_dict(model).items()}
    model.save_pretrained(directory, safe_serialization=True)
    reloaded = PeftModel.from_pretrained(model.unload(), directory, is_trainable=False)
    after = get_peft_model_state_dict(reloaded)
    if before.keys() != after.keys() or not all(torch.equal(before[key], after[key].detach().cpu()) for key in before):
        raise ValueError("Reloaded adapter differs from the trained adapter")
    with (Path(directory) / "adapter_model.safetensors").open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    return reloaded, {"reload_status": "passed", "adapter_hash": digest}


def prepare_for_lora(model, keep_frozen_fp16=False):
    from peft import prepare_model_for_kbit_training

    if not keep_frozen_fp16:
        return prepare_model_for_kbit_training(model, gradient_checkpointing_kwargs={"use_reentrant": False})
    # The large frozen embedding/head must stay fp16 to avoid inflating laptop VRAM.
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()
    return model


def run_optimizer_steps(step, optimizer, target_steps):
    updates = []
    losses = []
    hook = optimizer.register_step_post_hook(lambda *_args: updates.append(1))
    try:
        for attempt in range(target_steps * 2):
            previous = len(updates)
            loss = step(attempt)
            if not math.isfinite(loss):
                raise ValueError("Non-finite training loss")
            if len(updates) > previous:
                losses.append(loss)
            print(f"Attempt {attempt + 1}: optimizer_steps={len(updates)}/{target_steps}, loss={loss:.5f}", flush=True)
            if len(updates) == target_steps:
                return {
                    "optimizer_steps": len(updates), "attempted_steps": attempt + 1,
                    "skipped_steps": attempt + 1 - len(updates), "losses": losses,
                }
    finally:
        hook.remove()
    raise RuntimeError("Optimizer attempt limit reached before the required updates")


def train(config, directory, cases=None):
    import torch
    from peft import LoraConfig, get_peft_model, get_peft_model_state_dict

    if Path(directory).exists():
        raise FileExistsError("Use a new adapter directory for each pilot attempt")
    model, tokenizer, load_seconds = load_model(config)
    model = prepare_for_lora(model, keep_frozen_fp16=config.get("keep_frozen_fp16", False))
    model = get_peft_model(model, LoraConfig(
        r=config["lora_rank"], lora_alpha=config["lora_rank"] * 2,
        target_modules=["q_proj", "v_proj"], lora_dropout=0, task_type="CAUSAL_LM",
    ))
    model.train()
    before = {key: value.detach().cpu().clone() for key, value in get_peft_model_state_dict(model).items()}
    optimizer = torch.optim.AdamW([parameter for parameter in model.parameters() if parameter.requires_grad], lr=config["learning_rate"])
    scaler = torch.amp.GradScaler("cuda")
    external_dataset = cases is not None
    cases = stratified_training_order(cases, config["seed"]) if external_dataset else pilot_cases()
    encoded = []
    for case in cases:
        messages = case["messages"] if external_dataset else [{"role": "user", "content": case["prompt"]}, {"role": "assistant", "content": case["response"]}]
        encoded.append(encode_completion(tokenizer, messages, config["context_length"]))
    started = time.perf_counter()
    attempted_labels = {}

    def step(attempt):
        if external_dataset:
            label = cases[attempt % len(cases)]["metadata"]["geometry_label"]
            attempted_labels[label] = attempted_labels.get(label, 0) + 1
        inputs = {key: torch.tensor([value], dtype=torch.long, device="cuda") for key, value in encoded[attempt % len(encoded)].items()}
        optimizer.zero_grad(set_to_none=True)
        with torch.autocast("cuda", dtype=torch.float16):
            loss = model(**inputs).loss
        if not torch.isfinite(loss):
            raise ValueError("Non-finite training loss")
        scaler.scale(loss).backward()
        scaler.step(optimizer)
        scaler.update()
        return float(loss.detach())

    progress = run_optimizer_steps(step, optimizer, config["max_steps"])
    torch.cuda.synchronize()
    train_seconds = time.perf_counter() - started
    after = get_peft_model_state_dict(model)
    changed = any(not torch.equal(before[key], after[key].detach().cpu()) for key in before)
    _reloaded, saved = adapter_round_trip(model, directory)
    result = {
        "model_id": config["model_id"], "revision": config["revision"], "config": config,
        "purpose": "assistant_labelled_feedback_pilot" if external_dataset else "technical_smoke_only_not_expert_labelled_training", "expert_accuracy": "not_evaluated",
        "training_examples": len(cases), "completion_only_loss": True, "truncated_examples": 0,
        "sampling": "seeded_round_robin_by_geometry_label" if external_dataset else "fixed_smoke_cases", "attempted_label_counts": attempted_labels,
        **progress, "adapter_changed": changed,
        "load_seconds": load_seconds, "train_seconds": train_seconds,
        "steps_per_second": progress["optimizer_steps"] / train_seconds, **saved,
    }
    validate_training_result(result, config["max_steps"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["download", "inference", "train"])
    parser.add_argument("--config", type=Path, default=Path("backend/research/configs/pilot.json"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--adapter-dir", type=Path, default=Path("data/adapters/pilot-1"))
    parser.add_argument("--dataset", type=Path, help="Validated assistant-labelled JSONL with sibling dataset.json")
    parser.add_argument("--validate-only", action="store_true", help="Verify weights and full tokenization without optimizer updates")
    args = parser.parse_args()
    if args.output.resolve() == args.config.resolve() or (args.dataset and args.output.resolve() == args.dataset.resolve()) or args.output.suffix.lower() != ".json":
        parser.error("Write a JSON report to a path separate from the configuration")
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    os.environ.setdefault("HF_HOME", str(Path("data/cache/huggingface").resolve()))
    config = json.loads(args.config.read_text(encoding="utf-8"))
    if args.validate_only and (args.mode != "train" or not args.dataset):
        parser.error("--validate-only requires train --dataset")
    if args.dataset and args.mode != "train":
        parser.error("--dataset is only supported for a training pilot")
    validate_config(config, external_dataset=args.dataset is not None)
    cases = load_sft_cases(args.dataset) if args.dataset else None
    if any(args.output.resolve().is_relative_to(path.resolve()) for path in [Path(config["model_directory"]), args.adapter_dir]):
        parser.error("Reports must not overwrite model or adapter files")
    operations = {"download": lambda: download_model(config), "inference": lambda: inference(config), "train": lambda: validate_sft_dataset(config, args.dataset) if args.validate_only else train(config, args.adapter_dir, cases)}
    try:
        report = run_logged(operations[args.mode], args.output, metadata={
            "mode": "dataset_validation" if args.validate_only else args.mode, "config": config,
            "dataset_hash": hashlib.sha256(json.dumps(cases if cases is not None else pilot_cases(), ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest(),
            "dataset_file_sha256": hashlib.sha256(args.dataset.read_bytes()).hexdigest() if args.dataset else None,
        })
    except FileExistsError:
        parser.error("Report path already exists; choose a new .json path")
    print(json.dumps({key: report[key] for key in ["status", "elapsed_seconds"]}), flush=True)
    raise SystemExit(0 if report["status"] == "completed" else 1)


if __name__ == "__main__":
    main()
