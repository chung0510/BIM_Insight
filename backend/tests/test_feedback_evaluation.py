import copy
import json

from test_feedback_policy import pair
from backend.research.label_arch_str import make_training_record


def example(kind="intersection", label="intersection"):
    issue = pair("IfcDoor", "IfcBeam", kind)
    row = make_training_record(issue, {"label":label,"train_eligible":True}, "Snowdon_development_only")
    return issue, row


def test_schema_valid_feedback_can_still_miss_the_case_specific_checklist():
    from backend.research.feedback_evaluate import score_response
    issue, row = example()
    target = row["messages"][-1]["content"]
    good = score_response(target, row, issue)
    assert good["valid"] and good["checklist_task_pass"]
    data = json.loads(target)
    data["options"][0]["checks"].remove("opening_relationship")
    result = score_response(json.dumps(data), row, issue)
    assert result["valid"] is True
    assert result["domain_checks_complete"] is False
    assert result["checklist_task_pass"] is False


def test_invented_sources_and_unsafe_opening_targets_are_not_scored_as_success():
    from backend.research.feedback_evaluate import score_response
    issue, row = example()
    original = json.loads(row["messages"][-1]["content"])
    for mutation, reason in [("source", "citations"), ("opening", "opening_target")]:
        data = copy.deepcopy(original)
        if mutation == "source":
            data["citations"] = ["fabricated"]
        else:
            data["options"][0].update(action="coordinate_opening", target="pair")
        result = score_response(json.dumps(data), row, issue)
        assert result["valid"] is False and result["reason"] == reason


def test_uncertain_geometry_requires_an_explicit_geometry_check():
    from backend.research.feedback_evaluate import score_response
    issue, row = example("surface_review", "insufficient_data")
    data = json.loads(row["messages"][-1]["content"])
    assert score_response(json.dumps(data), row, issue)["checklist_task_pass"]
    data["options"][0]["checks"].remove("complete_geometry")
    data["missing_data"].remove("complete_geometry")
    assert not score_response(json.dumps(data), row, issue)["missing_geometry_handled"]


def test_development_gate_refuses_schema_regression_and_does_not_claim_expert_accuracy():
    from backend.research.feedback_evaluate import development_gate
    baseline = {"total":54, "valid":54, "checklist_task_pass":20, "uncertain_total":2, "uncertain_handled":2}
    assert development_gate(baseline, {**baseline, "checklist_task_pass":40})["passed"]
    assert not development_gate(baseline, {**baseline, "valid":53, "checklist_task_pass":40})["passed"]
    assert not development_gate(baseline, {**baseline, "checklist_task_pass":19})["passed"]
    assert not development_gate(baseline, {**baseline, "uncertain_handled":1})["passed"]
    result = development_gate(baseline, baseline)
    assert result["expert_accuracy"] == "not_evaluated" and result["independent_test"] is False
