import copy
import hashlib
import json
from pathlib import Path

import pytest

from backend.research.revit65_epochs import epoch_schedule, save_checkpoint, load_checkpoint
from test_revit65_training import config


def rows(count=5):
    return [{'metadata':{'case_id':str(i),'group_id':'building-'+str(i%2)}} for i in range(count)]


def test_each_epoch_visits_every_case_once_including_partial_accumulation():
    items=rows();cfg=config(mode='corpus',epochs=2,gradient_accumulation_steps=2,max_optimizer_updates=6,train_examples=5)
    schedule=epoch_schedule(items,cfg)
    assert len(schedule)==6
    for epoch in (1,2):
        selected=[row['metadata']['case_id'] for step in schedule if step['epoch']==epoch for row in step['window']]
        assert sorted(selected)==['0','1','2','3','4']
        assert len(selected)==len(set(selected))
    assert [len(s['window']) for s in schedule]==[2,2,1,2,2,1]
    assert schedule==epoch_schedule(items,cfg)


def test_corpus_refuses_a_configuration_that_would_only_train_a_subset():
    with pytest.raises(ValueError):epoch_schedule(rows(),config(mode='corpus',epochs=1,max_optimizer_updates=4,train_examples=5))
    with pytest.raises(ValueError):epoch_schedule(rows(),config(mode='corpus',epochs=1,max_optimizer_updates=5,train_examples=4))


def test_corpus_config_supports_a_complete_pass_without_loosening_pilot_limits():
    from backend.research.revit65_train import validate_config
    validate_config(config(mode='corpus',epochs=1,checkpoint_interval=25,max_optimizer_updates=355,train_examples=355,validation_examples=117,test_examples=12,context_length=3072))
    with pytest.raises(ValueError):validate_config(config(max_optimizer_updates=355))


def test_full_corpus_selection_refuses_silent_oversize_or_sample_exclusion():
    from backend.research.revit65_train import select_examples
    from test_revit65_training import LengthTokenizer
    items=[{'metadata':{'case_id':str(i),'group_id':'building'},'messages':[{'role':'system','content':'rules'},{'role':'user','content':'x'*i},{'role':'assistant','content':'{}'}]} for i in (1,10)]
    with pytest.raises(ValueError):select_examples(LengthTokenizer(),items,limit=2,context_length=8,require_complete=True)
    with pytest.raises(ValueError):select_examples(LengthTokenizer(),items,limit=1,context_length=20,require_complete=True)


def test_checkpoint_hash_and_dataset_binding_fail_before_tensor_loading(tmp_path,monkeypatch):
    torch=pytest.importorskip('torch')
    binding={'config_sha256':'a'*64,'readiness_sha256':'b'*64,'case_ids':['0','1']}
    pointer=save_checkpoint(tmp_path,{'completed_steps':1,'tensor':torch.tensor([1.0])},binding)
    assert load_checkpoint(pointer,binding)['completed_steps']==1
    wrong={**binding,'readiness_sha256':'c'*64}
    monkeypatch.setattr(torch,'load',lambda *args,**kwargs:pytest.fail('untrusted checkpoint reached tensor loading'))
    with pytest.raises(ValueError):load_checkpoint(pointer,wrong)
    manifest=json.loads(pointer.read_text('utf-8'))
    (tmp_path/manifest['state_file']).write_bytes(b'tampered')
    with pytest.raises(ValueError):load_checkpoint(pointer,binding)


