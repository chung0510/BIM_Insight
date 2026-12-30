"""Frozen development comparison of base/LoRA feedback; never expert accuracy."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from backend.app.ai_adapter import adapter_settings, load_verified_adapter, model_provenance, verify_adapter
from backend.app.qwen_worker import verify_files
from backend.research.feedback_train import check_runtime, manifest, validate_splits, validate_training_plan
from backend.research.pilot import load_model, load_sft_cases, run_logged


def score_response(text, row, issue):
    from app.ai import validate_advice
    from fastapi import HTTPException

    label, metadata = row["metadata"]["geometry_label"], row["metadata"]
    result = {"valid": False, "reason": None, "domain_checks_complete": False,
              "knowledge_cited": False, "missing_geometry_handled": False,
              "checklist_task_pass": False}
    try:
        advice = validate_advice(text, issue, set(metadata["reference_ids"]))
    except HTTPException as error:
        result["reason"] = (error.headers or {}).get("X-BIM-AI-Reason", error.detail)
        return result
    checks = {check for option in advice["options"] for check in option["checks"]}
    declared = checks | set(advice["missing_data"])
    knowledge = {ref for ref in metadata["reference_ids"] if ref.startswith("knowledge:")}
    result.update(valid=True, domain_checks_complete=set(metadata.get("rule_checks", [])) <= checks,
                  knowledge_cited=not knowledge or bool(knowledge & set(advice["citations"])),
                  missing_geometry_handled=label != "insufficient_data" or "complete_geometry" in declared)
    # This is checklist coverage, not a semantic judgement of design correctness.
    result["checklist_task_pass"] = (result["domain_checks_complete"] and result["knowledge_cited"]
        and result["missing_geometry_handled"] and (label != "intersection" or "design_intent" in declared)
        and all(option["target"] == "pair" for option in advice["options"]))
    return result


def development_gate(baseline, candidate):
    failures = []
    if baseline["total"] != candidate["total"] or not candidate["total"]:
        failures.append("different_or_empty_cases")
    if candidate["valid"] != candidate["total"] or candidate["valid"] < baseline["valid"]:
        failures.append("invalid_or_regressed_output")
    if candidate["checklist_task_pass"] < baseline["checklist_task_pass"]:
        failures.append("checklist_regression")
    if candidate["uncertain_total"] != baseline["uncertain_total"] or candidate["uncertain_handled"] < baseline["uncertain_handled"]:
        failures.append("uncertainty_regression")
    return {"passed": not failures, "failures": failures, "expert_accuracy": "not_evaluated", "independent_test": False,
            "scope": "technical development gate; no statistical non-inferiority or engineering acceptance claim"}


def summarize(findings):
    return {"total": len(findings), "valid": sum(r["valid"] for r in findings),
            "checklist_task_pass": sum(r["checklist_task_pass"] for r in findings),
            "uncertain_total": sum(r["geometry_label"] == "insufficient_data" for r in findings),
            "uncertain_handled": sum(r["geometry_label"] == "insufficient_data" and r["valid"] and r["missing_geometry_handled"] for r in findings),
            "invalid_reasons": dict(Counter(r["reason"] for r in findings if not r["valid"]))}


def generate(config):
    import torch

    locked, training, adapter = config["manifest"], config["training_config"], config["adapter"]
    if locked != manifest() or not 0 < len(config["cases"]) <= 512:
        raise ValueError("Use the pinned model and bounded development cases")
    check_runtime(training)
    verify_adapter(adapter, locked, training["model_directory"])
    if not torch.cuda.is_available() or torch.cuda.mem_get_info()[0] < 3 * 1024 ** 3:
        raise MemoryError("At least 3 GiB free CUDA memory is required")
    model, tokenizer, load_seconds = load_model(training)
    phases, started = [], time.perf_counter()
    for phase in ("base", "adapter"):
        if phase == "adapter":
            model = load_verified_adapter(model, adapter)
        model.eval()
        model.config.use_cache = True
        torch.cuda.reset_peak_memory_stats()
        cases = []
        for item in config["cases"]:
            if time.perf_counter() - started > 2400:
                raise TimeoutError("Development comparison wall time exceeded")
            prompt = tokenizer.apply_chat_template(item["messages"], tokenize=False, add_generation_prompt=True, enable_thinking=False)
            inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
            if not 0 < inputs.input_ids.shape[1] <= 1024:
                raise ValueError("Development prompt exceeds the app context limit")
            before = time.perf_counter()
            with torch.inference_mode():
                output = model.generate(**inputs, max_new_tokens=384, do_sample=False, use_cache=True, pad_token_id=tokenizer.eos_token_id)
            torch.cuda.synchronize()
            tokens = output[0, inputs.input_ids.shape[1]:]
            cases.append({"case_id": item["case_id"], "text": tokenizer.decode(tokens, skip_special_tokens=True),
                          "metrics": {"weights_verified": True, "adapter_verified": phase == "adapter", "input_tokens": int(inputs.input_ids.shape[1]),
                                      "output_tokens": len(tokens), "elapsed_seconds": time.perf_counter() - before}})
            print(f"{phase}: {len(cases)}/{len(config['cases'])}", flush=True)
        phases.append({"phase": phase, "model": model_provenance(locked, adapter if phase == "adapter" else None), "cases": cases,
                       "cuda_allocated_peak_bytes": torch.cuda.max_memory_allocated(), "cuda_reserved_peak_bytes": torch.cuda.max_memory_reserved()})
    verify_files(Path(training["model_directory"]), locked)
    verify_adapter(adapter, locked, training["model_directory"])
    return {"actual_qwen": True, "base_files_unchanged": True, "load_seconds": load_seconds, "phases": phases}


def compare(dataset, adapter_directory, python, output):
    from app.ai import AiService
    from app.knowledge import coordination_case_group

    dataset, output = Path(dataset).resolve(), Path(output).resolve()
    training = json.loads((dataset.parent / "training-config.json").read_text(encoding="utf-8"))
    train = load_sft_cases(dataset.with_name("train.jsonl"))
    rows = load_sft_cases(dataset, validation=True)
    validate_splits(train, rows)
    validate_training_plan(training, len(train), len(rows))
    locked = manifest()
    adapter = adapter_settings(adapter_directory, locked, training["model_directory"])
    prefix = output.with_suffix("")
    payload, raw_path, log_path = (prefix.with_name(prefix.name + suffix) for suffix in ("-input.json", "-raw.json", "-worker.log"))
    for path in (output, payload, raw_path, log_path):
        if path.exists() or path.suffix not in {".json", ".log"} or any(path.is_relative_to(root) for root in (dataset.parent, Path(adapter_directory).resolve(), Path(training["model_directory"]).resolve())):
            raise ValueError("Use fresh comparison outputs outside model, adapter and dataset directories")
    config = {"manifest": locked, "adapter": adapter, "training_config": training,
              "cases": [{"case_id": row["metadata"]["case_id"], "messages": row["messages"][:-1]} for row in rows]}
    output.parent.mkdir(parents=True, exist_ok=True)
    with payload.open("x", encoding="utf-8") as handle:
        json.dump(config, handle, ensure_ascii=False)
    env = {**os.environ, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1", "TOKENIZERS_PARALLELISM": "false", "PYTHONNOUSERSITE": "1"}
    with log_path.open("xb") as log:
        subprocess.run([str(Path(python).resolve()), "-m", "backend.research.feedback_evaluate", "generate", "--input", str(payload), "--output", str(raw_path)],
                       cwd=Path(__file__).resolve().parents[2], env=env, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=2600)
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    if raw.get("status") != "completed" or not raw.get("actual_qwen") or not raw.get("base_files_unchanged") or [p["phase"] for p in raw["phases"]] != ["base", "adapter"]:
        raise ValueError("Incomplete native model comparison")
    cases = {case["case_id"]: case for case in json.loads((dataset.parent / "dataset.json").read_text(encoding="utf-8"))["development_validation"]["cases"]}
    phases = []
    for phase in raw["phases"]:
        expected = model_provenance(locked, adapter if phase["phase"] == "adapter" else None)
        if phase["model"] != expected:
            raise ValueError("Unexpected comparison model provenance")
        findings = []
        for generated, row in zip(phase["cases"], rows, strict=True):
            metadata = row["metadata"]
            if generated["case_id"] != metadata["case_id"]:
                raise ValueError("Comparison case order mismatch")
            AiService.validate_metrics(generated)
            if phase["phase"] == "adapter" and generated["metrics"].get("adapter_verified") is not True:
                raise ValueError("Adapter was not verified")
            issue = cases[metadata["case_id"]]["issue"]
            findings.append({"case_id": metadata["case_id"], "geometry_label": metadata["geometry_label"], "group": coordination_case_group(issue),
                             **score_response(generated["text"], row, issue), "seconds": generated["metrics"]["elapsed_seconds"]})
        phases.append({"phase": phase["phase"], "model": expected, **summarize(findings),
                       "by_label": {label: summarize([r for r in findings if r["geometry_label"] == label]) for label in sorted({r["geometry_label"] for r in findings})},
                       "cases": findings})
    result = {"purpose": "frozen_development_feedback_comparison", "expert_accuracy": "not_evaluated", "independent_test": False,
              "validation_file_sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(), "cases": len(rows), "training_cases_used_as_validation": False,
              "protocol": "single greedy response per case; no retry; app validator and declared checklist coverage; not semantic expert accuracy",
              "phases": phases, "gate": development_gate(*phases)}
    with output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    return {"output": str(output), "gate": result["gate"], "phases": [{k:p[k] for k in ("phase", "total", "valid", "checklist_task_pass", "uncertain_handled")} for p in phases]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    worker = modes.add_parser("generate")
    worker.add_argument("--input", type=Path, required=True)
    worker.add_argument("--output", type=Path, required=True)
    parent = modes.add_parser("compare")
    parent.add_argument("--dataset", type=Path, required=True)
    parent.add_argument("--adapter-dir", type=Path, required=True)
    parent.add_argument("--ai-python", type=Path, required=True)
    parent.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.mode == "generate":
        for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
            os.environ[key] = "1"
        os.environ["TOKENIZERS_PARALLELISM"] = "false"
        config = json.loads(args.input.read_text(encoding="utf-8"))
        protected = (Path(config["training_config"]["model_directory"]).resolve(), Path(config["adapter"]["directory"]).resolve())
        if args.output.exists() or args.output.resolve() == args.input.resolve() or any(args.output.resolve().is_relative_to(p) for p in protected):
            parser.error("Use a fresh generation report outside model and adapter")
        result = run_logged(lambda: generate(config), args.output)
        print(json.dumps({k:result[k] for k in ("status", "elapsed_seconds")}), flush=True)
        raise SystemExit(0 if result["status"] == "completed" else 1)
    print(json.dumps(compare(args.dataset, args.adapter_dir, args.ai_python, args.output)), flush=True)


if __name__ == "__main__":
    main()
