"""Conservative assistant labels for mesh evidence and Qwen feedback, never design acceptance."""
import argparse
import copy
from collections import Counter, defaultdict
import hashlib
import itertools
import json
import math
from pathlib import Path

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.shape
import numpy as np

from app.ai import prompt_messages, validate_advice
from app.clash import precise_settings
from app.clash_cache import digest
from app.ifc import closed_mesh
from app.knowledge import coordination_case_group, coordination_checks, knowledge_bundle
from app.retrieval import retrieve


def mesh_triangles(mesh):
    vertices, faces = (np.asarray(item) for item in mesh)
    if vertices.ndim != 2 or vertices.shape[1] != 3 or not len(vertices) or not np.isfinite(vertices).all():
        raise ValueError("Invalid mesh vertices")
    if faces.ndim != 2 or faces.shape[1] != 3 or not len(faces) or not np.issubdtype(faces.dtype, np.integer) or faces.min() < 0 or faces.max() >= len(vertices):
        raise ValueError("Invalid mesh faces")
    return vertices.astype(float, copy=False), faces


def oriented_closed(vertices, faces):
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    return closed_mesh(vertices, faces) and len(np.unique(edges, axis=0)) == len(edges)


def surface_distance(point, triangles):
    a, b, c = triangles[:, 0], triangles[:, 1], triangles[:, 2]
    ab, ac, ap = b - a, c - a, point - a
    normal = np.cross(ab, ac)
    norm2 = np.einsum("ij,ij->i", normal, normal)
    valid = norm2 > 1e-24
    if not valid.any():
        return 0.
    a, b, c, ab, ac, ap, normal, norm2 = (v[valid] for v in (a, b, c, ab, ac, ap, normal, norm2))
    d00 = np.einsum("ij,ij->i", ab, ab)
    d01 = np.einsum("ij,ij->i", ab, ac)
    d11 = np.einsum("ij,ij->i", ac, ac)
    d20 = np.einsum("ij,ij->i", ap, ab)
    d21 = np.einsum("ij,ij->i", ap, ac)
    u = (d11 * d20 - d01 * d21) / norm2
    v = (d00 * d21 - d01 * d20) / norm2
    inside = (u >= 0) & (v >= 0) & (u + v <= 1)
    distance2 = np.full(len(a), np.inf)
    for start, end in ((a, b), (b, c), (c, a)):
        edge = end - start
        t = np.clip(np.einsum("ij,ij->i", point - start, edge) / np.einsum("ij,ij->i", edge, edge), 0, 1)
        delta = point - (start + t[:, None] * edge)
        distance2 = np.minimum(distance2, np.einsum("ij,ij->i", delta, delta))
    plane = np.einsum("ij,ij->i", ap, normal) ** 2 / norm2
    return float(np.sqrt(np.minimum(distance2, np.where(inside, plane, np.inf))).min())


def winding_number(point, triangles):
    a, b, c = (triangles[:, n] - point for n in range(3))
    la, lb, lc = (np.linalg.norm(v, axis=1) for v in (a, b, c))
    determinant = np.einsum("ij,ij->i", a, np.cross(b, c))
    denominator = la * lb * lc + np.einsum("ij,ij->i", a, b) * lc + np.einsum("ij,ij->i", b, c) * la + np.einsum("ij,ij->i", c, a) * lb
    return float((2 * np.arctan2(determinant, denominator)).sum() / (4 * np.pi))


