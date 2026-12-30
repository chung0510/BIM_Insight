"""Offline, one-model comparison worker. Does not train or change app settings."""
import argparse
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
import threading
import time

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
site=ROOT/'.venv/Lib/site-packages'
if site.is_dir() and str(site) not in sys.path:sys.path.append(str(site))

import psutil
from backend.research.revit65_benchmark_v2 import VARIANTS,digest,verify_case,case_messages,score_response,retry_prompt,summarize_results,require


def file_hash(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def validate_job(config):
    require(config.get('variant') in VARIANTS and config['variant']!='rule','Unknown inference variant')
    require(config.get('phase') in ('development','primary'),'Unknown phase')
    require(config['phase']!='primary' or config.get('sealed') is True,'Primary protocol must be sealed before inference')
    require(config.get('max_input_tokens')==4096 and config.get('max_new_tokens')==1536,'Use the locked serving token budgets')
    require(config.get('seed')==42 and config.get('minimum_available_bytes')==1024**3,'Use the locked seed and memory reserve')
    for file,expected in config.get('code_hashes',{}).items():
        require(file_hash(file)==expected,'Code fingerprint changed after freezing')


def validate_model_choice(variant,manifest,adapter):
    definition=VARIANTS[variant]
    expected='Qwen/Qwen3-4B' if definition['model']=='qwen3' else 'Qwen/Qwen2.5-3B-Instruct'
    require(manifest.get('model_id')==expected,'Wrong model for comparison branch')
    if definition['adapter']:
        require(isinstance(adapter,dict) and adapter.get('scope')=='revit65_feedback_v1','Only the pinned Revit adapter is allowed')
    else:require(adapter is None,'Base/opponent branch cannot load any adapter')


def save(path,value,*,new=False):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    if new:
        with path.open('x',encoding='utf-8') as stream:json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    else:
        temporary=path.with_suffix(path.suffix+'.tmp')
        temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
        temporary.replace(path)


def run(config):
    validate_job(config)
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_DATASETS_OFFLINE='1',
        TOKENIZERS_PARALLELISM='false',HF_HUB_DISABLE_TELEMETRY='1',DO_NOT_TRACK='1')
    output=Path(config['output']).resolve()
    require(output.is_relative_to(ROOT) and not output.exists(),'Use a new workspace output directory')
    output.mkdir(parents=True)
    started=time.perf_counter()
    progress=output/'progress.json'
    def phase(name,**fields):
        row={'stage':name,'variant':config['variant'],'elapsed_seconds':time.perf_counter()-started,**fields}
        save(progress,row);print(json.dumps(row),flush=True)
    phase('verify_inputs')
    case_path=Path(config['cases'])
    require(file_hash(case_path)==config['cases_sha256'],'Case pack fingerprint changed')
    pack=json.loads(case_path.read_text(encoding='utf-8'))
    cases=pack['cases']
    require(bool(cases) and len({c['case_id'] for c in cases})==len(cases),'Unique cases required')
    for value in cases:verify_case(value)
    if config['phase']=='primary':
        require(pack['signature']==digest({k:v for k,v in pack.items() if k!='signature'}),'Case seal mismatch')
        for row in pack['source_bindings']:
            require(file_hash(row['report'])==row['report_sha256'] and file_hash(row['model'])==row['source_sha256'],'Native source fingerprint changed')
    manifest=config['manifest'];adapter=config.get('adapter')
    validate_model_choice(config['variant'],manifest,adapter)
    from backend.app.qwen_worker import verify_files
    from backend.app.ai_adapter import verify_adapter,load_verified_adapter,model_provenance
    for name,expected in manifest['packages'].items():require(version(name)==expected,'AI runtime version mismatch: '+name)
    before_weights=time.perf_counter()
    verify_files(Path(config['model_directory']),manifest)
    if adapter:verify_adapter(adapter,manifest,config['model_directory'])
    weight_hash_seconds=time.perf_counter()-before_weights
    phase('load_model',weight_hash_seconds=weight_hash_seconds)
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer,BitsAndBytesConfig
    from backend.app.qwen_attention import attention_backend
    require(torch.cuda.is_available(),'CUDA required; no CPU/offload fallback')
    require(torch.cuda.mem_get_info()[0]>=3*1024**3,'At least 3 GiB free CUDA memory required')
    torch.cuda.set_per_process_memory_fraction(.96,0)
    torch.manual_seed(config['seed']);torch.set_num_threads(8)
    tokenizer=AutoTokenizer.from_pretrained(config['model_directory'],local_files_only=True,trust_remote_code=False)
    encoded=[]
    for value in cases:
        prompt=tokenizer.apply_chat_template(case_messages(value,config['variant']),tokenize=False,add_generation_prompt=True,enable_thinking=False)
        encoded.append((value,tokenizer(prompt,return_tensors='pt')))
    loading=time.perf_counter()
    model=AutoModelForCausalLM.from_pretrained(config['model_directory'],local_files_only=True,trust_remote_code=False,use_safetensors=True,
        quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.float16),
        device_map={'':0},torch_dtype=torch.float16,low_cpu_mem_usage=True,attn_implementation=attention_backend()).eval()
    if adapter:model=load_verified_adapter(model,adapter).eval()
    for parameter in model.parameters():parameter.requires_grad_(False)
    require(all(p.device.type=='cuda' for p in model.parameters()),'CPU/disk offload is forbidden')
    require(not any(p.requires_grad for p in model.parameters()),'Evaluation must not train parameters')
    versions={name:p._version for name,p in model.named_parameters()}
    load_seconds=time.perf_counter()-loading
    gpu=torch.cuda.get_device_name(0)
    if config.get('warmup_cases'):
        warm=json.loads(Path(config['warmup_cases']).read_text(encoding='utf-8'))['cases']
    else:warm=[]
    results=[];warm_results=[]
    def execute_case(value,initial=None):
        messages=case_messages(value,config['variant'])
        row={'case_id':value['case_id'],'criterion_id':value['criterion_id'],'cohort':value['cohort'],'state':value['state'],
             'case_signature':value['signature'],'prompt_sha256':digest(messages),'attempts':[],'error':None,'fallback_used':False}
        for attempt in range(2):
            inputs=initial if attempt==0 and initial is not None else tokenizer(tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=True,enable_thinking=False),return_tensors='pt')
            token_count=int(inputs.input_ids.shape[1])
            if token_count>config['max_input_tokens']:row['error']='ai_context_limit';break
            if psutil.virtual_memory().available<config['minimum_available_bytes']:row['error']='system_memory_reserve';break
            try:
                inputs=inputs.to('cuda');torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats()
                generation=time.perf_counter()
                with torch.inference_mode():
                    output_tokens=model.generate(**inputs,max_new_tokens=config['max_new_tokens'],do_sample=False,use_cache=True,
                        pad_token_id=tokenizer.eos_token_id,temperature=None,top_p=None,top_k=None,logits_to_keep=1)
                torch.cuda.synchronize();seconds=time.perf_counter()-generation
                generated=output_tokens[0,token_count:]
                text=tokenizer.decode(generated,skip_special_tokens=True)
                validation=score_response(text,value)
                record={'attempt':attempt+1,'text':text,'validation':validation,'input_tokens':token_count,'output_tokens':int(len(generated)),
                    'hit_output_cap':len(generated)==config['max_new_tokens'],'generation_seconds':seconds,
                    'tokens_per_second':len(generated)/seconds,'gpu_reserved_peak_bytes':torch.cuda.max_memory_reserved(),
                    'gpu_allocated_peak_bytes':torch.cuda.max_memory_allocated(),'process_rss_bytes':psutil.Process().memory_info().rss,
                    'available_system_bytes':psutil.virtual_memory().available,'prompt_sha256':digest(messages)}
                row['attempts'].append(record)
                del output_tokens,generated,inputs
                if validation['valid']:break
                if not attempt:messages=retry_prompt(messages,validation['reason'])
            except torch.OutOfMemoryError:
                row['error']='ai_out_of_memory';torch.cuda.empty_cache();break
        return row
    phase('warmup',case_count=len(warm),load_model_seconds=load_seconds,gpu=gpu)
    for index,value in enumerate(warm):
        result=execute_case(value);warm_results.append(result)
        save(output/'warmup'/f'{index:02d}.json',result,new=True)
    phase('evaluate',case_count=len(cases),completed=0)
    for index,(value,initial) in enumerate(encoded):
        result=execute_case(value,initial);results.append(result)
        save(output/'cases'/f'{index:02d}-{hashlib.sha256(value["case_id"].encode()).hexdigest()[:12]}.json',result,new=True)
        phase('evaluate',case_count=len(cases),completed=index+1,case_id=value['case_id'],
            valid=bool(result['attempts'] and result['attempts'][-1]['validation']['valid']),error=result['error'])
    unchanged=versions=={name:p._version for name,p in model.named_parameters()}
    require(unchanged,'Parameter version changed during inference')
    verify_files(Path(config['model_directory']),manifest)
    if adapter:verify_adapter(adapter,manifest,config['model_directory'])
    summary=summarize_results(cases,results)
    cohorts={cohort:summarize_results([c for c in cases if c['cohort']==cohort],[r for r in results if r['cohort']==cohort]) for cohort in sorted({c['cohort'] for c in cases})}
    value={'schema':'bim_insight_revit65_comparison_run_v2','status':'completed','phase':config['phase'],'variant':config['variant'],
        'cases_sha256':config['cases_sha256'],'model':model_provenance(manifest,adapter),'summary':summary,'cohorts':cohorts,
        'results':results,'warmup':warm_results,'load_model_seconds':load_seconds,'weight_hash_seconds':weight_hash_seconds,
        'elapsed_seconds':time.perf_counter()-started,'weights_verified_before_after':True,'adapter_verified':bool(adapter),
        'parameter_versions_unchanged':unchanged,'training_performed':False,'model_offload':False,
        'gpu':gpu,'attention_backend':attention_backend(),'packages':manifest['packages'],
        'torch_cuda':torch.version.cuda,'seed':42,'quantization':'NF4 double quant / float16 compute',
        'max_input_tokens':4096,'max_new_tokens':1536,'generation_strategy':'greedy; max_one_static_validator_repair',
        'app_configuration_changed':False,'domain_accuracy':None}
    save(output/'result.json',value,new=True)
    phase('completed',first_pass_valid=summary['first_pass_valid'],eventual_valid=summary['eventual_valid'],expected=len(cases))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('config',type=Path);parser.add_argument('--parent-pid',type=int,required=True)
    args=parser.parse_args()
    parent=psutil.Process(args.parent_pid)
    def watch():
        while parent.is_running():time.sleep(.5)
        os._exit(0)
    threading.Thread(target=watch,daemon=True).start()
    config=json.loads(args.config.read_text(encoding='utf-8-sig'))
    try:run(config)
    except Exception as error:
        output=Path(config['output']).resolve()
        if output.is_relative_to(ROOT):save(output/'fatal.json',{'error_type':type(error).__name__,'message':str(error)[:500]})
        print(json.dumps({'event':'fatal','error_type':type(error).__name__,'message':str(error)[:500]}),flush=True)
        raise


if __name__=='__main__':main()
