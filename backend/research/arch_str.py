"""Reproducible local ARCH–STR experiments; source files and production data stay untouched."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time

import ifcopenshell

from app.clash import check_clashes
from app.ifc import inspect_ifc, verified_unit_scale
from app.knowledge import coordination_case_group, knowledge_bundle
from backend.research.hardware_probe import ResourceMonitor
from backend.research.make_fixture import make_fixture


def digest(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def write_json(path, data):
    with Path(path).open("x", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2, allow_nan=False)


def create_analytic_fixture(directory):
    directory = Path(directory)
    specifications = {"ARCH": [], "STR": []}
    cases = []
    for index in range(60):
        group = ("AS01", "AS02", "AS03")[index // 20]
        a_type, b_type = {"AS01": ("IfcDoor", "IfcBeam"), "AS02": ("IfcStairFlight", "IfcSlab"), "AS03": ("IfcWall", "IfcColumn")}[group]
        variant = ("intersection", "separated", "touch", "gap40", "contained")[index % 5]
        case_id = f"{group}-{index:03}-{variant}"
        x, size = index * 10., 1. + (index % 4) * .1
        a_position, a_size = (x, 0, 0), (size, size, size)
        b_position = {"intersection": (x + size / 2, .2, .2), "separated": (x + size + 1, 0, 0),
                      "touch": (x + size, 0, 0), "gap40": (x + size + .04, 0, 0), "contained": (x + .2, .2, .2)}[variant]
        b_size = (.4, .4, .4) if variant == "contained" else (size, size, size)
        specifications["ARCH"].append((a_type, case_id, a_position, a_size))
        specifications["STR"].append((b_type, case_id, b_position, b_size))
        cases.append({"id": case_id, "group": group, "variant": variant,
                      "expected_hard": variant in {"intersection", "contained"},
                      "expected_clearance": variant != "separated", "design_label": None,
                      "a": {"position_m": a_position, "size_m": a_size}, "b": {"position_m": b_position, "size_m": b_size}})
    manifest = make_fixture(directory, specifications=specifications)
    for entry in manifest["files"]:
        model = ifcopenshell.open(str(directory / entry["file"]))
        guids = {p.Name: p.GlobalId for p in model.by_type("IfcElement")}
        for case in cases:
            case["a" if entry["discipline"] == "ARCH" else "b"]["guid"] = guids[case["id"]]
    manifest.update(id="arch_str_analytic_boxes_v1", purpose="independent_analytic_geometry_only", cases=cases,
                    split="development_only", split_group="arch_str_analytic_boxes_family_v1", independent_projects=False,
                    label_origin="constructed_box_relationships_before_engine", engineering_review="not_performed",
                    limitations="Rectangular envelopes, not detailed doors/stairs. One synthetic family, not 60 independent projects or specialist design labels.")
    # make_fixture created this derived manifest in a new directory; replace only our own metadata.
    (directory / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def evaluate_analytic(manifest, report):
    complete = report.get("status") == "completed" and (report.get("coverage") or {}).get("tested_elements") == 2 * len(manifest["cases"]) and not any((report.get("coverage") or {}).get(k, 0) for k in ("missing_geometry", "nonmanifold"))
    actual = {tuple(sorted((issue["a"]["guid"], issue["b"]["guid"]))) for issue in report["issues"]}
    mode = report.get("parameters", {}).get("mode", "hard")
    expected = {tuple(sorted((case["a"]["guid"], case["b"]["guid"]))) for case in manifest["cases"] if case["expected_hard" if mode == "hard" else "expected_clearance"]}
    tp, fp, fn = len(expected & actual), len(actual - expected), len(expected - actual)
    return {"scope": "synthetic_analytic_boxes_only", "cases": len(manifest["cases"]), "mode": mode,
            "geometry_complete": complete, "precision": tp / (tp + fp) if complete and tp + fp else None,
            "recall": tp / (tp + fn) if complete and tp + fn else None, "tp": tp, "fp": fp, "fn": fn,
            "engineering_acceptance": False, "independent_projects": False,
            "case_results": [{"case_id": c["id"], "expected": c["expected_hard" if mode == "hard" else "expected_clearance"],
                              "detected": tuple(sorted((c["a"]["guid"], c["b"]["guid"]))) in actual if complete else None} for c in manifest["cases"]]}


def candidate_registry(sources, report):
    by_source = {s["id"]: s for s in sources}
    buckets, excluded = defaultdict(list), 0
    for issue in report["issues"]:
        types = {issue[side]["ifc_type"] for side in ("a", "b")}
        group = coordination_case_group(issue)
        if group is None:
            excluded += 1
            continue
        buckets[(group, issue["kind"], *sorted(types))].append(issue)
    selected = []
    while buckets and len(selected) < 100:
        for key in sorted(list(buckets)):
            issue = buckets[key].pop(0)
            selected.append({"case_id": issue["id"], "group": key[0], "geometry_observation": issue["kind"],
                             "measurement_m": issue.get("distance_m"), "measure_kind": issue.get("measure_kind"),
                             "sources": [{"sha256": by_source[issue[side]["source_id"]]["sha256"], **issue[side]} for side in ("a", "b")],
                             "review_state": "unreviewed", "label": None, "rationale": "", "reviewer": None,
                             "train_eligible": False, "expected_negative_verified": False})
            if not buckets[key]:
                del buckets[key]
            if len(selected) == 100:
                break
    return {"schema": "arch_str_candidate_registry_v1", "label_origin": "machine_candidates_not_ground_truth", "cases": selected,
            "split_status": "not_created_pending_review_and_independent_groups", "independent_project_groups": 1,
            "case_group_counts": dict(Counter(c["group"] for c in selected)), "pilot_case_ids": [c["case_id"] for c in selected[:10]], "excluded_other_pair_count": excluded, "expert_approval": False,
            "limitations": "Đây là ca ứng viên, không phải nhãn chuyên gia hoặc file import nhãn app. Không đo recall từ riêng cặp engine đã báo; cần ca âm tính/ca bỏ sót độc lập. AS04 tham chiếu chung cần đối chiếu riêng, không suy từ loại cấu kiện. AS05 là nhóm sàn–tường/kết cấu. Chỉ một họ mô hình, chưa đủ nhóm để chia train/validation/test độc lập."}


def run_pair(arch, structure, output, *, synthetic=False):
    paths = [Path(arch).resolve(), Path(structure).resolve()]
    output = Path(output).resolve()
    if any(p.suffix.lower() != ".ifc" or not p.is_file() for p in paths) or paths[0] == paths[1]:
        raise ValueError("Provide two distinct IFC source files")
    if any(output == p.parent or output.is_relative_to(p.parent) or p.is_relative_to(output) for p in paths):
        raise ValueError("Experiment output must be separate from input directories")
    output.mkdir(parents=True, exist_ok=False)
    sources, preflight = [], []
    last = 0.
    def progress(value):
        nonlocal last
        if time.monotonic() - last > 5:
            (output / "progress.json").write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
            print(json.dumps({k: value[k] for k in ("phase", "source_name", "done", "total") if k in value}), flush=True)
            last = time.monotonic()
    with ResourceMonitor() as monitor:
        for role, path in zip(("ARCH", "STR"), paths):
            sha = digest(path)
            model = ifcopenshell.open(str(path))
            scale = verified_unit_scale(model)
            frames = [[float(n) * scale for n in c.WorldCoordinateSystem.Location.Coordinates] for c in model.by_type("IfcGeometricRepresentationContext", include_subtypes=False)]
            storeys = [{"name": p.Name, "elevation_m": float(p.Elevation) * scale if p.Elevation is not None else None} for p in model.by_type("IfcBuildingStorey")]
            preflight.append({"role": role, "file": path.name, "sha256": sha, "bytes": path.stat().st_size, "schema": model.schema,
                              "unit_to_metre": scale, "context_origins_m": frames, "storeys": storeys})
            del model
            assets = output / role
            assets.mkdir()
            result = inspect_ifc(path, assets_dir=assets, progress=progress)
            write_json(output / f"{role}-inspection.json", result)
            sources.append({"id": sha[:32], "sha256": sha, "name": path.name, "discipline": role, "path": str(path),
                            "mapping_path": str(assets / "model.json"), "result": result, "dataset": None})
        if preflight[0]["sha256"] == preflight[1]["sha256"]:
            raise ValueError("Identical IFC content cannot serve as two source models")
        metadata_matches = preflight[0]["context_origins_m"] == preflight[1]["context_origins_m"]
        basis = {"method": "synthetic_constructed_common_frame" if synthetic else "conditional_research_metadata_review", "context_origins_match": metadata_matches,
                 "expert_approval": False, "requires_independent_control_points": not synthetic,
                 "limitations": "This experiment is conditional on the supplied models sharing a frame. Matching origins do not prove survey/design alignment."}
        write_json(output / "preflight.json", {"sources": preflight, "coordinate_basis": basis})
        if not metadata_matches:
            raise ValueError("Model context origins differ; verify alignment before the experiment")
        parameters = {"mode": "hard", "tolerance_mm": 1, "clearance_mm": 50, "coordinates_confirmed": True, "shared_references_confirmed": False}
        # Research-only conditional frame is recorded above; this does not attest an app/project confirmation.
        report = check_clashes(sources, parameters, progress=progress, cache_dir=output / "geometry-cache", work_dir=output)
        report.update(id=hashlib.sha256("".join(s["sha256"] for s in sources).encode()).hexdigest()[:32],
                      sources=[{k: s[k] for k in ("id", "sha256", "name", "discipline")} for s in sources], coordinate_basis=basis)
        write_json(output / "clashes.json", report)
    unchanged = all(digest(p) == entry["sha256"] for p, entry in zip(paths, preflight))
    if not unchanged:
        raise RuntimeError("Source fingerprint changed during processing")
    write_json(output / "candidate-labels.json", candidate_registry(sources, report))
    write_json(output / "knowledge.json", knowledge_bundle())
    summary = {"status": report["status"], "scope": "ARCH–STR", "created_at_utc": datetime.now(timezone.utc).isoformat(),
               "source_files_unchanged": unchanged, "coordinate_basis": basis, "kind_counts": dict(Counter(i["kind"] for i in report["issues"])),
               "coverage": report["coverage"], "resources": monitor.result(), "geometry_seconds": report.get("elapsed_seconds"),
               "expert_approval": False, "fine_tuning_performed": False, "production_database_or_r2_used": False}
    write_json(output / "summary.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    analytic = sub.add_parser("analytic")
    analytic.add_argument("output", type=Path)
    pair = sub.add_parser("pair")
    pair.add_argument("arch", type=Path)
    pair.add_argument("structure", type=Path)
    pair.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "pair":
        result = run_pair(args.arch, args.structure, args.output)
    else:
        args.output.mkdir(parents=True, exist_ok=False)
        manifest = create_analytic_fixture(args.output / "inputs")
        run_pair(args.output / "inputs/ARCH.ifc", args.output / "inputs/STR.ifc", args.output / "run", synthetic=True)
        report = json.loads((args.output / "run/clashes.json").read_text(encoding="utf-8"))
        result = evaluate_analytic(manifest, report)
        write_json(args.output / "evaluation.json", result)
    print(json.dumps(result, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    main()
