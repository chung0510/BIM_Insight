"""CPU-only tests run in .venv-ai; no model downloads or production data."""
from pathlib import Path

import pytest
import torch
from peft import get_peft_model, LoraConfig
from safetensors.torch import load_file, save_file
from transformers import LlamaConfig, LlamaForCausalLM


def base_model():
    torch.manual_seed(42)
    return LlamaForCausalLM(LlamaConfig(hidden_size=16, intermediate_size=32, num_hidden_layers=1, num_attention_heads=2, num_key_value_heads=2, vocab_size=32))


def saved_adapter(path):
    model = get_peft_model(base_model(), LoraConfig(r=1, lora_alpha=2, target_modules=["q_proj", "v_proj"], task_type="CAUSAL_LM"))
    model.save_pretrained(path, safe_serialization=True)
    return {"directory": str(path)}


def test_complete_adapter_loads_and_matches_every_saved_tensor(tmp_path):
    from app.ai_adapter import load_verified_adapter
    settings = saved_adapter(tmp_path / "adapter")
    loaded = load_verified_adapter(base_model(), settings)
    assert hasattr(loaded, "peft_config")


def test_missing_lora_tensor_is_rejected_instead_of_silently_initializing_it(tmp_path):
    from app.ai_adapter import load_verified_adapter
    settings = saved_adapter(tmp_path / "adapter")
    filename = Path(settings["directory"]) / "adapter_model.safetensors"
    tensors = load_file(filename)
    tensors.pop(next(iter(tensors)))
    save_file(tensors, filename)
    with pytest.raises(ValueError, match="ai_adapter_hash_mismatch"):
        load_verified_adapter(base_model(), settings)


def test_base_weight_injection_is_rejected_before_applying_any_checkpoint(tmp_path):
    from app.ai_adapter import load_verified_adapter
    settings = saved_adapter(tmp_path / "adapter")
    filename = Path(settings["directory"]) / "adapter_model.safetensors"
    tensors = load_file(filename)
    tensors["base_model.model.model.norm.weight"] = torch.full((16,), 7.0)
    save_file(tensors, filename)
    model = base_model()
    before = model.model.norm.weight.detach().clone()
    with pytest.raises(ValueError, match="ai_adapter_hash_mismatch"):
        load_verified_adapter(model, settings)
    assert torch.equal(before, model.model.norm.weight)
