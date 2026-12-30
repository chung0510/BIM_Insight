"""Empty model populations and delegated quality scores must not fake acceptance."""
from copy import deepcopy
import pytest

from app.revit65_contract import load_profile
from test_revit65_native_reference import inputs

PROFILE,RUBRIC_SHA=load_profile()
DEFINITIONS={d['id']:d for d in PROFILE['criteria']}
SOURCE='a'*64

def missing_row(identifier='M17'):
    return {'building_id':'TEST-001','criterion_id':identifier,'metric':DEFINITIONS[identifier]['metric'],
        'source_sha256':SOURCE,'rubric_sha256':RUBRIC_SHA,'predicted_points':None,
        'predicted_status':'not_assessable','predicted_assessment_reason':'below_minimum_population'}

def test_complete_zero_population_is_a_source_requirement_not_a_read_failure_or_zero_grade():
    from research.revit65_closure import diagnose_unassessed
    raw=inputs();fact={'value':0,'population':0,'complete':True}
    result=diagnose_unassessed(missing_row(),fact,raw)
    assert result['classification']=='empty_native_population'
    assert result['native_reference_checked'] and result['read_failure_demonstrated'] is False
    assert result['numeric_score_from_existing_data'] is None
    assert result['witness']['scoped_population']==0
    assert result['missing_data_group']=='rooms'

def test_partial_native_table_cannot_be_reported_as_proof_the_source_is_empty():
    from research.revit65_closure import diagnose_unassessed
    raw=inputs();raw['tables']['rooms']['omitted_count']=1
    result=diagnose_unassessed(missing_row(),{'value':0,'population':0,'complete':True},raw)
    assert result['classification']=='unverified_native_read'
    assert result['native_reference_checked'] is False
    assert result['numeric_score_from_existing_data'] is None

def test_native_source_mismatch_or_disagreeing_population_is_rejected():
    from research.revit65_closure import diagnose_unassessed
    raw=inputs();raw['source_sha256']='b'*64
    with pytest.raises(ValueError,match='source'):diagnose_unassessed(missing_row(),{'value':0,'population':0,'complete':True},raw)
    with pytest.raises(ValueError,match='population'):diagnose_unassessed(missing_row(),{'value':0,'population':1,'complete':True},inputs())

def test_extraction_failure_is_not_relabelled_as_a_missing_source_entity():
    from research.revit65_closure import diagnose_unassessed
    raw=inputs();raw['tables']['rooms']['read_error']='InvalidOperationException'
    row=missing_row();row['predicted_assessment_reason']='incomplete_fact'
    result=diagnose_unassessed(row,{'value':None,'population':0,'complete':False},raw)
    assert result['classification']=='native_read_failure'
    assert result['read_failure_demonstrated'] is True

def diagnoses():
    rows=[]
    for index in range(1,17):
        for identifier in ('M17','M18','M19'):rows.append({'building_id':f'TEST-{index:03d}','criterion_id':identifier,'missing_data_group':'rooms','classification':'empty_native_population'})
    for index in range(1,10):
        for identifier in ('D08','D09','D10'):rows.append({'building_id':f'TEST-{index:03d}','criterion_id':identifier,'missing_data_group':'sheets','classification':'empty_native_population'})
    for index in range(1,14):rows.append({'building_id':f'TEST-{index:03d}','criterion_id':'D22','missing_data_group':'tags','classification':'empty_native_population'})
    rows.append({'building_id':'TEST-001','criterion_id':'M21','missing_data_group':'windows','classification':'empty_native_population'})
    return rows

def test_coverage_goal_keeps_all_null_rows_in_denominator_and_reports_required_data():
    from research.revit65_closure import coverage_plan
    result=coverage_plan(1040,951,diagnoses(),goal=.95)
    assert result['numeric_coverage']==951/1040
    assert result['required_numeric_rows']==988 and result['additional_numeric_rows_needed']==37
    assert result['numeric_coverage_goal_met'] is False
    assert result['minimum_feature_groups_if_all_remediations_become_gradeable']==13
    assert result['minimum_buildings_if_all_missing_features_become_gradeable']==6
    assert result['automatic_model_edit_authorized_by_this_plan'] is False