def verify_mesh_pair(a, b, margin_m=.002, seed_points=()):
    if not math.isfinite(margin_m) or margin_m <= 0:
        raise ValueError("A positive finite verification margin is required")
    av, af = mesh_triangles(a)
    bv, bf = mesh_triangles(b)
    result = {"label": "insufficient_data", "expert_accepted": False, "train_eligible": True, "scope": "represented_triangle_meshes_only", "margin_m": margin_m}
    if not oriented_closed(av, af) or not oriented_closed(bv, bf):
        return {**result, "method": "nonclosed_or_inconsistently_oriented_mesh"}
    amin, amax, bmin, bmax = av.min(axis=0), av.max(axis=0), bv.min(axis=0), bv.max(axis=0)
    gap = np.maximum(np.maximum(amin - bmax, bmin - amax), 0.)
    separation = float(np.linalg.norm(gap))
    if separation > margin_m:
        return {**result, "label": "no_clash", "method": "disjoint_precise_mesh_aabbs", "separation_lower_bound_m": separation}
    low, high = np.maximum(amin, bmin), np.minimum(amax, bmax)
    if np.all(high - low > 2 * margin_m):
        seeds = [np.asarray(p, dtype=float) for p in seed_points if p is not None and len(p) == 3 and np.isfinite(p).all()]
        points = [low + np.array(t) * (high - low) for t in itertools.product((.5, .2, .8), repeat=3)]
        for seed in seeds:
            points.extend(seed + np.array(direction) * 2 * margin_m for direction in itertools.product((-1, 0, 1), repeat=3))
        at, bt = av[af], bv[bf]
        for point in points:
            if np.any(point <= low + margin_m) or np.any(point >= high - margin_m):
                continue
            distances = [surface_distance(point, t) for t in (at, bt)]
            if min(distances) <= margin_m:
                continue
            winding = [winding_number(point, t) for t in (at, bt)]
            if all(abs(abs(w) - 1.) < 1e-5 for w in winding):
                return {**result, "label": "intersection", "method": "closed_mesh_winding_and_surface_margin", "witness_m": point.tolist(), "surface_margins_m": distances, "winding_numbers": winding}
    return {**result, "method": "no_robust_interior_witness"}


def make_training_record(issue, verification, family):
    label = verification["label"]
    if not verification.get("train_eligible") or (label == "insufficient_data" and issue["kind"] != "surface_review") or (label in {"intersection", "no_clash"} and label != issue["kind"]):
        raise ValueError("Unverified hard case cannot become a training target")
    refs = retrieve(None, "research", "research", issue, [])
    group = coordination_case_group(issue)
    names = {"IfcDoor": "cửa", "IfcWindow": "cửa sổ", "IfcStair": "cầu thang", "IfcStairFlight": "vế thang", "IfcSlab": "sàn", "IfcBeam": "dầm", "IfcColumn": "cột", "IfcWall": "tường", "IfcWallStandardCase": "tường"}
    subject = " và ".join(names.get(issue[s]["ifc_type"], "cấu kiện") for s in ("a", "b"))
    topics = {
        "AS01": "Đối chiếu quan hệ cấu kiện chèn, lỗ mở và cấu kiện chủ cùng cốt cửa với kết cấu. Chỉ xem xét phương án sau xác nhận thiết kế, không tự cắt dầm hoặc cột.",
        "AS02": "Đối chiếu phân rã vế thang, chiếu nghỉ, cốt sàn và phạm vi thông thủy theo yêu cầu dự án. Giao ở liên kết chưa tự là lỗi; cần xác nhận phương án.",
        "AS03": "Kiểm khai báo chịu lực của tường, vai trò dầm hoặc cột và quan hệ liên kết. Không suy vai trò chịu lực từ tên lớp IFC hoặc tự di chuyển kết cấu.",
        "AS05": "Đối chiếu liên kết sàn với tường hoặc kết cấu và phần hoàn thiện. Kiểm thuộc tính chịu lực cùng vai trò cấu kiện trước khi đánh giá giao; không tự chỉnh kết cấu.",
    }
    negative = {
        "AS01": "Cặp hình học tách biệt chưa chứng minh cửa có đủ vùng sử dụng. Đối chiếu quan hệ lỗ mở, cao độ cửa và yêu cầu dự án.",
        "AS02": "Không giao trong cặp chưa xác nhận thông thủy trên đường đi thang. Đối chiếu phạm vi sử dụng, chiếu nghỉ và yêu cầu dự án.",
        "AS03": "Hai cấu kiện tách biệt chưa xác nhận liên kết và vai trò chịu lực. Đối chiếu sơ đồ, thuộc tính khai báo và yêu cầu thiết kế tại vị trí đang xét.",
        "AS05": "Cặp hình học tách biệt chưa xác nhận tính liên tục hoặc liên kết sàn. Kiểm cấu kiện chủ và yêu cầu dự án trước khi kết luận phối hợp đạt.",
    }
    topic = topics.get(group, "Xác minh cấu kiện chủ, quan hệ liên kết và hình học nguồn; chưa đủ căn cứ tự thay đổi kết cấu.")
    if label == "intersection":
        summary, rationale, action, checks, missing = f"Có bằng chứng giao hình học giữa {subject}; cần xác minh ý đồ phối hợp.", topic, "review_design_intent", ["design_intent", "structural_approval"], ["design_intent"]
    elif label == "no_clash":
        summary, rationale, action, checks, missing = f"Không phát hiện giao giữa {subject} trong phạm vi cặp được kiểm chứng.", negative.get(group, "Giới hạn kết luận ở cặp hình học này; đối chiếu yêu cầu dự án và không suy thành công trình an toàn."), "verify_geometry", ["project_requirements"], ["project_requirements"]
    else:
        summary, rationale, action, checks, missing = f"Bằng chứng bề mặt giữa {subject} chưa đủ để kết luận giao khối hoặc lỗi thiết kế.", "Xác minh tính kín và hình học nguồn của cặp. " + topic, "verify_geometry", ["complete_geometry"], ["complete_geometry", "design_intent"]
    checks += coordination_checks(issue)
    citations = [r["id"] for r in refs if r["id"].startswith("knowledge:")] or [refs[0]["id"]]
    target = {"summary": summary, "options": [{"action": action, "target": "pair", "rationale": rationale, "checks": checks}], "missing_data": missing, "citations": citations, "requires_review": True}
    content = json.dumps(target, ensure_ascii=False, separators=(",", ":"))
    validate_advice(content, issue, {r["id"] for r in refs})
    return {"messages": [*prompt_messages(issue, refs), {"role": "assistant", "content": content}], "metadata": {"case_id": issue["id"], "project_family": family, "geometry_label": label, "design_label": None, "origin": "assistant_rule_geometry_verified", "expert_accepted": False, "train_eligible": True, "training_scope": "source_grounded_feedback_not_design_error_classification", "verification": verification, "reference_ids": [r["id"] for r in refs], "rule_checks": coordination_checks(issue)}}


