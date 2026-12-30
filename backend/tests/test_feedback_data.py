import copy
import hashlib
import json

import pytest

from backend.research.label_arch_str import make_training_record


def record(family="JP", distance=.025, a="IfcDoor", b="IfcBeam"):
    issue = {"id": family + str(distance), "kind": "intersection", "a": {"source_id": "a" * 32, "guid": "a", "ifc_type": a}, "b": {"source_id": "b" * 32, "guid": "b", "ifc_type": b}, "distance_m": distance, "measure_kind": "kernel_protrusion_or_pierce"}
    row = make_training_record(issue, {"label": "intersection", "train_eligible": True}, family)
    row["metadata"]["source_sha256"] = (["a" * 64, "b" * 64] if family == "JP" else ["c" * 64, "d" * 64])
    return row


def test_audit_checks_project_sources_and_full_prompt_leakage():
    from backend.research.feedback_data import audit_records
    train, val = record(), record("Snowdon", .05)
    result = audit_records([train], [val])
    assert result["train"]["unique_prompts"] == 1
    assert result["source_overlap"] == []
    leaked = copy.deepcopy(val)
    leaked["metadata"]["source_sha256"] = train["metadata"]["source_sha256"]
    with pytest.raises(ValueError, match="source"):
        audit_records([train], [leaked])
    leaked = copy.deepcopy(val)
    leaked["messages"] = train["messages"]
    with pytest.raises(ValueError, match="prompt"):
        audit_records([train], [leaked])


def test_audit_counts_real_unique_targets_not_citation_variants():
    from backend.research.feedback_data import audit_records
    a, b = record(distance=.01), record(distance=.03)
    target = json.loads(b["messages"][-1]["content"])
    target["citations"] = ["other-valid-source-for-this-audit"]
    b["messages"][-1]["content"] = json.dumps(target)
    result = audit_records([a, b], [record("Snowdon", .06)])
    assert result["train"]["response_patterns"] == 1
    assert result["train"]["examples"] == 2


def test_existing_output_is_preserved_before_any_mesh_or_input_read(tmp_path):
    from backend.research.feedback_data import build_dataset
    destination = tmp_path / "keep"
    destination.mkdir()
    keep = destination / "keep.json"
    keep.write_bytes(b"original")
    with pytest.raises(FileExistsError):
        build_dataset(tmp_path / "missing-parent", destination)
    assert keep.read_bytes() == b"original"


def test_full_feedback_dataset_purpose_still_requires_provenance_and_split(tmp_path):
    from backend.research.pilot import load_sft_cases
    from test_sft_dataset import dataset
    path, _row = dataset(tmp_path)
    manifest_path = path.with_name("dataset.json")
    manifest = json.loads(manifest_path.read_text())
    manifest["purpose"] = "assistant_feedback_sft_experiment"
    manifest_path.write_text(json.dumps(manifest))
    assert len(load_sft_cases(path)) == 1
    manifest["expert_accepted"] = True
    manifest_path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        load_sft_cases(path)
