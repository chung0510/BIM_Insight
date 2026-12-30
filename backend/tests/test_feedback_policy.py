import json

import pytest

from app.ai import prompt_messages, validate_advice
from app.knowledge import coordination_case_group
from app.retrieval import retrieve
from backend.research.label_arch_str import make_training_record


def pair(a, b, kind="intersection"):
    return {"id": "case", "kind": kind, "a": {"ifc_type": a, "source_id": "a" * 32, "guid": "A"}, "b": {"ifc_type": b, "source_id": "b" * 32, "guid": "B"}, "distance_m": .025, "measure_kind": "kernel_protrusion_or_pierce"}


@pytest.mark.parametrize("a,b,checks", [
    ("IfcDoor", "IfcBeam", ["opening_relationship"]),
    ("IfcStairFlight", "IfcSlab", ["stair_relationship"]),
    ("IfcWall", "IfcColumn", ["load_bearing_role", "connection_relationship"]),
    ("IfcWall", "IfcSlab", ["load_bearing_role", "connection_relationship"]),
    ("IfcPipeSegment", "IfcBeam", []),
    ("IfcBuildingElementProxy", "IfcBeam", []),
])
def test_prompt_carries_only_checks_supported_by_the_pair_domain(a, b, checks):
    from app.knowledge import coordination_checks
    issue = pair(a, b)
    assert coordination_checks(issue) == checks
    facts = json.loads(prompt_messages(issue, retrieve(None, "p", "r", issue, []))[1]["content"])["verified_facts"]
    assert facts.get("review_checks", []) == checks


def test_wall_slab_pairs_have_relationship_guidance_and_do_not_assert_a_design_error():
    issue = pair("IfcWall", "IfcSlab")
    assert coordination_case_group(issue) == "AS05"
    refs = retrieve(None, "p", "r", issue, [])
    assert any("AS-K13" in r["id"] for r in refs)
    assert all(r.get("status") in {None, "draft_for_expert_review"} for r in refs)


@pytest.mark.parametrize("a,b,required", [
    ("IfcDoor", "IfcBeam", {"opening_relationship"}),
    ("IfcStairFlight", "IfcSlab", {"stair_relationship"}),
    ("IfcWall", "IfcColumn", {"load_bearing_role", "connection_relationship"}),
])
def test_training_targets_use_pair_specific_checks_and_real_citations(a, b, required):
    issue = pair(a, b)
    record = make_training_record(issue, {"label": "intersection", "train_eligible": True, "expert_accepted": False}, "JP")
    target = json.loads(record["messages"][-1]["content"])
    assert required <= set(target["options"][0]["checks"])
    refs = retrieve(None, "p", "r", issue, [])
    validated = validate_advice(record["messages"][-1]["content"], issue, {r["id"] for r in refs})
    assert validated["requires_review"] is True
    assert record["metadata"]["expert_accepted"] is False
    assert record["metadata"]["design_label"] is None


def test_type_aware_targets_are_not_paraphrases_of_one_generic_response():
    rows = [make_training_record(pair(a, b), {"label": "intersection", "train_eligible": True}, "JP") for a, b in [("IfcDoor", "IfcBeam"), ("IfcStairFlight", "IfcSlab"), ("IfcWall", "IfcColumn")]]
    targets = [json.loads(r["messages"][-1]["content"]) for r in rows]
    assert len({t["options"][0]["rationale"] for t in targets}) == 3
    assert len({tuple(t["options"][0]["checks"]) for t in targets}) == 3