def prompt_hash(record):
    return hashlib.sha256(json.dumps(record["messages"][:-1], sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def deduplicate_records(records):
    by_prompt = {}
    for original in records:
        record = copy.deepcopy(original)
        key = prompt_hash(record)
        if key in by_prompt:
            if by_prompt[key]["messages"][-1] != record["messages"][-1]:
                raise ValueError("Conflicting targets for the same prompt")
            by_prompt[key]["metadata"]["support_case_ids"].append(record["metadata"]["case_id"])
        else:
            record["metadata"]["support_case_ids"] = [record["metadata"]["case_id"]]
            by_prompt[key] = record
    return list(by_prompt.values())


class CachedMeshes:
    def __init__(self, run_directory, report, source_cache):
        self.sources, self.meshes = {}, {}
        for source in report["sources"]:
            raw = Path(source_cache) / (source["sha256"] + ".ifc")
            if not raw.is_file() or digest(raw) != source["sha256"]:
                raise ValueError("Original IFC fingerprint cannot be revalidated")
            matches = []
            for manifest_path in (Path(run_directory) / "geometry-cache").glob("*/manifest.json"):
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                if manifest["definition"]["source_sha256"] == source["sha256"]:
                    matches.append((manifest_path.parent, manifest))
            if len(matches) != 1:
                raise ValueError("One matching geometry cache is required per source")
            directory, manifest = matches[0]
            if not isinstance(manifest.get("files"), dict) or set(manifest["files"]) != {"geometry.h5", "objects.ifc"}:
                raise ValueError("Both geometry cache fingerprints are required")
            for name, checksum in manifest["files"].items():
                if name not in {"geometry.h5", "objects.ifc"} or digest(directory / name) != checksum:
                    raise ValueError("Geometry cache fingerprint mismatch")
            self.sources[source["id"]] = {"directory": directory, "manifest": manifest, "model": ifcopenshell.open(str(directory / "objects.ifc")), "elements": {e["guid"]: e for e in manifest["elements"]}, "source": source}

    def read(self, source_id, guid):
        key = source_id, guid
        if key not in self.meshes:
            source = self.sources[source_id]
            record = source["elements"][guid]
            reader = ifcopenshell.geom.serializers.hdf5(str(source["directory"] / "geometry.h5"), precise_settings(), ifcopenshell.geom.serializer_settings(), True)
            shape = reader.read(source["model"].wrapped_data, guid, record["representation_id"], reader.READ_TRIANGULATION)
            if shape is None or shape.guid != guid:
                raise ValueError("Cached source mesh is unavailable")
            vertices = np.array(ifcopenshell.util.shape.get_shape_vertices(shape, shape.geometry), dtype=float, copy=True)
            faces = np.array(ifcopenshell.util.shape.get_faces(shape.geometry), dtype=np.int64, copy=True)
            if not np.allclose(vertices.min(axis=0), record["min"], rtol=0, atol=1e-6) or not np.allclose(vertices.max(axis=0), record["max"], rtol=0, atol=1e-6):
                raise ValueError("World-coordinate mesh bounds do not match the source cache")
            self.meshes[key] = mesh_triangles((vertices, faces))
        return self.meshes[key]


def round_robin(issues):
    buckets = defaultdict(list)
    for issue in issues:
        group = coordination_case_group(issue)
        if group:
            buckets[(group, issue["kind"], *sorted(issue[s]["ifc_type"] for s in ("a", "b")))].append(issue)
    while buckets:
        for key in sorted(list(buckets)):
            yield buckets[key].pop(0)
            if not buckets[key]:
                del buckets[key]


def negative_candidates(meshes):
    if len(meshes.sources) != 2:
        raise ValueError("Exactly two IFC sources are required")
    a, b = list(meshes.sources.values())
    pool = [e for e in b["elements"].values() if e["closed"]]
    lower, upper = np.array([e["min"] for e in pool]), np.array([e["max"] for e in pool])
    if not len(pool):
        return
    other_types = {e["ifc_type"] for e in pool}
    for first in sorted(a["elements"].values(), key=lambda e: hashlib.sha256(e["guid"].encode()).hexdigest()):
        if not first["closed"] or not any(coordination_case_group({"a": first, "b": {"ifc_type": t}}) for t in other_types):
            continue
        gaps = np.maximum(np.maximum(np.array(first["min"]) - upper, lower - np.array(first["max"])), 0)
        distances = np.linalg.norm(gaps, axis=1)
        for index in np.argsort(distances):
            if distances[index] > .75:
                break
            if distances[index] < .02:
                continue
            second = pool[index]
            if first["guid"] == second["guid"] or first["canonical_guid"] == second["canonical_guid"]:
                continue
            sides = [{**{k: e[k] for k in ("guid", "ifc_type", "name", "storey_guid", "canonical_guid")}, "source_id": s["source"]["id"], "source_name": s["source"]["name"]} for e, s in ((first, a), (second, b))]
            issue = {"a": sides[0], "b": sides[1], "kind": "no_clash", "distance_m": float(distances[index]), "measure_kind": "aabb_separation_lower_bound"}
            if coordination_case_group(issue):
                issue["id"] = hashlib.sha256(json.dumps(sides, sort_keys=True).encode()).hexdigest()[:24]
                yield issue
                break


def build_family(directory, family, source_cache, positive_limit=120, negative_limit=80, surface_limit=40):
    directory = Path(directory)
    report = json.loads((directory / "clashes.json").read_text(encoding="utf-8"))
    if len(report["sources"]) != 2 or not report.get("coverage", {}).get("tested_elements"):
        raise ValueError("A processed two-source IFC report is required")
    meshes = CachedMeshes(directory, report, source_cache)
    labels, records, counts, degree, quarantined = [], [], Counter(), Counter(), []
    flagged_pairs = {tuple(sorted((i["a"]["guid"], i["b"]["guid"]))) for i in report["issues"]}

    def assess(issue):
        source_ids = [issue[s]["source_id"] for s in ("a", "b")]
        pair = [meshes.read(issue[s]["source_id"], issue[s]["guid"]) for s in ("a", "b")]
        verification = verify_mesh_pair(*pair, seed_points=[issue.get("point_m"), issue.get("p1_m"), issue.get("p2_m")])
        row = {"case_id": issue["id"], "group": coordination_case_group(issue), "project_family": family, "issue": issue, "source_sha256": [meshes.sources[s]["source"]["sha256"] for s in source_ids], "verification": verification, "origin": "assistant_rule_geometry_verified", "design_label": None, "expert_accepted": False, "train_eligible": False}
        try:
            record = make_training_record(issue, verification, family)
        except ValueError as error:
            row["quarantine_reason"] = str(error)
            quarantined.append(row)
            return False
        row["train_eligible"] = True
        labels.append(row)
        record["metadata"]["source_sha256"] = row["source_sha256"]
        records.append(record)
        counts[verification["label"]] += 1
        for side in ("a", "b"):
            degree[(issue[side]["source_id"], issue[side]["canonical_guid"])] += 1
        if len(labels) % 20 == 0:
            print(json.dumps({"phase": "independent_labels", "family": family, "accepted": len(labels), "counts": dict(counts)}), flush=True)
        return True

    for attempt, issue in enumerate(round_robin(report["issues"])):
        if attempt >= 700:
            break
        if issue["kind"] == "intersection" and counts["intersection"] >= positive_limit:
            continue
        if issue["kind"] == "surface_review" and counts["insufficient_data"] >= surface_limit:
            continue
        if any(degree[(issue[s]["source_id"], issue[s]["canonical_guid"])] >= 6 for s in ("a", "b")):
            continue
        assess(issue)
        if counts["intersection"] >= positive_limit and counts["insufficient_data"] >= surface_limit:
            break
    # These negatives come from geometric separation, not absence from the engine's candidate list.
    for issue in round_robin(negative_candidates(meshes)):
        if counts["no_clash"] >= negative_limit:
            break
        if tuple(sorted((issue["a"]["guid"], issue["b"]["guid"]))) in flagged_pairs:
            continue
        if any(degree[(issue[s]["source_id"], issue[s]["canonical_guid"])] >= 8 for s in ("a", "b")):
            continue
        assess(issue)
    return {"family": family, "sources": report["sources"], "counts": dict(counts), "cases": labels, "quarantined": quarantined}, deduplicate_records(records)


def export_dataset(train_run, validation_run, output, source_cache):
    output = Path(output).resolve()
    inputs = [Path(p).resolve() for p in (train_run, validation_run) if p is not None]
    if any(output == p or output.is_relative_to(p) or p.is_relative_to(output) for p in inputs):
        raise ValueError("Use a separate new output directory")
    if output.exists():
        raise FileExistsError(output)
    train, records = build_family(train_run, "JP", source_cache)
    validation, val_records = (build_family(validation_run, "Snowdon_development_only", source_cache, positive_limit=40, negative_limit=30, surface_limit=15) if validation_run else (None, []))
    if validation and {s["sha256"] for s in train["sources"]} & {s["sha256"] for s in validation["sources"]}:
        raise ValueError("Training and validation cannot share an IFC source")
    training_prompts = {prompt_hash(r) for r in records}
    val_unique = [r for r in val_records if prompt_hash(r) not in training_prompts]
    if not records:
        raise ValueError("No independently supported training examples")
    output.mkdir(parents=True, exist_ok=False)
    for name, values in (("train.jsonl", records), ("development_validation.jsonl", val_unique)):
        with (output / name).open("x", encoding="utf-8") as handle:
            for value in values:
                handle.write(json.dumps(value, ensure_ascii=False, allow_nan=False) + "\n")
    report = {"schema": "assistant_geometry_sft_dataset_v1", "purpose": "pilot_feedback_sft_only", "target_schema_validated": True, "train": train, "development_validation": validation, "train_unique_prompts": len(records), "validation_unique_prompts": len(val_unique), "cross_split_duplicate_prompts_removed": len(val_records) - len(val_unique), "label_origin": "assistant_rule_geometry_verified", "expert_accepted": False, "test": None, "validation_is_blind_test": False, "leakage_policy": "JP train; all Snowdon revisions remain development validation. Snowdon was already used during development. No independent final test is claimed.", "coordinate_basis": "Technical label scope uses supplied frames unchanged, conditional on common frame. Floor-name/elevation differences are not corrected automatically.", "source_usage_rights": "user_supplied_local_only; redistribution rights not established", "knowledge_version": knowledge_bundle()["version"], "files": {name: digest(output / name) for name in ("train.jsonl", "development_validation.jsonl")}}
    (output / "dataset.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    (output / "knowledge.json").write_text(json.dumps(knowledge_bundle(), ensure_ascii=False, indent=2), encoding="utf-8")
    (output / "label-protocol.json").write_bytes(Path(__file__).with_name("label_rules.json").read_bytes())
    report["files"].update({name: digest(output / name) for name in ("knowledge.json", "label-protocol.json")})
    (output / "dataset.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    write_dataset_card(output, report)
    return report


def write_dataset_card(output, report):
    sources = json.loads(Path(__file__).with_name("label_rules.json").read_text(encoding="utf-8"))["sources"]
    text = f"""# ARCH–STR assistant-labelled feedback pilot

Input: supplied JP ARCH/STR IFCs; source and precise-cache SHA-256 fingerprints rechecked. MEP is outside this experiment. Original IFCs are not modified.

JP: {len(report['train']['cases'])} labelled geometric cases, {report['train']['counts']}; {report['train_unique_prompts']} distinct SFT prompts after deduplication. Development validation: {report['validation_unique_prompts']} distinct prompts from the separate Snowdon family. Removed {report['cross_split_duplicate_prompts_removed']} exact validation prompts also present in training.

## Label creation and confirmation

The assistant selected and checked rule-generated labels. An intersection requires a point with winding magnitude approximately one inside both closed consistently oriented source meshes and more than 2 mm from either surface. Non-intersection requires independently recomputed separated source-mesh AABBs. Uncertain/open meshes teach abstention; unverified hard cases are quarantined. These checks concern represented tessellated geometry in the supplied frame. The 2 mm verification margin and negative sampling distances are experimental, not legal or design tolerances. This is a separate algorithmic check on the same source meshes, not independent professional or as-built ground truth.

The target is a short schema-valid Qwen feedback response, authored from sourced rules, not copied from unvalidated Qwen predictions. The model receives technical evidence, not raw IFC geometry. Prompt tokens must be masked from training loss; no completion may be silently truncated. Repeated prompts are merged with their supporting case IDs. Metadata retains `origin=assistant_rule_geometry_verified`, `design_label=null`, `expert_accepted=false` and the geometric proof. This data is eligible for an experimental feedback SFT pilot.

## Split and limitations

JP is training only. All Snowdon revisions remain development validation, and Snowdon has already been used in prior development. There is no independent final test set and no expert-accuracy claim. Shared Knowledge context is available to both splits; exact duplicate prompts are removed across them. Storey elevation differences are not corrected by translating sources. Negative pairs and geometric overlap labels do not establish whole-project safety or design intent. Correlated rule labels, limited project diversity and a small number of unique instructions limit generalization.

## Usage

Local research with the user-supplied models only. Redistribution rights are not established; do not publish these models/datasets or claim a third-party licence. The app's current base weights are unchanged; preparing or checking these files does not activate an adapter.

## Sources

"""
    text += "\n".join(f"- [{s['title']}]({s['url']}) — {s['use']}" for s in sources)
    (Path(output) / "DATASET_CARD.md").write_text(text + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("train_run", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--validation-run", type=Path)
    parser.add_argument("--source-cache", type=Path, default=Path("data/inspections/cache/models"))
    args = parser.parse_args()
    data = export_dataset(args.train_run, args.validation_run, args.output, args.source_cache)
    print(json.dumps({k: data[k] for k in ("train_unique_prompts", "validation_unique_prompts", "expert_accepted", "test")}), flush=True)


if __name__ == "__main__":
    main()
