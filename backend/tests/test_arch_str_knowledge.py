import copy
import json
import re

import pytest
from fastapi import HTTPException

from app.ai import prompt_messages, validate_advice
from app.retrieval import retrieve


def pair(kind="intersection", a="IfcDoor", b="IfcBeam"):
    return {"kind": kind, "a": {"ifc_type": a, "source_id": "a" * 32, "guid": "door"},
            "b": {"ifc_type": b, "source_id": "b" * 32, "guid": "beam"}}


class NoDocuments:
    def read_report(self, identifier):
        raise AssertionError("Unselected project documents must not be read")


def test_building_guidance_has_primary_sources_and_is_not_expert_approval():
    from app.knowledge import knowledge_bundle
    data = knowledge_bundle()
    assert {f"AS-K{n:02}" for n in range(1, 14)} <= {r["id"] for r in data["rules"]}
    assert len({r["id"] for r in data["rules"]}) == len(data["rules"])
    for rule in data["rules"]:
        assert rule["status"] == "draft_for_expert_review"
        assert rule["sources"] and all(key in data["sources"] for key in rule["sources"])
        assert rule["text"] and rule["limitations"]
    assert all(s["url"].startswith("https://") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", s["checked_on"]) for s in data["sources"].values())


def test_floor_elevations_do_not_authorize_automatic_model_translation():
    from app.knowledge import knowledge_bundle
    data = knowledge_bundle()
    rule = next(r for r in data["rules"] if r["id"] == "AS-K11")
    assert int(data["version"]) >= 2
    assert "FFL" in rule["text"] and "SSL" in rule["text"]
    assert "không tự dịch" in rule["limitations"].lower()
    assert rule["sources"] == ["storey", "placement"]


@pytest.mark.parametrize("a,b,rule", [("IfcDoor", "IfcBeam", "AS-K06"), ("IfcStairFlight", "IfcSlab", "AS-K07"), ("IfcWall", "IfcColumn", "AS-K08")])
def test_arch_str_retrieval_selects_pair_knowledge_without_routing_bias(a, b, rule):
    issue = pair(a=a, b=b)
    before = copy.deepcopy(issue)
    refs = retrieve(NoDocuments(), "project", "R01", issue, [])
    assert len(refs) <= 3
    assert refs[0]["id"] == "guide:building:intersection:v1"
    assert any(rule in ref["id"] for ref in refs)
    assert all("đổi tuyến" not in ref["text"].lower() for ref in refs)
    assert all(ref["source_urls"] for ref in refs if ref["id"].startswith("knowledge:"))
    assert issue == before


def test_surface_review_prioritizes_geometry_not_design_changes():
    refs = retrieve(NoDocuments(), "project", "R01", pair("surface_review"), [])
    assert "AS-K04" in refs[1]["id"]


def test_routing_guidance_remains_compatible():
    refs = retrieve(NoDocuments(), "project", "R01", pair(a="IfcPipeSegment"), [])
    assert refs[0]["id"] == "guide:intersection:v1"
    assert "đổi tuyến" in refs[0]["text"]


def test_ambiguous_proxy_uses_neutral_guidance_not_a_building_or_routing_assumption():
    from app.knowledge import building_pair
    issue = pair(a="IfcBuildingElementProxy")
    assert not building_pair(issue)
    refs = retrieve(NoDocuments(), "project", "R01", issue, [])
    assert refs[0]["id"] == "guide:general:intersection:v1"
    assert "đổi tuyến" not in refs[0]["text"].lower()


def test_arch_str_design_review_is_constrained_and_keeps_geometry_unchanged():
    issue = pair()
    data = {"summary": "Cần đối chiếu kiến trúc và kết cấu trước khi sửa.",
            "options": [{"action": "review_design_intent", "target": "pair", "rationale": "Đối chiếu cửa và dầm với hồ sơ đã duyệt để xác nhận ý đồ thiết kế.", "checks": ["design_intent"]}],
            "missing_data": ["design_intent"], "citations": ["guide:building:intersection:v1"], "requires_review": True}
    before = copy.deepcopy(issue)
    result = validate_advice(json.dumps(data), issue, set(data["citations"]))
    assert result["options"][0]["references"] == [issue["a"], issue["b"]]
    assert "recheck_geometry" in result["options"][0]["checks"]
    assert issue == before
    data["options"][0]["target"] = "a"
    with pytest.raises(HTTPException):
        validate_advice(json.dumps(data), issue, set(data["citations"]))


def test_prompt_distinguishes_building_coordination_from_routing():
    refs = retrieve(NoDocuments(), "project", "R01", pair(), [])
    messages = prompt_messages(pair(), refs)
    assert "review_design_intent" in messages[0]["content"]
    facts = json.loads(messages[1]["content"])["verified_facts"]
    assert facts["coordination_scope"] == "building_elements"
    assert facts["a"]["role"] != "routing"


@pytest.mark.parametrize("field,value", [("missing_data", "route_levels"), ("missing_data", "system_requirements"), ("checks", "system_requirements")])
def test_arch_str_validator_rejects_routing_only_requirements(field, value):
    data = {"summary": "Cần xác minh cặp cửa và dầm trước khi sửa.",
            "options": [{"action": "verify_geometry", "target": "pair", "rationale": "Đối chiếu hình học với hồ sơ thiết kế đã duyệt.", "checks": ["design_intent"]}],
            "missing_data": [], "citations": ["guide:building:intersection:v1"], "requires_review": True}
    if field == "checks":
        data["options"][0]["checks"].append(value)
    else:
        data[field].append(value)
    with pytest.raises(HTTPException):
        validate_advice(json.dumps(data), pair(), set(data["citations"]))


@pytest.mark.parametrize("a,b,rule", [("IfcDoor", "IfcBeam", "AS-K06"), ("IfcWall", "IfcBeam", "AS-K08")])
def test_pdf_selection_keeps_pair_specific_knowledge(a, b, rule):
    class Reports:
        def read_report(self, identifier):
            return {"id": identifier, "kind": "pdf", "status": "completed", "project_id": "project", "name": "Selected.pdf", "sha256": "a" * 64,
                    "result": {"pages": [{"page": 1, "text_preview": "Cửa tường dầm kết cấu và ý đồ thiết kế đã duyệt."}]}}
    refs = retrieve(Reports(), "project", "R01", pair(a=a, b=b), ["a" * 32])
    assert len(refs) == 3
    assert rule in refs[1]["id"]
    assert refs[2]["id"].startswith("pdf:")
