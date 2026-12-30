import hashlib
import json
import sys

import pytest
from fastapi import HTTPException

from app.ai import AiConfig, AiService, MODEL


def files(tmp_path):
    directory = tmp_path / "adapter"
    directory.mkdir()
    (directory / "adapter_model.safetensors").write_bytes(b"fixture weights; native tensor loading is tested separately")
    (directory / "adapter_config.json").write_text(json.dumps({"peft_type": "LORA", "task_type": "CAUSAL_LM", "r": 4, "target_modules": ["q_proj", "v_proj"], "bias": "none", "modules_to_save": None, "base_model_name_or_path": MODEL["model_id"]}), encoding="utf-8")
    return directory


def test_adapter_configuration_pins_both_files_and_base_without_touching_it(tmp_path):
    from app.ai_adapter import adapter_settings, verify_adapter
    directory = files(tmp_path)
    base = tmp_path / "base"
    base.mkdir()
    (base / "keep").write_bytes(b"original")
    settings = adapter_settings(directory, MODEL, base)
    assert set(settings["files"]) == {"adapter_model.safetensors", "adapter_config.json"}
    assert settings["base_revision"] == "1cfa9a7208912126459214e8b04321603b3df60c"
    verify_adapter(settings, MODEL, base)
    (directory / "adapter_model.safetensors").write_bytes(b"changed")
    with pytest.raises(ValueError, match="ai_adapter_hash_mismatch"):
        verify_adapter(settings, MODEL, base)
    assert (base / "keep").read_bytes() == b"original"


def test_local_training_relative_base_path_resolves_to_the_same_pinned_base(tmp_path, monkeypatch):
    from app.ai_adapter import adapter_settings
    directory = files(tmp_path)
    base = tmp_path / "base"
    base.mkdir()
    config = directory / "adapter_config.json"
    data = json.loads(config.read_text())
    data["base_model_name_or_path"] = "base"
    config.write_text(json.dumps(data))
    monkeypatch.chdir(tmp_path)
    assert adapter_settings(directory, MODEL, base)["base_revision"] == MODEL["revision"]


def test_adapter_verification_survives_worker_starting_from_a_different_directory(tmp_path, monkeypatch):
    from app.ai_adapter import adapter_settings, verify_adapter
    directory = files(tmp_path)
    base = tmp_path / "data" / "models" / "base"
    base.mkdir(parents=True)
    config = directory / "adapter_config.json"
    data = json.loads(config.read_text())
    data["base_model_name_or_path"] = "data/models/base"
    config.write_text(json.dumps(data))
    monkeypatch.chdir(tmp_path)
    settings = adapter_settings(directory, MODEL, base)
    monkeypatch.chdir(directory)
    verify_adapter(settings, MODEL, base)


@pytest.mark.parametrize("change", ["base_revision", "files", "binary", "task", "modules_to_save", "path", "peft_version"])
def test_adapter_rejects_unsafe_or_mismatched_configuration(tmp_path, change):
    from app.ai_adapter import adapter_settings, verify_adapter
    directory = files(tmp_path)
    base = tmp_path / "base"
    base.mkdir()
    settings = adapter_settings(directory, MODEL, base)
    if change == "base_revision":
        settings["base_revision"] = "0" * 40
    if change == "files":
        settings["files"].pop("adapter_config.json")
    if change == "binary":
        (directory / "adapter_model.bin").write_bytes(b"unverified pickle")
    if change == "path":
        settings["directory"] = str(base)
    if change == "peft_version":
        settings["peft_version"] = "unapproved"
    if change in {"task", "modules_to_save"}:
        config = directory / "adapter_config.json"
        data = json.loads(config.read_text())
        data.update({"task_type": "SEQ_CLS"} if change == "task" else {"modules_to_save": ["lm_head"]})
        config.write_text(json.dumps(data))
        settings["files"][config.name] = hashlib.sha256(config.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="ai_adapter_"):
        verify_adapter(settings, MODEL, base)


def test_old_ai_configuration_stays_base_and_worker_cannot_claim_an_adapter():
    service = object.__new__(AiService)
    service.config = AiConfig(python="python.exe", model_directory="model")
    model = service.model_provenance({})
    assert model["fine_tuned"] is False and model["adapter"] is None
    with pytest.raises(HTTPException) as error:
        service.model_provenance({"model": {"fine_tuned": True}})
    assert error.value.detail == "ai_unavailable"


def test_adapter_provenance_requires_worker_verification_and_applies_only_to_pair_advice(tmp_path):
    from app.ai_adapter import adapter_settings
    base = tmp_path / "base"
    base.mkdir()
    settings = adapter_settings(files(tmp_path), MODEL, base)
    service = object.__new__(AiService)
    service.config = AiConfig(python="python.exe", model_directory=str(base), adapter=settings)
    assert service.model_provenance({})["fine_tuned"] is False
    with pytest.raises(HTTPException):
        service.model_provenance({}, use_adapter=True)
    expected = {"id": MODEL["model_id"], "revision": MODEL["revision"], "quantization": "NF4", "fine_tuned": True, "adapter": {"name": "adapter", "files": settings["files"], "scope": "pair_feedback_pilot"}, "file_hashes": MODEL["files"]}
    result = {"model": expected, "metrics": {"adapter_verified": True}}
    assert service.model_provenance(result, use_adapter=True) == expected
    result["model"]["adapter"]["files"] = {"adapter_model.safetensors": "0" * 64}
    with pytest.raises(HTTPException):
        service.model_provenance(result, use_adapter=True)


@pytest.mark.parametrize("with_adapter", [False, True])
def test_configuration_keeps_legacy_base_payload_and_only_opts_current_workspace_into_adapter(tmp_path, monkeypatch, with_adapter):
    from app.__main__ import main
    from app import ai, settings
    base = tmp_path / "base"
    base.mkdir()
    (base / "config.json").write_bytes(b"pinned fixture")
    manifest = {**MODEL, "files": {"config.json": hashlib.sha256(b"pinned fixture").hexdigest()}}
    monkeypatch.setattr(ai, "MODEL", manifest)
    directory = tmp_path / "current"
    installed = tmp_path / "localappdata" / "com.noodt.bim-insight" / "inspections"
    monkeypatch.setenv("BIM_DATA_DIR", str(directory))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "localappdata"))
    args = ["bim", "--configure-ai", "--ai-python", sys.executable, "--ai-model", str(base)]
    if with_adapter:
        adapter_directory=files(tmp_path)
        from app.ai_adapter import RELEASE_POLICY
        monkeypatch.setitem(RELEASE_POLICY,'pair_adapter_files',[{name:hashlib.sha256((adapter_directory/name).read_bytes()).hexdigest() for name in ('adapter_config.json','adapter_model.safetensors')}])
        args += ["--ai-adapter", str(adapter_directory)]
    monkeypatch.setattr(sys, "argv", args)
    written = []
    monkeypatch.setattr(settings, "save_settings", lambda path, component, value: written.append((path, component, value)))
    main()
    assert [row[0] for row in written] == ([directory] if with_adapter else [directory, installed])
    assert written[0][1] == "ai"
    if with_adapter:
        assert written[0][2]["adapter"]["base_revision"] == MODEL["revision"]
    else:
        assert set(written[0][2]) == {"python", "model_directory"}
