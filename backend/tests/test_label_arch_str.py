import copy
import hashlib
import json

import numpy as np
import pytest


def box(offset=(0., 0., 0.), size=1.):
    vertices = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], dtype=float) * size + offset
    faces = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
    return vertices, faces


@pytest.mark.parametrize("second", [box((.5, .2, .2)), box((.2, .2, .2), .2)])
def test_interior_witness_confirms_overlap_and_containment_independently(second):
    from backend.research.label_arch_str import verify_mesh_pair
    result = verify_mesh_pair(box(), second)
    assert result["label"] == "intersection"
    assert result["method"] == "closed_mesh_winding_and_surface_margin"
    assert min(result["surface_margins_m"]) > .002
    assert all(abs(abs(w) - 1) < 1e-5 for w in result["winding_numbers"])
    assert result["train_eligible"] and not result["expert_accepted"]


def test_disjoint_aabb_confirms_a_scoped_negative():
    from backend.research.label_arch_str import verify_mesh_pair
    result = verify_mesh_pair(box(), box((1.2, 0., 0.)))
    assert result["label"] == "no_clash"
    assert result["separation_lower_bound_m"] == pytest.approx(.2)
    assert result["train_eligible"]


@pytest.mark.parametrize("offset", [(1., 0., 0.), (.9995, 0., 0.)])
def test_touch_and_submargin_overlap_abstain_instead_of_inventing_an_error(offset):
    from backend.research.label_arch_str import verify_mesh_pair
    result = verify_mesh_pair(box(), box(offset))
    assert result["label"] == "insufficient_data"
    assert result["method"] == "no_robust_interior_witness"
    assert result["expert_accepted"] is False


def test_open_and_nonfinite_meshes_cannot_become_confirmed_labels():
    from backend.research.label_arch_str import verify_mesh_pair
    vertices, faces = box()
    assert verify_mesh_pair((vertices, faces[:-1]), box())["method"] == "nonclosed_or_inconsistently_oriented_mesh"
    vertices[0, 0] = np.nan
    with pytest.raises(ValueError, match="mesh"):
        verify_mesh_pair((vertices, faces), box())


def test_world_translation_and_reversed_orientation_preserve_the_witness_result():
    from backend.research.label_arch_str import verify_mesh_pair
    a, af = box((1000000., 2000000., 30.))
    b, bf = box((1000000.5, 2000000.2, 30.2))
    result = verify_mesh_pair((a, af[:, ::-1]), (b, bf))
    assert result["label"] == "intersection"


def example_issue():
    return {"id": "one", "kind": "intersection", "distance_m": .01, "measure_kind": "kernel_protrusion_or_pierce", "a": {"source_id": "a", "guid": "wall", "ifc_type": "IfcWall"}, "b": {"source_id": "b", "guid": "column", "ifc_type": "IfcColumn"}}


def test_sft_record_keeps_geometry_and_design_labels_separate_and_validates_schema():
    from backend.research.label_arch_str import make_training_record, verify_mesh_pair
    from app.ai import validate_advice
    record = make_training_record(example_issue(), verify_mesh_pair(box(), box((.5, 0., 0.))), "jp")
    assert record["metadata"]["geometry_label"] == "intersection"
    assert record["metadata"]["design_label"] is None
    assert record["metadata"]["expert_accepted"] is False
    assert record["metadata"]["origin"] == "assistant_rule_geometry_verified"
    assert record["metadata"]["train_eligible"]
    result = validate_advice(record["messages"][-1]["content"], example_issue(), set(record["metadata"]["reference_ids"]))
    assert result["requires_review"] is True


def test_sft_deduplication_uses_prompt_not_source_ids_and_rejects_conflicting_targets():
    from backend.research.label_arch_str import deduplicate_records, make_training_record, verify_mesh_pair
    record = make_training_record(example_issue(), verify_mesh_pair(box(), box((.5, 0., 0.))), "jp")
    another = copy.deepcopy(record)
    another["metadata"]["case_id"] = "two"
    result = deduplicate_records([record, another])
    assert len(result) == 1
    assert result[0]["metadata"]["support_case_ids"] == ["one", "two"]
    another["messages"][-1]["content"] = json.dumps({"changed": True})
    with pytest.raises(ValueError, match="Conflicting"):
        deduplicate_records([record, another])


def test_runtime_prompt_carries_only_finite_measurements_without_identifiers():
    from app.ai import prompt_messages
    issue = example_issue()
    facts = json.loads(prompt_messages(issue, [])[1]["content"])["verified_facts"]
    assert facts["measurement"] == {"kind": "kernel_protrusion_or_pierce", "value_m": .01}
    assert "source_id" not in json.dumps(facts) and "guid" not in json.dumps(facts)
    issue["distance_m"] = float("nan")
    assert "measurement" not in json.loads(prompt_messages(issue, [])[1]["content"])["verified_facts"]


@pytest.mark.parametrize("files", [{}, {"objects.ifc": "a" * 64}, {"geometry.h5": "a" * 64}])
def test_missing_cache_checksums_are_rejected_before_native_geometry_is_opened(tmp_path, monkeypatch, files):
    import ifcopenshell
    from backend.research.label_arch_str import CachedMeshes
    content = b"raw-source-fingerprint"
    checksum = hashlib.sha256(content).hexdigest()
    source = tmp_path / (checksum + ".ifc")
    source.write_bytes(content)
    cache = tmp_path / "geometry-cache" / "cache"
    cache.mkdir(parents=True)
    (cache / "manifest.json").write_text(json.dumps({"definition": {"source_sha256": checksum}, "files": files, "elements": []}), encoding="utf-8")
    def forbidden(*args):
        raise AssertionError("Unverified cache must not reach native reader")
    monkeypatch.setattr(ifcopenshell, "open", forbidden)
    with pytest.raises(ValueError, match="fingerprint"):
        CachedMeshes(tmp_path, {"sources": [{"id": "a", "sha256": checksum}]}, tmp_path)


def test_negative_sampling_keeps_rare_coordination_groups(tmp_path, monkeypatch):
    import backend.research.label_arch_str as labels
    sources = [{"id": "a", "sha256": "a" * 64}, {"id": "b", "sha256": "b" * 64}]
    (tmp_path / "clashes.json").write_text(json.dumps({"sources": sources, "coverage": {"tested_elements": 60}, "issues": []}), encoding="utf-8")
    class Meshes:
        def __init__(self, *args):
            self.sources = {s["id"]: {"source": s} for s in sources}
        def read(self, source, guid):
            return box() if source == "a" else box((1.2, 0., 0.))
    candidates = []
    for index, kind in enumerate(["IfcWall"] * 20 + ["IfcStairFlight"] * 8 + ["IfcDoor"] * 8):
        sides = [{"source_id": source, "guid": source + str(index), "canonical_guid": source + str(index), "ifc_type": t} for source, t in (("a", kind), ("b", "IfcBeam"))]
        candidates.append({"id": str(index), "kind": "no_clash", "distance_m": .2, "measure_kind": "aabb_separation_lower_bound", "a": sides[0], "b": sides[1]})
    monkeypatch.setattr(labels, "CachedMeshes", Meshes)
    monkeypatch.setattr(labels, "negative_candidates", lambda _: iter(candidates))
    family, _ = labels.build_family(tmp_path, "test", tmp_path, positive_limit=0, negative_limit=6, surface_limit=0)
    assert {case["group"] for case in family["cases"]} == {"AS01", "AS02", "AS03"}