def test_duplicate_diagnostics_cannot_inflate_coverage_or_potential_gains():
    from research.revit65_closure import coverage_plan
    rows=diagnoses()
    with pytest.raises(ValueError,match='Duplicate'):coverage_plan(1040,951,rows+[rows[0]])

def test_ai_quality_scores_preserve_missing_dimensions_and_never_become_expert_accuracy():
    from research.revit65_closure import expand_delegated_reviews,summarize_delegated_reviews
    tasks=[{'review_id':'R1','group_key':'key1','input':{},'response':'response'}]
    assessments={'R1':{'scores':[2,2,1,None,2],'note':'Không đủ dữ kiện để kết luận chiều bất định.'}}
    mappings=[{'review_id':'R1','group_key':'key1','variant':'base','case_id':'case1','source_sha256':SOURCE,'output_sha256':'c'*64}]
    rows=expand_delegated_reviews(tasks,assessments,mappings,expected_outputs=1)
    assert rows[0]['total_quality_score'] is None and rows[0]['assessed_maximum']==8
    summary=summarize_delegated_reviews(rows,expected_outputs=1)
    assert summary['professional_accuracy'] is None and summary['ICC'] is None
    assert summary['independent_human_ratings']==0
    assert summary['methods']['base']['complete_five_dimension_ratings']==0

def test_all_outputs_are_retained_when_identical_responses_share_a_review_unit():
    from research.revit65_closure import expand_delegated_reviews,summarize_delegated_reviews
    tasks=[{'review_id':'R1','group_key':'key1','input':{},'response':'response'}]
    assessments={'R1':{'scores':[2,2,1,2,2],'note':'Đúng dữ kiện; hướng xử lý còn thiếu thao tác cụ thể.'}}
    mappings=[{'review_id':'R1','group_key':'key1','variant':v,'case_id':'case1','source_sha256':SOURCE,'output_sha256':'c'*64} for v in ('rule','base')]
    rows=expand_delegated_reviews(tasks,assessments,mappings,expected_outputs=2)
    assert len(rows)==2 and all(r['total_quality_score']==9 for r in rows)
    result=summarize_delegated_reviews(rows,expected_outputs=2)
    assert result['review_units']==1 and result['output_denominator']==2
    assert result['human_reference_established'] is False

def test_incomplete_review_bindings_and_fabricated_human_provenance_are_rejected():
    from research.revit65_closure import expand_delegated_reviews
    tasks=[{'review_id':'R1','group_key':'key1','input':{},'response':'response'}]
    mapping=[{'review_id':'R1','group_key':'foreign','variant':'base','case_id':'case1'}]
    assessment={'R1':{'scores':[2]*5,'note':'Có căn cứ.'}}
    with pytest.raises(ValueError,match='binding'):expand_delegated_reviews(tasks,assessment,mapping,expected_outputs=1)
    mapping[0]['group_key']='key1';assessment['R1']['provenance']='human'
    with pytest.raises(ValueError,match='AI'):expand_delegated_reviews(tasks,assessment,mapping,expected_outputs=1)

def test_boolean_scores_and_reused_variant_case_pairs_are_rejected():
    from research.revit65_closure import expand_delegated_reviews
    tasks=[{'review_id':'R1','group_key':'key1','input':{},'response':'response'}]
    mapping=[{'review_id':'R1','group_key':'key1','variant':'base','case_id':'case1'}]
    assessment={'R1':{'scores':[True,2,2,2,2],'note':'Có căn cứ.'}}
    with pytest.raises(ValueError,match='score'):expand_delegated_reviews(tasks,assessment,mapping,expected_outputs=1)
    assessment['R1']['scores']=[2]*5
    with pytest.raises(ValueError,match='Duplicate'):expand_delegated_reviews(tasks,assessment,mapping*2,expected_outputs=2)
