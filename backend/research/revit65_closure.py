"""Explain source gaps and preserve the boundary of delegated AI quality reviews."""
from collections import Counter,defaultdict
from decimal import Decimal,ROUND_CEILING
import hashlib
import json
import math

from backend.app.revit65_contract import load_profile,require
from backend.research.revit65_native_reference import reference_for_definition

DIMENSIONS=('facts_correct','source_traceable','action_specific','uncertainty_handled','Vietnamese_clarity')
GROUPS={'D08':'sheets','D09':'sheets','D10':'sheets','D22':'tags','M17':'rooms','M18':'rooms','M19':'rooms','M21':'windows'}
REMEDIES={
    'rooms':'Kiểm Room Schedule và phase của phòng; cần Room thực thuộc nguồn với Area, Number và biên phòng đọc được. Tên vùng viết bằng TextNote hoặc đồ nội thất không thay một Room native.',
    'sheets':'Kiểm Sheets trong Project Browser; cần ViewSheet thực của bộ hồ sơ, không chỉ placeholder. Đọc TitleBlock, SheetNumber và Name của các tờ có thật.',
    'tags':'Kiểm IndependentTag ở các FloorPlan/CeilingPlan/Elevation/Section/Detail thuộc phạm vi. Cần nhãn tham chiếu đối tượng thật để xét IsOrphaned; không thêm nhãn giả để đạt bộ đếm.',
    'windows':'Kiểm FamilyInstance thuộc Windows và thuộc tính Host. Curtain Panel/Generic Model không tự được đổi thành Windows để tăng số mục có điểm.'}

def _digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def diagnose_unassessed(row,fact,raw):
    profile,rubric_sha=load_profile()
    definitions={d['id']:d for d in profile['criteria'] if d['mode']=='automatic'}
    identifier=row.get('criterion_id')
    require(identifier in definitions,'Unknown criterion')
    definition=definitions[identifier]
    require(row.get('rubric_sha256')==rubric_sha and row.get('metric')==definition['metric'],'Rubric/metric binding mismatch')
    require(row.get('predicted_points') is None and row.get('predicted_status')=='not_assessable','Only unassessed rows can be diagnosed')
    require(raw.get('source_sha256')==row.get('source_sha256'),'Native source mismatch')
    reference=reference_for_definition(definition,raw,row['source_sha256'],
        allowed_scales=profile['allowed_drawing_scales'],level_tolerance_mm=profile['level_elevation_tolerance_mm'])
    group=GROUPS.get(identifier)
    result={'building_id':row['building_id'],'criterion_id':identifier,'metric':definition['metric'],
        'source_sha256':row['source_sha256'],'rubric_sha256':rubric_sha,
        'classification':'unverified_native_read','native_reference_checked':reference['can_check'],
        'read_failure_demonstrated':False,'numeric_score_from_existing_data':None,
        'minimum_population':definition['minimum_population'],'missing_data_group':group,
        'reference_reason':reference['reason'],'required_data_vi':REMEDIES.get(group,'Kiểm quần thể, thuộc tính và lỗi đọc của metric được nêu.'),
        'source_edits_performed':False,'professional_acceptance':False}
    table=raw.get('tables',{}).get(group,{}) if group else {}
    result['witness']={k:table.get(k) for k in ('population_count','scanned_count','omitted_count','read_error')}
    result['witness'].update(native_table=group,scoped_population=reference.get('population'),
                             native_value=reference.get('value'),rows_count=len(table.get('rows',[])))
    if not reference['can_check']:return result
    if reference['reason'] and reference['reason'].startswith('native_'):
        result.update(classification='native_read_failure',read_failure_demonstrated=True)
        return result
    require(isinstance(fact,dict),'Measured fact missing')
    require(fact.get('population')==reference.get('population'),'Native population disagrees with production fact')
    require(fact.get('complete') is True and fact.get('value')==reference.get('value'),'Native measurement disagrees with production fact')
    require(reference['expected_status']=='not_assessable' and reference['expected_points'] is None,'Native reference does not support null score')
    if reference['population']<definition['minimum_population']:
        result['classification']='empty_native_population' if reference['population']==0 else 'insufficient_native_population'
    return result