def test_unpublished_checkpoint_does_not_block_recovery_in_the_same_directory(tmp_path):
    torch=pytest.importorskip('torch')
    binding={'config_sha256':'a'*64,'readiness_sha256':'b'*64,'case_ids':['0','1']}
    pointer=save_checkpoint(tmp_path,{'completed_steps':1,'tensor':torch.tensor([1.])},binding)
    previous_pointer=pointer.read_bytes()
    save_checkpoint(tmp_path,{'completed_steps':2,'tensor':torch.tensor([2.])},binding)
    orphan=tmp_path/json.loads(pointer.read_text())['state_file']
    original_bytes=orphan.read_bytes()
    # Crash after publishing the next state file, before publishing latest.json.
    pointer.write_bytes(previous_pointer)
    assert load_checkpoint(pointer,binding)['completed_steps']==1
    recovered=save_checkpoint(tmp_path,{'completed_steps':2,'tensor':torch.tensor([3.])},binding)
    assert load_checkpoint(recovered,binding)['tensor'].item()==3.
    assert orphan.read_bytes()==original_bytes
    assert json.loads(recovered.read_text())['state_file']!=orphan.name


def test_selected_checkpoint_exposure_is_distinct_from_complete_run_coverage():
    from backend.research.revit65_epochs import selected_exposure
    processed=[['a','b'],['c'],['b','c'],['a']]
    partial=selected_exposure(processed,1,['a','b','c'])
    assert partial['all_training_cases_seen'] is False and partial['unique_examples']==2
    complete=selected_exposure(processed,3,['a','b','c'])
    assert complete['all_training_cases_seen'] is True and complete['examples']==5


def test_resumed_tiny_qwen_matches_uninterrupted_complete_epochs(tmp_path):
    torch=pytest.importorskip('torch')
    from transformers import Qwen3Config,Qwen3ForCausalLM
    from peft import LoraConfig,get_peft_model
    from backend.research.revit65_train import completion_loss
    from backend.research.revit65_epochs import fit_epochs
    def make_model():
        torch.manual_seed(7)
        base=Qwen3ForCausalLM(Qwen3Config(vocab_size=32,hidden_size=16,intermediate_size=24,num_hidden_layers=2,num_attention_heads=2,num_key_value_heads=1,head_dim=8))
        model=get_peft_model(base,LoraConfig(r=2,lora_alpha=4,target_modules=['q_proj','v_proj'],layers_to_transform=[1],task_type='CAUSAL_LM',lora_dropout=0.,bias='none'))
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
        assert not model.get_input_embeddings()(torch.tensor([[1]])).requires_grad
        return model
    items=rows(3);encoded={str(i):{'input_ids':[1,4+i,5,6,7],'attention_mask':[1]*5,'labels':[-100,-100,-100,6,7]} for i in range(3)}
    cfg=config(mode='corpus',epochs=2,train_examples=3,gradient_accumulation_steps=2,max_optimizer_updates=4,validation_interval=2,checkpoint_interval=1)
    binding={'config_sha256':'a'*64,'readiness_sha256':'b'*64,'case_ids':['0','1','2']}
    def evaluate(model):
        with torch.no_grad():return {'token_loss':float(completion_loss(model.eval(),encoded['0']))}
    reference=make_model()
    expected,weights=fit_epochs(reference,items,encoded,cfg,lambda:evaluate(reference),tmp_path/'reference',binding)
    interrupted=make_model()
    def stop(progress):raise RuntimeError('controlled interruption')
    with pytest.raises(RuntimeError,match='controlled interruption'):
        fit_epochs(interrupted,items,encoded,cfg,lambda:evaluate(interrupted),tmp_path/'interrupted',binding,on_progress=stop)
    resumed=make_model()
    actual,restored=fit_epochs(resumed,items,encoded,cfg,lambda:evaluate(resumed),tmp_path/'resumed',binding,resume_from=tmp_path/'interrupted/latest.json')
    assert actual['optimizer_steps']==4 and actual['resumed_optimizer_steps']==1 and actual['optimizer_steps_this_run']==3
    assert all(row['complete'] and row['examples']==3 for row in actual['epoch_coverage'])
    assert actual['processed_case_ids_per_update']==expected['processed_case_ids_per_update']
    assert actual['losses']==pytest.approx(expected['losses'],rel=1e-7)
    assert all(torch.equal(weights[key],restored[key]) for key in weights)
