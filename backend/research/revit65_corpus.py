"""Prepare a private native-RVT corpus for a delegated-feedback training experiment."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from uuid import UUID

from backend.app.revit_feedback import build_evidence, validate_feedback
from backend.app.revit_evidence import CRITERION_SECTIONS
from backend.research.revit65 import fingerprint, load_profile, read_json, require, validate_report
from backend.research.revit65_dataset import export_dataset

KNOWN_DEVELOPMENT_ORIGINS = {
    'd938a69f1f7b82aee76f2a313ffd204c9e6be50a13e86192fa2b1850ca1241e2',
    '86f166287a4eb652159bec01377b0d2efe9d1fa39953667d7c8ceb9cdf1c4a35',
    '906f157eefd2aba66361d03fcb885993bf130c1eac15f0ed048fc7035fcd29de',
}


def _write(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    require(not path.exists(),'Corpus artifacts are immutable; use a fresh output directory')
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    return {'record_file':str(path.resolve()),'record_sha256':fingerprint(path)}


def _jaccard(left,right):
    if not left or not right:
        return 0.0
    return sum((left & right).values())/sum((left | right).values())


def _document_version(value):
    # Legacy RVTs can report Guid.Empty; an absent version is not a shared identity.
    try:
        version = UUID(str(value))
        return version if version.int else None
    except ValueError:
        return None


def group_buildings(models):
    """Conservatively co-group close copies; coarse overlap is not architectural equivalence."""
    identifiers=[row['model_id'] for row in models]
    require(len(identifiers)==len(set(identifiers)),'Duplicate corpus model ID')
    parent={key:key for key in identifiers};features={};versions={};unresolved=[];matches=[]
    def find(key):
        while parent[key]!=key:
            parent[key]=parent[parent[key]];key=parent[key]
        return key
    for row in models:
        inventory=row['private_inventory'];descriptors=inventory.get('physical_descriptors',[])
        complete=(inventory.get('physical_omitted_count')==0 and inventory.get('physical_read_error_count')==0
                  and len(descriptors)==inventory.get('physical_population_count'))
        ids=Counter({d['unique_id_sha256']:1 for d in descriptors})
        geometry=Counter(d['geometry_descriptor'] for d in descriptors if not d['geometry_descriptor'].endswith('|unavailable'))
        if not complete or sum(geometry.values()) < 10:
            unresolved.append(row['model_id'])
        features[row['model_id']]=(ids,geometry,complete)
        versions[row['model_id']]=_document_version(row.get('original_document_version_guid'))
    for index,left in enumerate(models):
        for right in models[index+1:]:
            a,b=left['model_id'],right['model_id'];ids_a,geo_a,complete_a=features[a];ids_b,geo_b,complete_b=features[b]
            uid_similarity=_jaccard(ids_a,ids_b);geometry_similarity=_jaccard(geo_a,geo_b)
            reason=None
            if left['original_sha256']==right['original_sha256']:
                reason='identical_source_bytes'
            elif versions[a] is not None and versions[a]==versions[b]:
                reason='identical_original_document_version'
            elif min(len(ids_a),len(ids_b))>=3 and uid_similarity==1:
                reason='physical_unique_id_overlap'
            elif min(len(ids_a),len(ids_b))>=20 and uid_similarity>=0.65:
                reason='physical_unique_id_overlap'
            elif min(sum(geo_a.values()),sum(geo_b.values()))>=10 and geometry_similarity>=0.90:
                reason='coarse_geometry_copy_candidate'
            if reason:
                # Conservative grouping is also safe for an incomplete inventory; it cannot establish independence.
                parent[find(b)]=find(a)
                matches.append({'left':a,'right':b,'reason':reason,'unique_id_jaccard':uid_similarity,
                                'coarse_geometry_multiset_jaccard':geometry_similarity,
                                'both_identity_populations_complete':complete_a and complete_b})
    members={}
    for row in models:
        members.setdefault(find(row['model_id']),[]).append(row)
    groups={}
    for values in members.values():
        digest=hashlib.sha256('\n'.join(sorted(row['original_sha256'] for row in values)).encode()).hexdigest()[:16]
        for row in values:
            groups[row['model_id']]='building-'+digest
    return {'schema':'bim_insight_revit65_building_groups_v1','model_groups':groups,'group_count':len(members),
            'matches':matches,'unresolved_models':sorted(unresolved),
            'method':'source_bytes_then_physical_unique_ids_then_conservative_coarse_placement_overlap',
            'limitation':'Coarse bounds can over-group similar designs. Unmatched files are not independently proven projects; unresolved inventories cannot enter held-out research splits.'}


def assign_splits(groups,force_train=()):
    ordered=sorted(set(groups),key=lambda key:hashlib.sha256(('revit65-split-v1:'+key).encode()).hexdigest())
    require(len(ordered)>=3,'At least three building groups are required')
    forced=set(force_train)
    require(forced<=set(ordered),'Unknown development building group')
    heldout_pool=[group for group in ordered if group not in forced]
    require(len(heldout_pool)>=2,'Need two groups outside earlier development for validation and final test')
    hold=min(max(1,round(len(ordered)*0.2)),len(heldout_pool)//2)
    return {**{group:'train' for group in forced},
            **{group:('test' if i<hold else 'validation' if i<2*hold else 'train') for i,group in enumerate(heldout_pool)}}


def canonical_proposal(evidence):
    """A transparent, rule-bounded weak target; never call it a Qwen or expert-generated answer."""
    proposal={'summary':evidence['summary_options'][0],
              'findings':[{'criterion_id':row['id'],'observation':row['observation'],
                           'suggestion':row['suggestion_options'][0],'evidence_ids':row['evidence_ids']} for row in evidence['criteria']],
              'limitations':evidence['limitations'],'requires_review':True}
    return validate_feedback(json.dumps(proposal,ensure_ascii=False),evidence)


def verify_private_inventory(state,normalized,inventory):
    require(inventory.get('schema')=='bim_insight_revit65_private_inventory_v1','Unsupported private identity inventory')
    require(isinstance(inventory.get('source_path'),str)
            and Path(inventory['source_path']).resolve()==Path(state['snapshot_path']).resolve(), 'Private inventory belongs to a different saved source')
    identity=normalized['manual_evidence']['identity']
    require(inventory.get('physical_population_count')==identity.get('physical_element_count'), 'Private identity population does not match the native report')
    descriptors=inventory.get('physical_descriptors')
    require(isinstance(descriptors,list) and len(descriptors)<=100_000, 'Invalid private descriptor list')
    if inventory.get('physical_omitted_count')==0 and inventory.get('physical_read_error_count')==0:
        require(len(descriptors)==inventory['physical_population_count'], 'Incomplete private descriptors')
        geometry=''.join(value+'\n' for value in sorted(row['geometry_descriptor'] for row in descriptors))
        require(hashlib.sha256(geometry.encode()).hexdigest()==identity.get('geometry_placement_sha256'),
                'Private placement descriptors do not match the native report signature')


def collect_native(root):
    """Inspect every attempt; include valid captures even if only rendering failed afterwards."""
    selected={};attempts=[]
    for directory in sorted(Path(root).glob('model-*/*')):
        if directory.is_dir() and not (directory/'capture-result.json').exists():
            attempts.append({'path':str(directory),'model_id':directory.parent.name,'status':'interrupted_or_unfinished',
                             'error':'No final capture record; never treated as a validated model.'})
    for path in sorted(Path(root).glob('model-*/*/capture-result.json')):
        state=read_json(path);attempts.append({'path':str(path),'model_id':state.get('model_id'),'status':state.get('status'),
                                             'stage':state.get('failed_stage',state.get('stage')),'error':state.get('error')})
        if not state.get('report_path') or not state.get('private_inventory_path') or state.get('original_unchanged') is not True:
            continue
        try:
            raw=read_json(state['report_path']);normalized=validate_report(raw)
            require(state.get('snapshot_unchanged_after_close') is True,'Native snapshot was not verified after closing')
            require(fingerprint(Path(state['snapshot_path']))==normalized['source']['sha256'],'Native saved-source bytes changed')
            inventory_path=Path(state['private_inventory_path'])
            require(inventory_path.stat().st_size<=128*1024**2,'Private identity inventory exceeds the bounded local research limit')
            inventory=json.loads(inventory_path.read_text('utf-8'),parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite private inventory')))
            if state.get('private_inventory_sha256'):
                require(fingerprint(inventory_path)==state['private_inventory_sha256'],'Private inventory byte hash mismatch')
            require(normalized.get('manual_evidence') is not None,'Native report lacks rich manual evidence')
            verify_private_inventory(state,normalized,inventory)
            require(fingerprint(Path(state['source_path']))==state['source_sha256'],'Original source bytes changed since capture')
            value={'model_id':state['model_id'],'original_sha256':state['source_sha256'],
                'original_path':state['source_path'],'report_path':state['report_path'],'report_sha256':fingerprint(Path(state['report_path'])),
                'snapshot_path':state['snapshot_path'],'normalized':normalized,'raw':raw,
                'identity':normalized['manual_evidence']['identity'],'private_inventory':inventory,
                'original_document_version_guid':state.get('original_document_version_guid'),
                'capture_path':str(path),'render_manifest':state.get('render_manifest'),'captured_at':state['completed_utc']}
            if state['model_id'] not in selected or value['captured_at']>selected[state['model_id']]['captured_at']:
                selected[state['model_id']]=value
        except (ValueError,OSError,KeyError,TypeError) as error:
            attempts[-1]['validation_error']=str(error)
    return list(selected.values()),attempts


def prepare_corpus(native_root,output):
    output=Path(output).resolve()
    require(not output.exists(),'Corpus preparation output already exists')
    models,attempts=collect_native(native_root)
    require(len(models)>=3,'Need at least three validated native captures')
    grouping=group_buildings(models)
    unresolved=set(grouping['unresolved_models'])
    unresolved_groups={grouping['model_groups'][key] for key in unresolved}
    usable=[row for row in models if grouping['model_groups'][row['model_id']] not in unresolved_groups]
    forced_train={grouping['model_groups'][row['model_id']] for row in usable if row['original_sha256'] in KNOWN_DEVELOPMENT_ORIGINS}
    splits=assign_splits([grouping['model_groups'][row['model_id']] for row in usable],force_train=forced_train)
    # Freeze building assignments before review generation or training. No test feedback is used for tuning.
    freeze={'schema':'bim_insight_revit65_split_freeze_v1','recorded_at':datetime.now(timezone.utc).isoformat(),
            'assignments':{row['model_id']:{'group_id':grouping['model_groups'][row['model_id']],
                 'split':splits[grouping['model_groups'][row['model_id']]],'original_sha256':row['original_sha256'],
                 'report_sha256':row['report_sha256'],'source_sha256':row['normalized']['source']['sha256']} for row in usable},
            'excluded_unresolved_groups':sorted(unresolved_groups),'forced_train_development_groups':sorted(forced_train),
            'forced_train_reason':'Duplex, 04 and native pilot building were used in earlier development; their variants cannot be final test.',
            'test_use':'one_final_comparison_after_validation_checkpoint_selection'}
    freeze_ref=_write(output/'split-freeze.json',freeze)
    _write(output/'grouping.json',grouping)
    _write(output/'native-attempts.json',{'attempts':attempts,'validated_model_count':len(models)})
    authorization={'schema':'bim_insight_ai_training_authorization_v1','authority':'user_delegated_review_v1',
        'recorded_at':datetime.now(timezone.utc).isoformat(),'user_instruction_date':'2026-11-23',
        'instruction':'User requested delegated AI labeling of D:\\1, building-level train/validation/test splits and a free local laptop training experiment before app adapter integration.',
        'training_allowed':True,'evaluation_allowed':True,'local_only':True,'expert_accepted':False,'independent_test_eligible':False,
        'public_release_allowed':False,'copyright_ownership_independently_verified':False,
        'authorized_model_sha256':[row['normalized']['source']['sha256'] for row in usable],
        'authorized_original_sha256':[row['original_sha256'] for row in usable],
        'authorized_report_sha256':[row['report_sha256'] for row in usable],
        'split_freeze':freeze_ref,'scope':'Local research permission inferred directly from the current user instruction; no license for public redistribution.'}
    auth=_write(output/'authorization.json',authorization)
    profile,rubric_sha=load_profile();sources=[];manual_audit=[]
    for model in usable:
        report=model['normalized'];decisions=[]
        for row in report['criteria']:
            evidence=build_evidence(report,[row['id']]);manual=row['mode']=='manual'
            sections={name:{key:report['manual_evidence']['sections'][name][key] for key in ('population_count','scanned_count','read_error_count','complete','omitted_count')}
                      for name in CRITERION_SECTIONS.get(row['id'],[])}
            note=('Structured native evidence has been extracted. Counts, bounds and relationships do not by themselves establish the semantic/visual rubric anchor; retain unknown points.'
                  if manual else 'Feedback follows the immutable automatic rule result and its bounded native references; it does not alter the score.')
            decision={'id':row['id'],'status':'scored' if row['points'] is not None else 'insufficient_evidence','points':row['points'],
                'fraction':row['points']/row['max_points'] if row['points'] is not None else None,
                'note':note,'missing':['Complete visual/assignment-specific assessment for this manual rubric anchor.'] if manual else [],
                'native_evidence_coverage':sections,'proposal':canonical_proposal(evidence)}
            decisions.append(decision)
            if manual:
                manual_audit.append({'model_id':model['model_id'],'criterion_id':row['id'],'status':decision['status'],'points':None,'coverage':sections})
        review={'schema':'bim_insight_user_delegated_ai_review_v2','source_report_id':report['report_id'],
                'source_report_sha256':model['report_sha256'],'model_sha256':report['source']['sha256'],'rubric_sha256':rubric_sha,
                'reviewer':'Codex AI delegated research review','label_generation':'canonical_rule_bounded_feedback_with_explicit_manual_unknowns',
                'expert_accepted':False,'train_eligible':True,'independent_test_eligible':False,'authorization':auth,'decisions':decisions}
        review_path=output/'reviews'/(model['model_id']+'.json');_write(review_path,review)
        group=grouping['model_groups'][model['model_id']]
        group_origin=min(row['original_sha256'] for row in usable if grouping['model_groups'][row['model_id']]==group)
        sources.append({'group_id':group,'origin_sha256':group_origin,'variant':'original' if model['original_sha256']==group_origin else 'corrected',
            'report':model['report_path'],'source_rvt':model['snapshot_path'],'split':splits[group],'reviews':[str(review_path)],
            'rights':{'status':'approved','allowed_uses':['development','training','evaluation'],'anonymized':True,
                      'anonymized_scope':'allowlisted_structured_training_payload_only_original_rvt_and_private_renders_not_anonymized',
                      'authorization_record_sha256':auth['record_sha256'],'local_only':True,'public_release_allowed':False}})
    acceptance=_write(output/'acceptance.json',{'authority':'user_delegated_review_v1','accepted':True,'rubric_sha256':rubric_sha,
        'expert_accepted':False,'scope':'Local weak-feedback pilot. Locked rubric/calibration design accepted under user delegation; external validity and architectural reliability remain unestablished.'})
    _write(output/'manual-review-coverage.json',{'manual_criterion_count':13,'rows':manual_audit,
        'not_automatic_qwen_grading':True,'reason':'No semantic full-score labels are invented from bounded native counts or partial renders.'})
    manifest=output/'manifest.json'
    _write(manifest,{'schema':'bim_insight_revit65_dataset_manifest_v1','split_freeze':freeze_ref,'sources':sources,
        'approvals':{key:{'accepted':True,**acceptance} for key in ('rubric_calibration','dataset_acceptance')}})
    result=export_dataset(manifest,output/'dataset')
    _write(output/'summary.json',{'schema':'bim_insight_revit65_corpus_preparation_v1','validated_models':len(models),
        'included_models':len(usable),'building_groups':grouping['group_count'],'group_assignments':splits,
        'dataset':str(output/'dataset'),'training_ready':result['training_ready'],'prepared_split_counts':result['prepared_split_counts'],
        'label_scope':'AI weak labels for criterion feedback and explicit uncertainty, not independent manual grade ground truth',
        'domain_accuracy':None,'original_models_preserved':True,'training_started':False})
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-root',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();result=prepare_corpus(args.native_root,args.output)
    print(json.dumps({key:result[key] for key in ('source_group_count','record_count','prepared_split_counts','training_ready','blocked_reasons')},ensure_ascii=False))


if __name__=='__main__':
    main()
