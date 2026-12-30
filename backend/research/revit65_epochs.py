"""Complete Revit feedback epochs and hash-bound, resumable LoRA checkpoints."""
import hashlib
import json
import math
from pathlib import Path
import random
import re
import time
from uuid import uuid4


def require(condition,message):
    if not condition:raise ValueError(message)


def epoch_schedule(rows,config):
    require(config.get('mode')=='corpus','An explicit corpus configuration is required')
    count=len(rows);accum=config['gradient_accumulation_steps'];epochs=config['epochs']
    require(count>0 and config['train_examples']==count and type(epochs) is int and 1<=epochs<=3,'The full training set is required')
    require(config['max_optimizer_updates']==epochs*math.ceil(count/accum),'Update budget must cover exactly all epochs')
    ids=[row['metadata']['case_id'] for row in rows]
    require(len(ids)==len(set(ids)),'Duplicate training case')
    schedule=[]
    for epoch in range(1,epochs+1):
        order=list(rows);random.Random(config['seed']+epoch).shuffle(order)
        for start in range(0,count,accum):
            schedule.append({'epoch':epoch,'window':order[start:start+accum],'epoch_end':start+accum>=count})
    return schedule


def save_checkpoint(directory,state,binding):
    import torch
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    step=state.get('completed_steps')
    require(type(step) is int and step>0,'Invalid completed step count')
    path=directory/f'step-{step:06d}-{uuid4().hex}.pt'
    require(not path.exists(),'Checkpoint versions cannot be overwritten')
    temporary=directory/(uuid4().hex+'.tmp')
    try:
        torch.save(state,temporary)
        require(0<temporary.stat().st_size<=64*1024**2,'Checkpoint exceeds the bounded LoRA state limit')
        temporary.replace(path)
    finally:
        if temporary.exists():temporary.unlink()
    with path.open('rb') as handle:digest=hashlib.file_digest(handle,'sha256').hexdigest()
    manifest={'schema':'bim_insight_revit65_checkpoint_v2','state_file':path.name,'state_sha256':digest,
              'completed_steps':step,'binding':binding}
    pointer=directory/'latest.json';temporary=directory/(uuid4().hex+'.tmp')
    temporary.write_text(json.dumps(manifest,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    temporary.replace(pointer)
    return pointer


def load_checkpoint(pointer,binding):
    import torch
    pointer=Path(pointer).resolve()
    require(pointer.stat().st_size<=1024**2,'Checkpoint manifest is too large')
    manifest=json.loads(pointer.read_text('utf-8'))
    schema=manifest.get('schema')
    require(schema in ('bim_insight_revit65_checkpoint_v1','bim_insight_revit65_checkpoint_v2') and manifest.get('binding')==binding,'Checkpoint config/dataset binding mismatch')
    name=manifest.get('state_file');step=manifest.get('completed_steps')
    require(type(step) is int and step>0 and isinstance(name,str),'Invalid checkpoint filename')
    require(name==f'step-{step:06d}.pt' if schema.endswith('_v1') else
            bool(re.fullmatch(rf'step-{step:06d}-[a-f0-9]{{32}}\.pt',name)),'Invalid checkpoint filename')
    path=(pointer.parent/name).resolve(strict=True)
    require(path.parent==pointer.parent and 0<path.stat().st_size<=64*1024**2,'Invalid checkpoint target')
    with path.open('rb') as handle:
        require(hashlib.file_digest(handle,'sha256').hexdigest()==manifest['state_sha256'],'Checkpoint fingerprint mismatch')
        handle.seek(0);state=torch.load(handle,map_location='cpu',weights_only=True)
    require(isinstance(state,dict) and state.get('completed_steps')==step,'Invalid checkpoint state')
    return state


def selected_exposure(processed,step,case_ids):
    require(type(step) is int and 0<step<=len(processed),'Invalid selected optimizer step')
    seen=[case for window in processed[:step] for case in window]
    require(set(seen)<=set(case_ids),'Selected checkpoint contains unknown cases')
    return {'optimizer_steps':step,'examples':len(seen),'unique_examples':len(set(seen)),
            'all_training_cases_seen':set(seen)==set(case_ids)}


def select_regression(tokenizer,rows,config):
    """Round-robin statuses and buildings; never select by the candidate's answer quality."""
    from backend.research.revit65_train import select_examples
    fitted,encoded,report=select_examples(tokenizer,rows,limit=len(rows),context_length=config['context_length'])
    buckets={}
    for row in fitted:
        status=row['evidence']['criteria'][0]['status'];group=row['metadata']['group_id']
        buckets.setdefault(status,{}).setdefault(group,[]).append(row)
    for groups in buckets.values():
        for values in groups.values():values.sort(key=lambda row:hashlib.sha256((str(config['seed'])+row['metadata']['case_id']).encode()).hexdigest())
    chosen=[];round_index=0
    while buckets and len(chosen)<config['test_examples']:
        for status in sorted(list(buckets)):
            groups=buckets[status];keys=sorted(groups);group=keys[round_index%len(keys)]
            chosen.append(groups[group].pop(0))
            if not groups[group]:del groups[group]
            if not groups:del buckets[status]
            if len(chosen)==config['test_examples']:break
        round_index+=1
    ids={row['metadata']['case_id'] for row in chosen}
    categories={status:sum(row['evidence']['criteria'][0]['status']==status for row in chosen) for status in sorted({row['evidence']['criteria'][0]['status'] for row in chosen})}
    return chosen,{key:value for key,value in encoded.items() if key in ids},{**report,
        'sampling':'deterministic_status_and_building_round_robin_for_fixed_regression',
        'selected_examples':len(chosen),'selected_case_ids':[row['metadata']['case_id'] for row in chosen],
        'selected_group_ids':sorted({row['metadata']['group_id'] for row in chosen}),'category_counts':categories,
        'excluded_case_ids':{'over_context':report['excluded_case_ids']['over_context'],
                             'bounded_sample':[row['metadata']['case_id'] for row in rows if row['metadata']['case_id'] not in ids and row['metadata']['case_id'] not in report['excluded_case_ids']['over_context']]}}


def fit_epochs(model,rows,encoded,config,evaluate,checkpoint_dir,binding,*,resume_from=None,on_progress=None):
    import torch
    from peft import get_peft_model_state_dict,set_peft_model_state_dict
    from backend.research.revit65_train import completion_loss
    schedule=epoch_schedule(rows,config)
    def snapshot():return {k:v.detach().cpu().clone() for k,v in get_peft_model_state_dict(model).items()}
    initial=snapshot();parameters=[p for p in model.parameters() if p.requires_grad]
    require(bool(parameters),'No trainable LoRA parameters')
    optimizer=torch.optim.AdamW(parameters,lr=config['learning_rate'])
    scaler=torch.amp.GradScaler('cuda',enabled=config['device']=='cuda',init_scale=128.)
    losses=[];processed=[];history=[];skipped=0;completed=0;best_score=math.inf;best_state=None;best_step=None
    if resume_from:
        state=load_checkpoint(resume_from,binding);completed=state['completed_steps']
        require(0<completed<=len(schedule),'Checkpoint exceeds the declared training schedule')
        require(state['processed']==[[row['metadata']['case_id'] for row in step['window']] for step in schedule[:completed]],'Checkpoint sample coverage mismatch')
        for key in ('current','initial'):
            require(state[key].keys()==initial.keys() and all(v.shape==initial[k].shape and v.dtype==initial[k].dtype and bool(torch.isfinite(v).all()) for k,v in state[key].items()),'Checkpoint LoRA tensors do not match the model')
        set_peft_model_state_dict(model,state['current']);initial=state['initial']
        optimizer.load_state_dict(state['optimizer']);scaler.load_state_dict(state['scaler'])
        losses,processed,history,skipped=state['losses'],state['processed'],state['history'],state['skipped']
        require(len(losses)==completed and all(math.isfinite(value) for value in losses),'Checkpoint loss history mismatch')
        best_score,best_state,best_step=state['best_score'],state['best_state'],state['best_step']
        torch.set_rng_state(state['torch_rng'])
        if config['device']=='cuda':torch.cuda.set_rng_state_all(state['cuda_rng'])
    resumed_steps=completed;updates=[];checkpoint=None
    hook=optimizer.register_step_post_hook(lambda *_:updates.append(1))
    started=time.perf_counter()
    try:
        for index in range(completed,len(schedule)):
            step=schedule[index];window=step['window']
            for attempt in range(3):
                model.train();previous=len(updates);values=[];optimizer.zero_grad(set_to_none=True)
                for row in window:
                    loss=completion_loss(model,encoded[row['metadata']['case_id']])
                    require(bool(torch.isfinite(loss)),'Non-finite training loss')
                    values.append(float(loss.detach()));scaler.scale(loss/len(window)).backward()
                scaler.unscale_(optimizer);norm=torch.nn.utils.clip_grad_norm_(parameters,1.)
                if config['device']=='cpu':require(bool(torch.isfinite(norm)),'Non-finite LoRA gradients')
                scaler.step(optimizer);scaler.update()
                if len(updates)==previous+1:
                    losses.append(sum(values)/len(values));processed.append([row['metadata']['case_id'] for row in window]);break
                skipped+=1
            else:raise RuntimeError('Optimizer skipped the same batch three times')
            completed=index+1
            if completed%config['validation_interval']==0 or step['epoch_end']:
                measured=evaluate();score=measured['token_loss']
                require(math.isfinite(score) and score>=0,'Non-finite validation loss')
                selected=score<best_score
                if selected:best_score,best_state,best_step=score,snapshot(),completed
                history.append({'optimizer_step':completed,'epoch':step['epoch'],'validation':measured,'selected':selected})
            if completed%config.get('checkpoint_interval',25)==0 or step['epoch_end']:
                checkpoint=save_checkpoint(checkpoint_dir,{'completed_steps':completed,'current':snapshot(),'initial':initial,
                    'optimizer':optimizer.state_dict(),'scaler':scaler.state_dict(),'losses':losses,'processed':processed,
                    'history':history,'skipped':skipped,'best_score':best_score,'best_state':best_state,'best_step':best_step,
                    'torch_rng':torch.get_rng_state(),'cuda_rng':torch.cuda.get_rng_state_all() if config['device']=='cuda' else []},binding)
            if on_progress:on_progress({'epoch':step['epoch'],'optimizer_steps':completed,'target_steps':len(schedule),'loss':losses[-1],'checkpoint':str(checkpoint) if checkpoint else None})
    finally:hook.remove()
    require(completed==len(schedule) and best_state is not None,'Complete epochs and a selected validation checkpoint are required')
    set_peft_model_state_dict(model,best_state)
    actual=snapshot();require(actual.keys()==best_state.keys() and all(torch.equal(v,best_state[k]) for k,v in actual.items()),'Selected checkpoint restore mismatch')
    changed=any(not torch.equal(initial[k],actual[k]) for k in initial)
    require(changed and all(bool(torch.isfinite(v).all()) for v in actual.values()),'Adapter unchanged or non-finite')
    coverage=[]
    for epoch in range(1,config['epochs']+1):
        ids=[case for index,step in enumerate(schedule) if step['epoch']==epoch for case in processed[index]]
        coverage.append({'epoch':epoch,'examples':len(ids),'unique_examples':len(set(ids)),'case_ids':ids,'complete':len(ids)==len(rows) and len(set(ids))==len(rows)})
    require(all(row['complete'] for row in coverage),'A corpus epoch omitted or repeated a case')
    return {'optimizer_steps':completed,'optimizer_steps_this_run':len(updates),'resumed_optimizer_steps':resumed_steps,
        'amp_skipped_attempts':skipped,'losses':losses,'processed_case_ids_per_update':processed,'validation_history':history,
        'selected_optimizer_step':best_step,'epoch_coverage':coverage,'full_corpus_trained':True,
        'selected_training_exposure':selected_exposure(processed,best_step,[row['metadata']['case_id'] for row in rows]),'adapter_changed':changed,
        'checkpoint':str(checkpoint) if checkpoint else str(resume_from),'train_seconds':time.perf_counter()-started},best_state
