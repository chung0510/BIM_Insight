import asyncio
import copy
import json

import pytest
from fastapi import HTTPException

from app.ai import AiService, validate_advice
from test_ai import evidence, proposal
from test_access import access_workspace


def invalid_opening():
    issue = evidence()
    issue["a"]["ifc_type"], issue["b"]["ifc_type"] = "IfcWall", "IfcColumn"
    data = proposal()
    data["options"][0].update(action="coordinate_opening", target="pair", checks=["design_intent"])
    data["missing_data"] = ["structural_approval"]
    return issue, data


def result(data):
    return {"text": json.dumps(data), "metrics": {"weights_verified": True, "input_tokens": 600, "output_tokens": 150, "elapsed_seconds": 1.0}}


class Request:
    async def is_disconnected(self):
        return False


def test_native_opening_failure_has_bounded_reason_without_exposing_model_text():
    issue, data = invalid_opening()
    with pytest.raises(HTTPException) as error:
        validate_advice(json.dumps(data), issue, {"guide:intersection:v1"})
    assert error.value.detail == "ai_output_invalid"
    assert error.value.headers == {"X-BIM-AI-Reason": "opening_target"}


def test_invalid_citation_remains_rejected_with_a_diagnostic_reason():
    data = proposal()
    data["citations"] = ["invented-reference"]
    with pytest.raises(HTTPException) as error:
        validate_advice(json.dumps(data), evidence(), {"guide:intersection:v1"})
    assert error.value.headers == {"X-BIM-AI-Reason": "citations"}


def test_checked_advice_repairs_once_and_keeps_both_attempts_visible():
    service = object.__new__(AiService)
    seen = []
    bad = proposal()
    bad["options"][0]["target"] = "pair"
    async def infer(_request, messages, **kwargs):
        seen.append(copy.deepcopy(messages))
        return result(bad if len(seen) == 1 else proposal())
    service.infer = infer
    refs = [{"id": "guide:intersection:v1", "trust": "app_guidance", "text": "Local advisory context"}]
    output, _worker, attempts = asyncio.run(service.checked_advice(Request(), evidence(), refs))
    assert output["options"][0]["action"] == "reroute"
    assert output["options"][0]["references"] == [evidence()["b"]]
    assert len(seen) == 2
    assert seen[0][1] == seen[1][1]
    assert "routing_target" in seen[1][0]["content"]
    assert attempts == {"attempts": 2, "validation_failures": ["routing_target"]}


def test_checked_advice_never_retries_more_than_once_or_returns_invalid_output():
    service = object.__new__(AiService)
    calls = []
    async def infer(*args, **kwargs):
        calls.append(1)
        return {"text": "invalid json", "metrics": {}}
    service.infer = infer
    with pytest.raises(HTTPException) as error:
        asyncio.run(service.checked_advice(Request(), evidence(), []))
    assert error.value.detail == "ai_output_invalid"
    assert len(calls) == 2
    assert error.value.headers["X-BIM-AI-Reason"] == "json"


def test_checked_advice_does_not_retry_infrastructure_failure():
    service = object.__new__(AiService)
    calls = []
    async def infer(*args, **kwargs):
        calls.append(1)
        raise HTTPException(503, "ai_out_of_memory")
    service.infer = infer
    with pytest.raises(HTTPException) as error:
        asyncio.run(service.checked_advice(Request(), evidence(), []))
    assert error.value.detail == "ai_out_of_memory"
    assert len(calls) == 1


@pytest.mark.parametrize("building,expected_adapter", [(False, False), (True, True)])
def test_pair_adapter_is_not_applied_to_untrained_mep_scope(building, expected_adapter):
    service = object.__new__(AiService)
    issue, data = evidence(), proposal()
    if building:
        issue["b"]["ifc_type"] = "IfcWall"
        data["options"][0].update(action="verify_geometry", target="pair", checks=["design_intent"])
        data["missing_data"] = ["design_intent"]
    flags = []
    async def infer(_request, _messages, *, use_adapter):
        flags.append(use_adapter)
        return result(data)
    service.infer = infer
    refs = [{"id": "guide:intersection:v1", "trust": "app_guidance", "text": "Local advisory context"}]
    asyncio.run(service.checked_advice(Request(), issue, refs))
    assert flags == [expected_adapter]


def test_checked_advice_discards_even_valid_output_after_disconnect():
    service = object.__new__(AiService)
    async def infer(*args, **kwargs):
        return result(proposal())
    service.infer = infer
    class Disconnected:
        async def is_disconnected(self):
            return True
    with pytest.raises(HTTPException) as error:
        asyncio.run(service.checked_advice(Disconnected(), evidence(), []))
    assert error.value.status_code == 499


@pytest.mark.parametrize("change,expected", [("role", 403), ("disabled", 401), ("logout", 401), ("membership", 404), ("password", 403)])
def test_advice_rechecks_authorization_after_inference_before_save(access_workspace, monkeypatch, change, expected):
    from test_access import actors, headers, project
    from test_run_conclusions import report
    client, db, directory = access_workspace
    _admin, owner, teacher, _student = actors(client)
    identifier = project(client, owner)["id"]
    assert client.post(f"/api/projects/{identifier}/members", headers=headers(owner), json={"username": teacher["user"]["username"], "access": "review"}).status_code == 200
    data = report(1)
    data.update(project_id=identifier, revision="R01")
    (directory / "clashes").mkdir(exist_ok=True)
    (directory / "clashes" / (data["id"] + ".json")).write_text(json.dumps(data), encoding="utf-8")
    db.project_runs.insert_one({"_id": data["id"], "project_id": identifier, "ready": True})
    monkeypatch.setattr(AiService, "require_runtime", lambda self: None)
    async def infer(*args, **kwargs):
        if change == "role":
            db.auth_users.update_one({"_id": teacher["user"]["id"]}, {"$set": {"role": "user"}})
        if change == "disabled":
            db.auth_users.update_one({"_id": teacher["user"]["id"]}, {"$set": {"disabled": True}})
        if change == "password":
            db.auth_users.update_one({"_id": teacher["user"]["id"]}, {"$set": {"must_change_password": True}})
        if change == "logout":
            db.auth_sessions.delete_many({"user_id": teacher["user"]["id"]})
        if change == "membership":
            db.projects.update_one({"_id": identifier}, {"$pull": {"members": {"user_id": teacher["user"]["id"]}}})
        return result(proposal())
    monkeypatch.setattr(AiService, "infer", infer)
    response = client.post(f"/api/projects/{identifier}/runs/{data['id']}/issues/{data['issues'][0]['id']}/advice", headers=headers(teacher), json={})
    assert response.status_code == expected, response.text
    assert db.project_advice.count_documents({"project_id": identifier}) == 0
