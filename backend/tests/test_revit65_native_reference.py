"""Separate reference calculations use native rows, never the engine's facts or scores."""
from copy import deepcopy

import pytest

from app.revit65_contract import load_profile
from research.revit65_native_reference import reference_for_definition

SOURCE='a'*64
PROFILE,_=load_profile()
DEFINITIONS={d['id']:d for d in PROFILE['criteria']}


def inputs():
    names=['views','sheets','viewports','schedules','schedule_placements','dimensions','text_notes','tags',
           'levels','grids','walls','floors','roofs','doors','windows','stairs','rooms','ceilings',
           'revit_links','cad_links','warnings','family_instances']
    return {'schema':'bim_insight_revit65_private_audit_inputs_v1','source_sha256':SOURCE,
            'length_unit_type_id':'mm','millimeters_unit_type_id':'mm','units_read_error':None,
            'category_ids':{'doors':'-2000023','windows':'-2000014','rooms':'-2000160'},
            'tables':{n:{'population_count':0,'scanned_count':0,'omitted_count':0,'read_error':None,'rows':[]} for n in names}}


def add(data,table,**row):
    value=data['tables'][table]
    value['rows'].append({'element_id':str(10+len(value['rows'])),'errors':{},**row})
    value['population_count']=value['scanned_count']=len(value['rows'])


def ref(identifier,data):
    return reference_for_definition(DEFINITIONS[identifier],data,SOURCE,
        allowed_scales=PROFILE['allowed_drawing_scales'],level_tolerance_mm=PROFILE['level_elevation_tolerance_mm'])


def test_all_52_reference_paths_accept_complete_zero_populations_without_using_scores():
    data=inputs()
    results=[ref(d['id'],data) for d in PROFILE['criteria'] if d['mode']=='automatic']
    assert len(results)==52 and all(r['can_check'] for r in results)
    assert ref('D01',data)['expected_status']=='failed'
    assert ref('D08',data)['expected_status']=='not_assessable'
    assert ref('M17',data)['expected_status']=='not_assessable'
    assert ref('M02',data)['expected_status']=='passed'


def test_window_host_and_nominal_dimensions_are_independent_native_observations():
    data=inputs()
    add(data,'windows',host_id=None,width_internal=3.0,height_internal=4.0)
    add(data,'windows',host_id='90',width_internal=0,height_internal=4.0)
    assert ref('M21',data)['value']==1
    assert ref('M21',data)['expected_status']=='failed'
    assert ref('M22',data)['value']==1
    assert ref('M22',data)['population']==2


def test_missing_native_parameter_gives_expected_unassessable_not_a_zero_score():
    data=inputs()
    add(data,'windows',host_id='90',width_internal=None,height_internal=4.0,errors={'width_internal':'InvalidOperationException'})
    result=ref('M22',data)
    assert result['can_check'] and result['expected_status']=='not_assessable'
    assert result['expected_points'] is None
    assert ref('M21',data)['expected_status']=='passed'


def test_partial_table_cannot_be_used_as_complete_reference():
    data=inputs();data['tables']['walls']['population_count']=2
    assert ref('M05',data)['can_check'] is False


def test_room_numbers_and_sheet_names_use_whitespace_and_case_normalization():
    data=inputs()
    for number in [' a  01 ','A 01','B02']:add(data,'rooms',number=number,area_internal=10)
    for number,name in [('A01',' Plan   One '),('A02','PLAN ONE')]:add(data,'sheets',number=number,name=name,titleblock_count=1)
    assert ref('M19',data)['value']==2
    assert ref('M18',data)['value']==0
    assert ref('D10',data)['value']==2
    assert ref('D09',data)['value']==0


def test_annotation_owner_view_scope_and_schedule_placement_are_not_guessed():
    data=inputs()
    add(data,'views',element_id='20',view_type='FloorPlan',scale=100,generating_level_id='1')
    add(data,'views',element_id='21',view_type='ThreeD',scale=None,generating_level_id=None)
    add(data,'dimensions',owner_view_id='20');add(data,'dimensions',owner_view_id='21')
    add(data,'tags',owner_view_id='20',is_orphaned=False)
    add(data,'sheets',element_id='50',number='A01',name='Plan',titleblock_count=1)
    add(data,'viewports',sheet_id='50',view_id='20')
    add(data,'schedules',element_id='60',category_id='-2000023')
    add(data,'schedule_placements',owner_view_id='50',schedule_id='60')
    assert ref('D19',data)['value']==1
    assert ref('D11',data)['value']==1
    assert ref('D15',data)['value']==1
    assert ref('D18',data)['value']==1
    assert ref('D22',data)['expected_status']=='passed'


def test_exact_native_internal_values_keep_near_zero_and_level_tolerance_distinct():
    data=inputs()
    add(data,'walls',base_is_level=True,z_span_internal=1e-12,width_internal=1e-12,material_ids=['80'])
    add(data,'levels',project_elevation_internal=0,is_building_story=1)
    add(data,'levels',project_elevation_internal=.5/304.8,is_building_story=1)
    assert ref('M14',data)['value']==ref('M15',data)['value']==0
    assert ref('M28',data)['value']==2


def test_source_mismatch_and_engine_prediction_injection_are_rejected():
    data=inputs()
    with pytest.raises(ValueError):reference_for_definition(DEFINITIONS['D01'],data,'b'*64,allowed_scales=[100],level_tolerance_mm=1)
    data['facts']={'views.floor_plans':{'value':99}}
    with pytest.raises(ValueError):ref('D01',data)


def test_invalid_boolean_counts_and_duplicate_element_rows_fail_closed():
    data=inputs();data['tables']['grids']['population_count']=False
    assert ref('M04',data)['can_check'] is False
    data=inputs();add(data,'grids',element_id='1');add(data,'grids',element_id='1')
    assert ref('M04',data)['can_check'] is False


@pytest.mark.parametrize('table_name,row,criterion',[
    ('windows',{'host_id':False},'M21'),
    ('tags',{'owner_view_id':'20','is_orphaned':None},'D22'),
    ('levels',{'is_building_story':True},'M01'),
])
def test_malformed_native_attributes_cannot_be_certified(table_name,row,criterion):
    data=inputs();add(data,'views',element_id='20',view_type='FloorPlan',scale=100,generating_level_id='1')
    add(data,table_name,**row)
    assert ref(criterion,data)['can_check'] is False


def test_warning_record_indexes_are_not_returned_as_native_element_ids():
    data=inputs();add(data,'warnings',element_id='0',identity_kind='warning_record_index_not_element_id')
    result=ref('M26',data)
    assert result['value']==1 and result['evidence_ids']==[]


def test_unit_format_identifiers_are_strings_not_interchangeable_boolean_flags():
    data=inputs();data.update(length_unit_type_id=True,millimeters_unit_type_id=True)
    assert ref('M02',data)['can_check'] is False


def test_level_tolerance_subtracts_internal_values_before_unit_conversion():
    data=inputs()
    add(data,'levels',project_elevation_internal=1000,is_building_story=1)
    add(data,'levels',project_elevation_internal=1000+1/304.8,is_building_story=1)
    assert ref('M28',data)['value']==0


def test_absent_native_story_parameter_has_verified_unknown_status():
    data=inputs();add(data,'levels',is_building_story=None)
    result=ref('M01',data)
    assert result['can_check'] and result['expected_status']=='not_assessable'
    assert result['expected_points'] is None