def coverage_plan(expected_rows,numeric_rows,diagnoses,*,goal=.95):
    require(type(expected_rows) is int and expected_rows>0 and type(numeric_rows) is int and 0<=numeric_rows<=expected_rows,'Invalid coverage counts')
    require(type(goal) in (int,float) and math.isfinite(goal) and 0<goal<=1,'Invalid coverage goal')
    diagnoses=list(diagnoses);seen=set();groups=defaultdict(list);buildings=Counter()
    for row in diagnoses:
        key=(row.get('building_id'),row.get('criterion_id'))
        require(all(isinstance(v,str) and v for v in key) and key not in seen,'Duplicate or invalid diagnosis')
        seen.add(key)
        if row['classification'] in ('empty_native_population','insufficient_native_population'):
            groups[(key[0],row['missing_data_group'])].append(key[1]);buildings[key[0]]+=1
    require(len(diagnoses)<=expected_rows-numeric_rows,'Too many unassessed diagnoses')
    required=int((Decimal(expected_rows)*Decimal(str(goal))).to_integral_value(rounding=ROUND_CEILING))
    needed=max(0,required-numeric_rows)
    def minimum_count(gains):
        if not needed:return 0
        value=0
        for index,gain in enumerate(sorted(gains,reverse=True),1):
            value+=gain
            if value>=needed:return index
        return None
    return {'expected_rows':expected_rows,'numeric_rows':numeric_rows,'null_rows':expected_rows-numeric_rows,
        'diagnosed_null_rows':len(diagnoses),'unexplained_null_rows':expected_rows-numeric_rows-len(diagnoses),
        'numeric_coverage':numeric_rows/expected_rows,'coverage_goal':goal,'required_numeric_rows':required,
        'additional_numeric_rows_needed':needed,'numeric_coverage_goal_met':numeric_rows>=required,
        'minimum_feature_groups_if_all_remediations_become_gradeable':minimum_count(len(v) for v in groups.values()),
        'minimum_buildings_if_all_missing_features_become_gradeable':minimum_count(buildings.values()),
        'feature_groups':[{'building_id':b,'data_group':g,'potential_numeric_rows':len(ids),'criterion_ids':sorted(ids)} for (b,g),ids in sorted(groups.items())],
        'automatic_model_edit_authorized_by_this_plan':False,
        'planning_only':'Potential additional numeric results require genuine source-bound data and a fresh extraction. A changed TEST model is a versioned derivative, not an unseen independent original test.'}

def expand_delegated_reviews(tasks,assessments,mappings,*,expected_outputs=160):
    tasks=list(tasks);mappings=list(mappings)
    by_id={r['review_id']:r for r in tasks}
    require(len(by_id)==len(tasks) and set(assessments)==set(by_id),'Every masked review unit needs exactly one assessment')
    require(len(mappings)==expected_outputs,'Keep the declared output denominator')
    for key,assessment in assessments.items():
        values=assessment.get('scores')
        require(isinstance(values,list) and len(values)==5 and all(v is None or type(v) is int and v in (0,1,2) for v in values),'Invalid quality score')
        require(isinstance(assessment.get('note'),str) and bool(assessment['note'].strip()),'A source-based rationale is required')
        require(assessment.get('provenance','AI_delegated')=='AI_delegated','Only AI-delegated provenance is allowed in this review')
        require(not assessment.get('independent_expert_reference',False) and not assessment.get('identity_verified',False),'AI review cannot attest expert/human independence')
    rows=[];seen=set()
    for binding in mappings:
        key=(binding['variant'],binding['case_id'])
        require(key not in seen,'Duplicate variant/case pair');seen.add(key)
        task=by_id.get(binding.get('review_id'))
        require(task is not None and binding.get('group_key')==task['group_key'],'Review/output binding mismatch')
        rating=assessments[task['review_id']];values=rating['scores']
        rows.append({**binding,**dict(zip(DIMENSIONS,values)),
            'total_quality_score':sum(values) if all(v is not None for v in values) else None,
            'assessed_maximum':2*sum(v is not None for v in values),'note':rating['note'],
            'provenance':'AI_delegated','reviewer_id':'codex-source-review-20261216',
            'review_task_sha256':_digest({'input':task['input'],'response':task['response']}),
            'professional_points':None,'independent_expert_reference':False,'training_eligible':False})
    return rows

def summarize_delegated_reviews(rows,*,expected_outputs=160):
    rows=list(rows)
    require(len(rows)==expected_outputs,'Keep all output rows')
    require(len({(r['variant'],r['case_id']) for r in rows})==len(rows),'Duplicate output rows')
    require(all(r.get('provenance')=='AI_delegated' and r.get('independent_expert_reference') is False for r in rows),'Delegated quality metrics must retain AI provenance')
    methods={}
    for variant in sorted({r['variant'] for r in rows}):
        selected=[r for r in rows if r['variant']==variant]
        complete=[r for r in selected if r['total_quality_score'] is not None]
        methods[variant]={'output_count':len(selected),'complete_five_dimension_ratings':len(complete),
            'mean_AI_quality_score_0_10':sum(r['total_quality_score'] for r in complete)/len(complete) if complete else None,
            'dimension_mean_0_2':{d:sum(r[d] for r in selected if r[d] is not None)/sum(r[d] is not None for r in selected) if any(r[d] is not None for r in selected) else None for d in DIMENSIONS},
            'factual_problem_rows':sum(r['facts_correct'] is not None and r['facts_correct']<2 for r in selected),
            'actionable_but_generic_rows':sum(r['action_specific']==1 for r in selected)}
    return {'schema':'bim_insight_AI_delegated_feedback_quality_v1','output_denominator':expected_outputs,
        'review_units':len({r['review_id'] for r in rows}),'methods':methods,
        'independent_human_ratings':0,'human_reference_established':False,
        'professional_accuracy':None,'ICC':None,'training_eligible':False,
        'limitation':'AI-delegated assessment of response quality relative to supplied native context; not independent expert grading, architectural accuracy or proof of educational benefit.'}
