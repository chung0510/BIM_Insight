import hashlib
import json

import pytest


def dataset(tmp_path):
    row = {"messages": [{"role": "system", "content": "Rules"}, {"role": "user", "content": "Evidence"}, {"role": "assistant", "content": '{"requires_review":true}'}], "metadata": {"case_id": "case", "origin": "assistant_rule_geometry_verified", "train_eligible": True, "expert_accepted": False, "design_label": None, "geometry_label": "intersection", "project_family": "JP", "source_sha256": ["a" * 64, "b" * 64]}}
    path = tmp_path / "train.jsonl"
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")
    manifest = {"schema": "assistant_geometry_sft_dataset_v1", "purpose": "pilot_feedback_sft_only", "expert_accepted": False, "target_schema_validated": True, "train": {"family": "JP", "sources": [{"sha256": "a" * 64}, {"sha256": "b" * 64}]}, "development_validation": {"family": "Snowdon_development_only", "sources": [{"sha256": "c" * 64}, {"sha256": "d" * 64}]}, "files": {path.name: hashlib.sha256(path.read_bytes()).hexdigest()}}
    (tmp_path / "dataset.json").write_text(json.dumps(manifest), encoding="utf-8")
    return path, row


def test_only_fingerprinted_assistant_pilot_data_can_enter_training(tmp_path):
    from backend.research.pilot import load_sft_cases
    path, row = dataset(tmp_path)
    assert load_sft_cases(path) == [row]
    path.write_text(path.read_text(encoding="utf-8").replace("Evidence", "Edited"), encoding="utf-8")
    with pytest.raises(ValueError, match="fingerprint"):
        load_sft_cases(path)


@pytest.mark.parametrize("change", ["expert", "ineligible", "unsafe_target", "missing_manifest"])
def test_unaccepted_labels_or_missing_manifest_fail_before_loading_a_model(tmp_path, change):
    from backend.research.pilot import load_sft_cases
    path, row = dataset(tmp_path)
    if change == "expert":
        row["metadata"]["expert_accepted"] = True
    elif change == "ineligible":
        row["metadata"]["train_eligible"] = False
    elif change == "unsafe_target":
        row["messages"][-1]["content"] = '{"requires_review":false}'
    else:
        (tmp_path / "dataset.json").unlink()
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")
    if change != "missing_manifest":
        manifest_path = tmp_path / "dataset.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["files"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError):
        load_sft_cases(path)


class Tokenizer:
    eos_token_id = 9

    def apply_chat_template(self, messages, **kwargs):
        assert kwargs["enable_thinking"] is False
        assert kwargs["add_generation_prompt"] is True
        assert messages[-1]["role"] == "user"
        return [1, 2, 3]

    def encode(self, text, **kwargs):
        assert kwargs["add_special_tokens"] is False
        return [7, 8]


def test_completion_loss_mask_matches_inference_prefix_and_keeps_eos():
    from backend.research.pilot import encode_completion
    messages = [{"role": "user", "content": "Input"}, {"role": "assistant", "content": "Output"}]
    encoded = encode_completion(Tokenizer(), messages, 6)
    assert encoded["input_ids"] == [1, 2, 3, 7, 8, 9]
    assert encoded["labels"] == [-100, -100, -100, 7, 8, 9]
    assert encoded["attention_mask"] == [1] * 6
    with pytest.raises(ValueError, match="context"):
        encode_completion(Tokenizer(), messages, 5)


def test_longer_context_is_explicitly_limited_to_external_dataset_mode():
    from backend.research.pilot import validate_config
    config = {"model_id": "Qwen/Qwen3-4B", "revision": "a" * 40, "max_steps": 20, "context_length": 1024, "lora_rank": 4}
    with pytest.raises(ValueError):
        validate_config(config)
    validate_config(config, external_dataset=True)
    with pytest.raises(ValueError):
        validate_config({**config, "context_length": 2048}, external_dataset=True)


def test_validation_cannot_silently_be_used_as_training_data(tmp_path):
    from backend.research.pilot import load_sft_cases
    _, row = dataset(tmp_path)
    row["metadata"].update(project_family="Snowdon_development_only", source_sha256=["c" * 64, "d" * 64])
    path = tmp_path / "development_validation.jsonl"
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")
    manifest_path = tmp_path / "dataset.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="split"):
        load_sft_cases(path)
    assert load_sft_cases(path, validation=True) == [row]


def test_first_training_steps_cover_all_labels_deterministically():
    from backend.research.pilot import stratified_training_order
    rows = [{"metadata": {"case_id": str(i), "geometry_label": label}} for i, label in enumerate(["intersection"] * 20 + ["insufficient_data"] * 2 + ["no_clash"] * 10)]
    ordered = stratified_training_order(rows, 42)
    assert {row["metadata"]["geometry_label"] for row in ordered[:3]} == {"intersection", "insufficient_data", "no_clash"}
    assert ordered == stratified_training_order(rows, 42)
    assert len(ordered) == len(rows)
