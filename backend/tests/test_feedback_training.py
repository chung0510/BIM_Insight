import copy
import json
from pathlib import Path
import subprocess
import sys

import pytest


def config():
    manifest = json.loads((Path(__file__).parents[1] / "app/qwen-model.json").read_text())
    return {"model_id": manifest["model_id"], "revision": manifest["revision"], "model_directory": "local-model", "weight_files": {k:v for k,v in manifest["files"].items() if k.endswith(".safetensors")}, "epochs": 2, "gradient_accumulation_steps": 2, "context_length": 1024, "lora_rank": 4, "keep_frozen_fp16": True, "learning_rate": .0001, "seed": 42, "patience": 1, "min_delta": .001, "max_optimizer_updates": 400, "wall_time_seconds": 1800}


def test_epoch_windows_keep_the_final_short_batch_and_do_not_drop_examples():
    from backend.research.feedback_train import windows
    assert list(windows(list(range(5)), 2)) == [[0, 1], [2, 3], [4]]
    assert list(windows([0], 4)) == [[0]]
    with pytest.raises(ValueError):
        list(windows([0], 0))


def test_validation_loss_is_token_weighted_with_equal_weight_for_present_classes():
    from backend.research.feedback_train import validation_summary
    rows = [{"label":"intersection","tokens":2,"loss":1.0},{"label":"intersection","tokens":6,"loss":3.0},{"label":"no_clash","tokens":10,"loss":.5}]
    result = validation_summary(rows)
    assert result["token_loss"] == pytest.approx(25 / 18)
    assert result["macro_loss"] == pytest.approx(1.5)
    assert result["by_label"]["intersection"]["loss"] == 2.5
    assert result["by_label"]["intersection"]["examples"] == 2
    assert result["missing_labels"] == ["insufficient_data"]
    for bad in [{"label":"no_clash","tokens":0,"loss":1.}, {"label":"no_clash","tokens":2,"loss":float('nan')}]:
        with pytest.raises(ValueError):
            validation_summary([bad])


def test_epoch_selection_keeps_the_best_checkpoint_and_stops_after_regression():
    from backend.research.feedback_train import fit_epochs
    plan = {**config(), "epochs": 4}
    values = iter([4., 2., 2.6, 1.8, 1.])
    steps, saved = [], []
    def train(epoch):
        steps.append(epoch)
        return {"optimizer_updates": 2}
    def evaluate():
        return {"macro_loss": next(values)}
    def save(epoch):
        saved.append(epoch)
        return f"epoch-{epoch}"
    result = fit_epochs(plan, train, evaluate, save)
    assert steps == saved == [1, 2]
    assert result["best_epoch"] == 1 and result["best_checkpoint"] == "epoch-1"
    assert result["best_validation"]["macro_loss"] == 2.
    assert result["baseline_validation"]["macro_loss"] == 4.
    assert result["stopped_early"] is True


def test_training_plan_is_bounded_and_cannot_silently_train_fewer_samples():
    from backend.research.feedback_train import validate_training_plan
    assert validate_training_plan(config(), 97, 54) == 98
    for change in [{"epochs":6},{"gradient_accumulation_steps":5},{"max_optimizer_updates":50},{"learning_rate":float('nan')},{"keep_frozen_fp16":False},{"revision":"0"*40}]:
        with pytest.raises(ValueError):
            validate_training_plan({**config(), **change}, 97, 54)
    with pytest.raises(ValueError):
        validate_training_plan(config(), 0, 54)


def test_full_training_rejects_project_or_prompt_overlap_before_loading_gpu():
    from backend.research.feedback_train import validate_splits
    a = {"messages":[{"role":"system","content":"rules"},{"role":"user","content":"train"},{"role":"assistant","content":"answer"}], "metadata":{"project_family":"JP","source_sha256":["a","b"]}}
    b = {"messages":[{"role":"system","content":"rules"},{"role":"user","content":"val"},{"role":"assistant","content":"answer"}], "metadata":{"project_family":"Snowdon","source_sha256":["c","d"]}}
    validate_splits([a],[b])
    leaked = copy.deepcopy(b)
    leaked["metadata"]["source_sha256"] = ["a","d"]
    with pytest.raises(ValueError, match="source"):
        validate_splits([a],[leaked])
    leaked = copy.deepcopy(b)
    leaked["messages"] = a["messages"]
    with pytest.raises(ValueError, match="prompt"):
        validate_splits([a],[leaked])


def test_full_training_cli_rejects_report_overwriting_config_before_any_model_io(tmp_path):
    path = tmp_path / "config.json"
    path.write_bytes(b'{"preserve":true}')
    result = subprocess.run([sys.executable,"-m","backend.research.feedback_train","--config",str(path),"--dataset",str(tmp_path/'missing.jsonl'),"--output",str(path),"--adapter-dir",str(tmp_path/'adapter')],cwd=Path(__file__).resolve().parents[2],capture_output=True,timeout=20)
    assert result.returncode == 2
    assert b"overwrite" in result.stderr.lower()
    assert path.read_bytes() == b'{"preserve":true}'
    assert not (tmp_path/'adapter').exists()
