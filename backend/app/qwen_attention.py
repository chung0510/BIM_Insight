"""Keep Qwen SDPA fused on Windows builds without a native GQA kernel."""


def _attention(module, query, key, value, attention_mask, dropout=0., scaling=None,
               is_causal=None, **kwargs):
    import torch
    from transformers.integrations.sdpa_attention import repeat_kv

    if kwargs.get('output_attentions') or kwargs.get('head_mask') is not None:
        raise ValueError('Qwen SDPA cannot return attention weights or apply a head mask')
    # Native GQA dispatches to the quadratic math kernel on this Windows build.
    key = repeat_kv(key, module.num_key_value_groups)
    value = repeat_kv(value, module.num_key_value_groups)
    if attention_mask is not None and attention_mask.ndim == 4:
        attention_mask = attention_mask[:, :, :, :key.shape[-2]]
    if is_causal is None:
        is_causal = query.shape[2] > 1 and attention_mask is None and module.is_causal
    output = torch.nn.functional.scaled_dot_product_attention(
        query, key, value, attn_mask=attention_mask, dropout_p=dropout,
        scale=scaling, is_causal=is_causal)
    return output.transpose(1, 2).contiguous(), None


def compatible_sdpa():
    from transformers import AttentionInterface
    from transformers.masking_utils import AttentionMaskInterface, ALL_MASK_ATTENTION_FUNCTIONS

    name = 'bim_qwen_sdpa'
    AttentionInterface.register(name, _attention)
    AttentionMaskInterface.register(name, ALL_MASK_ATTENTION_FUNCTIONS['sdpa'])
    return name


def attention_backend():
    import torch
    return 'sdpa' if torch.backends.cuda.is_flash_attention_available() else compatible_sdpa()
