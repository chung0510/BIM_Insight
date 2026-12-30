"""Curate train-only native exercises without changing the frozen rubric or held-out splits.

New native states may be corrected drawing exercises or explicitly authored faults.
AI-authorized feedback remains weak supervision, never an independent expert label.
"""
from collections import Counter,defaultdict
import hashlib
import json

from backend.app.revit_feedback import build_evidence,compact_prompt_messages,validate_feedback
from backend.app.revit65_contract import validate_report


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def require_train_lineage(parent,allowed_groups,excluded_hashes):
    if parent.get('split')!='train' or parent.get('group_id')not in allowed_groups:
        raise ValueError('Only an existing authorized train group may generate additional samples')
    if any(parent.get(k)in excluded_hashes for k in ('origin_sha256','parent_source_sha256')):
        raise ValueError('A held-out original or descendant cannot become train data')
    rights=parent.get('rights',{})
    if rights.get('status')!='approved' or not rights.get('anonymized') or not {'training','evaluation'}<=set(rights.get('allowed_uses',[])):
        raise ValueError('Explicit local structured-data training/evaluation rights are required')


def numeric_fact_changed(before,after,metric):
    """IDs, names, report UUIDs and narrative edits do not establish a new case."""
    a=before.get('facts',{}).get(metric)
    b=after.get('facts',{}).get(metric)
    if not isinstance(a,dict)or not isinstance(b,dict):
        raise ValueError('Actual native before/after metric facts are required')
    return any(a.get(k,True if k=='complete'else None)!=b.get(k,True if k=='complete'else None)for k in ('value','population','complete'))


def bounded_proposal(evidence):
    findings=[]
    for row in evidence['criteria']:
        findings.append({'criterion_id':row['id'],'observation':row['observation'],
                         'suggestion':row['suggestion_options'][1 if row['status']=='failed'else 0],
                         'evidence_ids':row['evidence_ids']})
    proposal={'summary':evidence['summary_options'][0],'findings':findings,
              'limitations':evidence['limitations'],'requires_review':True}
    return validate_feedback(json.dumps(proposal,ensure_ascii=False),evidence)


def make_candidate(*,normalized,before,after,definition,parent,state_name,report_sha256,previous_report_sha256,authorization_sha256,verified_source_sha256):
    code=definition['id']
    if parent.get('split')!='train':
        raise ValueError('Only train parents can supply augmentation cases')
    # The normalizer deliberately preserves some nested source data. Bind to the
    # separately verified RVT digest, not two potentially aliased dictionaries.
    if after['source']['sha256']!=verified_source_sha256 or normalized['source']['sha256']!=verified_source_sha256:
        raise ValueError('Normalized report is not bound to these actual source bytes')
    if validate_report(after)!=normalized:
        raise ValueError('Normalized report is not bound to these actual source bytes')
    if normalized['source']['sha256']!=after['source']['sha256']or normalized['rubric_sha256']!=after['rubric_sha256']or normalized['report_id']!=after['id']:
        raise ValueError('Normalized report is not bound to these actual source bytes')
    if definition['mode']!='automatic':
        raise ValueError('This augmentation does not invent manual architectural scores')
    if not numeric_fact_changed(before,after,definition['metric']):
        raise ValueError('ID-only or narrative-only changes are not additional training cases')
    evidence=build_evidence(normalized,[code]);proposal=bounded_proposal(evidence);prompt=compact_prompt_messages(evidence)
    row=next(r for r in normalized['criteria']if r['id']==code)
    before_row=next(r for r in before['results']if r['id']==code)
    context={'criterion_id':code,'parent_group':parent['group_id'],
             'before':{k:before['facts'][definition['metric']].get(k,True if k=='complete'else None)for k in ('value','population','complete')},
             'after':{k:after['facts'][definition['metric']].get(k,True if k=='complete'else None)for k in ('value','population','complete')}}
    metadata={'case_id':report_sha256[:16]+':'+code,'group_id':parent['group_id'],'origin_sha256':parent['origin_sha256'],
              'variant':state_name,'source_sha256':normalized['source']['sha256'],'report_sha256':report_sha256,
              'rubric_sha256':normalized['rubric_sha256'],'criterion_id':code,'split':'train','prompt_sha256':digest(prompt),
              'rights':parent['rights'],'source_bytes_verified':True,'label_provenance':'ai_delegated',
              'expert_accepted':False,'independent_test_eligible':False,'train_eligible':False,
              'weak_label_training_authorized':True,'original_plan_training_eligible':False,
              'authorization_record_sha256':authorization_sha256,'previous_report_sha256':previous_report_sha256,
              'numeric_change_verified':True,'semantic_change_sha256':digest(context),
              'generation_scope':'native_controlled_exercise_not_new_independent_student_submission'}
    return {'messages':[*prompt,{'role':'assistant','content':json.dumps(proposal,ensure_ascii=False,separators=(',',':'),allow_nan=False)}],
            'metadata':metadata,'evidence':evidence,'change':context,
            'automatic_rule':{'points':row['points'],'max_points':row['max_points'],'status':row['status'],
                              'previous_points':before_row['points'],'previous_status':before_row['status']},
            'proposal':proposal}


def filter_unique(candidates,blocked_prompt_hashes):
    seen=set(blocked_prompt_hashes);semantic=set();accepted=[];excluded=[]
    for row in candidates:
        m=row['metadata'];reason=None
        if m['split']!='train' or m.get('expert_accepted')is not False or m.get('independent_test_eligible')is not False:
            raise ValueError('Invalid training-only AI provenance')
        if not m.get('numeric_change_verified'):
            reason='no_native_numeric_change'
        elif m['prompt_sha256']in seen:
            reason='existing_or_heldout_or_new_prompt_duplicate'
        elif m['semantic_change_sha256']in semantic:
            reason='duplicate_numeric_transition_within_parent'
        if reason:excluded.append({'case_id':m['case_id'],'reason':reason});continue
        accepted.append(row);seen.add(m['prompt_sha256']);semantic.add(m['semantic_change_sha256'])
    return accepted,excluded


def select_balanced(candidates,count,required_groups=None):
    groups=defaultdict(list)
    for row in candidates:groups[row['metadata']['group_id']].append(row)
    if required_groups is not None and set(groups)!=set(required_groups):
        raise ValueError('Every requested train group needs verified native candidates')
    if count<len(groups)or len(candidates)<count:
        raise ValueError('Insufficient distinct native candidates for the requested balanced selection')
    selected=[];by_group=Counter();by_criterion=Counter()
    while len(selected)<count:
        progress=False
        for group in sorted(groups):
            if len(selected)==count:break
            bucket=groups[group]
            if not bucket:continue
            preferred='failed'if by_group[group]%2==0 else'passed'
            row=min(bucket,key=lambda r:(r['automatic_rule']['status']!=preferred,
                    by_criterion[r['metadata']['criterion_id']],r['metadata']['criterion_id'],r['metadata']['case_id']))
            bucket.remove(row);selected.append(row);by_group[group]+=1;by_criterion[row['metadata']['criterion_id']]+=1;progress=True
        if not progress:raise ValueError('Native candidate pool exhausted')
    return selected
