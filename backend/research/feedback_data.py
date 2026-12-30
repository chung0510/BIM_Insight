"""Versioned rule-grounded feedback data; no synthetic cases or expert acceptance."""
import argparse
from collections import Counter
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from app.knowledge import building_pair, coordination_case_group, knowledge_bundle
from backend.research.label_arch_str import CachedMeshes, deduplicate_records, make_training_record, prompt_hash, round_robin, verify_mesh_pair
from backend.research.pilot import load_sft_cases


def fingerprint(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def audit_records(train, validation):
    def summarize(rows):
        prompts, patterns, sources = set(), set(), set()
        for row in rows:
            key = prompt_hash(row)
            if key in prompts:
                raise ValueError("Duplicate full prompt within split")
            prompts.add(key)
            sources.update(row["metadata"]["source_sha256"])
            target = json.loads(row["messages"][-1]["content"])
            patterns.add(json.dumps({k: v for k, v in target.items() if k != "citations"}, ensure_ascii=False, sort_keys=True))
        return {"examples": len(rows), "unique_prompts": len(prompts), "response_patterns": len(patterns), "labels": dict(Counter(r["metadata"]["geometry_label"] for r in rows)), "source_sha256": sorted(sources)}, prompts, sources
    a, ap, sources_a = summarize(train)
    b, bp, sources_b = summarize(validation)
    if sources_a & sources_b:
        raise ValueError("Training and validation source fingerprints overlap")
    if ap & bp:
        raise ValueError("Training and validation full prompts overlap")
    return {"train": a, "development_validation": b, "source_overlap": [], "prompt_overlap": [], "independent_test": False}


def extend_surface_cases(family, run_directory, source_cache, limit=80):
    report = json.loads((Path(run_directory) / "clashes.json").read_text(encoding="utf-8"))
    if {s["sha256"] for s in report["sources"]} != {s["sha256"] for s in family["sources"]}:
        raise ValueError("Extra surface run has different source fingerprints")
    meshes = CachedMeshes(run_directory, report, source_cache)
    existing_ids = {row["case_id"] for row in family["cases"]}
    prompts = {prompt_hash(make_training_record(c["issue"], c["verification"], family["family"])) for c in family["cases"]}
    counts = Counter()
    for issue in round_robin(report["issues"]):
        if issue["kind"] != "surface_review" or issue["id"] in existing_ids or not building_pair(issue):
            continue
        geometry = [meshes.read(issue[s]["source_id"], issue[s]["guid"]) for s in ("a", "b")]
        proof = verify_mesh_pair(*geometry, seed_points=[issue.get("point_m"), issue.get("p1_m"), issue.get("p2_m")])
        if proof["label"] != "insufficient_data":
            counts["not_promoted_to_hard"] += 1
            continue
        record = make_training_record(issue, proof, family["family"])
        key = prompt_hash(record)
        if key in prompts:
            counts["duplicate_context_not_added"] += 1
            continue
        prompts.add(key)
        family["cases"].append({"case_id": issue["id"], "group": coordination_case_group(issue), "project_family": family["family"], "issue": issue, "source_sha256": [meshes.sources[issue[s]["source_id"]]["source"]["sha256"] for s in ("a", "b")], "verification": proof, "origin": "assistant_rule_geometry_verified", "design_label": None, "expert_accepted": False, "train_eligible": True})
        counts["real_cases_added"] += 1
        print(json.dumps({"phase": "real_surface_labels", "added": counts["real_cases_added"]}), flush=True)
        if counts["real_cases_added"] >= limit:
            break
    return dict(counts)


def build_dataset(parent, output, surface_run=None, source_cache=Path("data/inspections/cache/models")):
    parent, output = Path(parent).resolve(), Path(output).resolve()
    if output.exists():
        raise FileExistsError(output)
    if output.is_relative_to(parent) or parent.is_relative_to(output):
        raise ValueError("Use a separate new dataset directory")
    load_sft_cases(parent / "train.jsonl")
    load_sft_cases(parent / "development_validation.jsonl", validation=True)
    original = json.loads((parent / "dataset.json").read_text(encoding="utf-8"))
    data = copy.deepcopy(original)
    extra = extend_surface_cases(data["train"], surface_run, source_cache) if surface_run else {}
    records = {}
    for split in ("train", "development_validation"):
        rows = []
        for case in data[split]["cases"]:
            case["group"] = coordination_case_group(case["issue"])
            row = make_training_record(case["issue"], case["verification"], data[split]["family"])
            row["metadata"]["source_sha256"] = case["source_sha256"]
            rows.append(row)
        records[split] = deduplicate_records(rows)
        data[split]["counts"] = dict(Counter(c["verification"]["label"] for c in data[split]["cases"]))
    training_prompts = {prompt_hash(row) for row in records["train"]}
    before = len(records["development_validation"])
    records["development_validation"] = [r for r in records["development_validation"] if prompt_hash(r) not in training_prompts]
    audit = audit_records(records["train"], records["development_validation"])
    if not records["train"] or not records["development_validation"]:
        raise ValueError("Both train and development validation must contain unique examples")
    protocol = json.loads(Path(__file__).with_name("feedback_protocol.json").read_text(encoding="utf-8"))
    output.mkdir(parents=True, exist_ok=False)
    for split, rows in records.items():
        with (output / (split + ".jsonl")).open("x", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
    for name, value in (("knowledge.json", knowledge_bundle()), ("label-protocol.json", protocol), ("audit.json", audit)):
        (output / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    data.update(purpose="assistant_feedback_sft_experiment", knowledge_version=knowledge_bundle()["version"], train_unique_prompts=len(records["train"]), validation_unique_prompts=len(records["development_validation"]), cross_split_duplicate_prompts_removed=before-len(records["development_validation"]))
    data["lineage"] = {"parent_dataset": str(parent), "parent_sha256": fingerprint(parent / "dataset.json"), "existing_geometric_labels_changed": False, "new_surface_cases": extra, "recorded_at_utc": datetime.now(timezone.utc).isoformat()}
    data["files"] = {name: fingerprint(output / name) for name in ("train.jsonl", "development_validation.jsonl", "knowledge.json", "label-protocol.json", "audit.json")}
    (output / "dataset.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    config = json.loads((parent / "training-config.json").read_text(encoding="utf-8"))
    config.pop("max_steps", None)
    config.update(purpose="assistant_feedback_sft_experiment", epochs=2, gradient_accumulation_steps=2, learning_rate=.0001, patience=1, min_delta=.001, max_optimizer_updates=400, wall_time_seconds=1800)
    (output / "training-config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    card = f"""# ARCH–STR: dữ liệu phản hồi theo tình huống

Train JP: {len(data['train']['cases'])} ca hình học thật, {len(records['train'])} prompt duy nhất. Development validation Snowdon: {len(records['development_validation'])} prompt; đã dùng trong phát triển, không phải blind test. Phân bố/độ đa dạng ở `audit.json`. Không có tập test độc lập.

Nhãn hình học cũ giữ nguyên. Ca bề mặt bổ sung được tính lại trên mesh nguồn có fingerprint; không nâng surface thành hard clash, không nhân bản/paraphrase để tăng số lượng. Target được soạn theo quy tắc có nguồn, không dùng đầu ra Qwen làm đáp án chuẩn. Các checklist là việc cần kiểm, không phải thuộc tính đã đọc được hoặc ý đồ thiết kế đã phê duyệt. `expert_accepted=false`, `design_label=null`.

Các nhóm gồm cửa/lỗ mở, thang/chiếu nghỉ, tường/chịu lực và sàn/liên kết. Phân biệt phần kết cấu và hoàn thiện, khai báo LoadBearing với vai trò thực tế, quan hệ kết nối với phê duyệt. Mọi ngưỡng kiểm chứng là thiết lập thực nghiệm, không tự là quy chuẩn.

Chỉ đánh giá khả năng phản hồi tuân thủ bằng chứng/checklist/nguồn. Macro loss và rule compliance không chứng minh độ chính xác chuyên gia hoặc khả năng chấm điểm. Số mẫu ít của từng nhóm được ghi rõ; không gán confidence hoặc điểm chuyên môn giả.

Hồ sơ do người dùng cung cấp, chỉ dùng cục bộ; quyền phân phối lại chưa được xác lập. Không tự upload mô hình/dataset/adapter. Nguồn, phiên bản và giới hạn ở `knowledge.json` và `label-protocol.json`.

## Căn cứ dùng trong đợt này
"""
    for source in protocol["sources"]:
        card += f"\n- [{source['publisher']}: {source['id']}]({source['url']}): {source['use']}\n"
    (output / "DATASET_CARD.md").write_text(card, encoding="utf-8")
    return {"output": str(output), "audit": audit, "additional_surface_cases": extra}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--surface-run", type=Path)
    parser.add_argument("--source-cache", type=Path, default=Path("data/inspections/cache/models"))
    args = parser.parse_args()
    print(json.dumps(build_dataset(args.parent, args.output, args.surface_run, args.source_cache)), flush=True)


if __name__ == "__main__":
    main()
