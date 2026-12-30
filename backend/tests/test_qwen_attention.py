import copy

import pytest


def test_compatible_sdpa_preserves_qwen_loss_gradients_and_causal_mask():
    torch = pytest.importorskip('torch')
    from transformers import Qwen3Config, Qwen3ForCausalLM
    from app.qwen_attention import compatible_sdpa

    torch.manual_seed(9)
    config = Qwen3Config(vocab_size=32, hidden_size=16, intermediate_size=24,
                        num_hidden_layers=2, num_attention_heads=4,
                        num_key_value_heads=1, head_dim=4)
    reference = Qwen3ForCausalLM(config).eval()
    reference.set_attn_implementation('sdpa')
    actual = copy.deepcopy(reference)
    actual.set_attn_implementation(compatible_sdpa())
    ids = torch.tensor([[1, 4, 5, 6, 7]])
    mask = torch.tensor([[1, 1, 1, 1, 0]])
    left = reference(input_ids=ids, attention_mask=mask, labels=ids)
    right = actual(input_ids=ids, attention_mask=mask, labels=ids)
    torch.testing.assert_close(left.logits, right.logits, rtol=1e-5, atol=1e-6)
    left.loss.backward()
    right.loss.backward()
    for (name, value), (_, measured) in zip(reference.named_parameters(), actual.named_parameters()):
        assert value.grad is not None, name
        torch.testing.assert_close(value.grad, measured.grad, rtol=1e-4, atol=1e-6)
    altered = ids.clone()
    altered[:, -1] = 11
    torch.testing.assert_close(actual(input_ids=altered).logits[:, :-1],
                               actual(input_ids=ids).logits[:, :-1])


def test_compatible_sdpa_preserves_cached_single_token_decode():
    torch = pytest.importorskip('torch')
    from transformers import Qwen3Config, Qwen3ForCausalLM
    from app.qwen_attention import compatible_sdpa

    config = Qwen3Config(vocab_size=32, hidden_size=16, intermediate_size=24,
                        num_hidden_layers=2, num_attention_heads=4,
                        num_key_value_heads=1, head_dim=4)
    model = Qwen3ForCausalLM(config).eval()
    model.set_attn_implementation(compatible_sdpa())
    ids = torch.tensor([[1, 4, 5, 6, 7]])
    with torch.no_grad():
        full = model(input_ids=ids).logits[:, -1]
        prefix = model(input_ids=ids[:, :-1], use_cache=True)
        cached = model(input_ids=ids[:, -1:], past_key_values=prefix.past_key_values,
                       use_cache=True).logits[:, -1]
    torch.testing.assert_close(full, cached, rtol=1e-4, atol=1e-6)
