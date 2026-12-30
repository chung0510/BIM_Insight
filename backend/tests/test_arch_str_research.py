import json

import pytest


def test_analytic_arch_str_fixture_has_independent_expected_pairs(tmp_path):
    from backend.research.arch_str import create_analytic_fixture, evaluate_analytic
    from app.clash import check_clashes
    from app.ifc import inspect_ifc
    manifest = create_analytic_fixture(tmp_path / "fixture")
    assert len(manifest["cases"]) == 60
    assert {f["discipline"] for f in manifest["files"]} == {"ARCH", "STR"}
    assert manifest["split"] == "development_only"
    assert all(c["design_label"] is None for c in manifest["cases"])
    sources = []
    for f in manifest["files"]:
        path = tmp_path / "fixture" / f["file"]
        assets = tmp_path / f["discipline"]
        assets.mkdir()
        sources.append({"id": f["sha256"][:32], "sha256": f["sha256"], "name": path.name,
                        "path": str(path), "mapping_path": str(assets / "model.json"), "result": inspect_ifc(path, assets_dir=assets), "dataset": None})
    options = {"mode": "hard", "coordinates_confirmed": True, "shared_references_confirmed": False, "tolerance_mm": 1, "clearance_mm": 50}
    result = check_clashes(sources, options)
    evaluated = evaluate_analytic(manifest, result)
    assert evaluated["scope"] == "synthetic_analytic_boxes_only"
    assert evaluated["cases"] == 60
    assert evaluated["precision"] == evaluated["recall"] == 1
    assert evaluated["engineering_acceptance"] is False
    failed = evaluate_analytic(manifest, {**result, "status": "failed"})
    assert failed["precision"] is None and failed["recall"] is None
    with pytest.raises(FileExistsError):
        create_analytic_fixture(tmp_path / "fixture")


def test_candidate_labels_are_pending_and_are_not_train_test_splits():
    from backend.research.arch_str import candidate_registry
    source = {"id": "a", "sha256": "a" * 64, "discipline": "ARCH"}
    other = {"id": "b", "sha256": "b" * 64, "discipline": "STR"}
    issue = {"id": "one", "kind": "intersection", "a": {"source_id": "a", "guid": "door", "ifc_type": "IfcDoor"}, "b": {"source_id": "b", "guid": "beam", "ifc_type": "IfcBeam"}, "distance_m": .01}
    data = candidate_registry([source, other], {"issues": [issue]})
    assert data["cases"][0]["review_state"] == "unreviewed"
    assert data["cases"][0]["label"] is None
    assert data["cases"][0]["train_eligible"] is False
    assert data["split_status"] == "not_created_pending_review_and_independent_groups"
    assert "không" in data["limitations"].lower()
    assert data["cases"][0]["sources"][0]["sha256"] == source["sha256"]
    assert json.dumps(data)


def test_candidates_do_not_misclassify_wall_slab_as_wall_column_or_include_unrelated_pairs():
    from backend.research.arch_str import candidate_registry
    source, other = {"id": "a", "sha256": "a" * 64}, {"id": "b", "sha256": "b" * 64}
    def issue(identifier, a, b):
        return {"id": identifier, "kind": "intersection", "a": {"source_id": "a", "guid": identifier + "a", "ifc_type": a},
                "b": {"source_id": "b", "guid": identifier + "b", "ifc_type": b}}
    report = {"issues": [issue("wall-slab", "IfcWall", "IfcSlab"), issue("door-wall", "IfcDoor", "IfcWall"),
                         issue("door-beam", "IfcDoor", "IfcBeam"), issue("stair-slab", "IfcStairFlight", "IfcSlab"), issue("wall-column", "IfcWall", "IfcColumn")]}
    data = candidate_registry([source, other], report)
    assert {c["case_id"]: c["group"] for c in data["cases"]} == {"door-beam": "AS01", "stair-slab": "AS02", "wall-column": "AS03", "wall-slab": "AS05"}
    assert "AS04" not in data["case_group_counts"]
    assert data["excluded_other_pair_count"] == 1
