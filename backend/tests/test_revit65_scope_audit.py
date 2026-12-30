"""Phase auditing must distinguish native absence, unavailable evidence and bad scope."""
from copy import deepcopy

import pytest

from research.revit65_scope_audit import audit_scope

SOURCE='a'*64


def capture():
    return {'schema':'bim_insight_revit65_scope_evidence_v1','source_sha256':SOURCE,
            'population_count':2,'scanned_count':2,'read_errors':[],
            'phases':[{'id':'0','name':'New','order':0},{'id':'1','name':'Unused','order':1}],
            'design_options':[],
            'elements':[{'element_id':'10','category':'Walls','class':'Wall','has_phases':True,'created_phase_id':'0',
                         'demolished_phase_id':None,'design_option_id':None,'room_phase_id':None,'errors':[]},
                        {'element_id':'11','category':'Rooms','class':'Room','has_phases':True,'created_phase_id':'0',
                         'demolished_phase_id':None,'design_option_id':None,'room_phase_id':'0','errors':[]}]}


def test_unused_registered_phase_is_not_a_second_submitted_phase_and_id_zero_is_valid():
    result=audit_scope(capture(),SOURCE)
    assert result['phase_status']=='verified_single_effective_phase'
    assert result['effective_phase_ids']==['0']
    assert result['registered_phase_count']==2
    assert result['unused_phase_ids']==['1']
    assert result['single_option_status']=='verified_main_model_only'
    assert result['full_brief_compliance'] is False


@pytest.mark.parametrize('change,reason',[
    ({'created_phase_id':'1'},'multiple_effective_phases'),
    ({'demolished_phase_id':'1'},'demolished_elements_present'),
    ({'created_phase_id':'999'},'unregistered_phase_reference'),
    ({'room_phase_id':'1'},'multiple_effective_phases'),
    ({'created_phase_id':None},'phasable_element_without_created_phase'),
])
def test_complete_native_scope_detects_failures_without_changing_grades(change,reason):
    data=capture();data['elements'][1].update(change)
    result=audit_scope(data,SOURCE)
    assert result['phase_status']=='requires_scope_correction'
    assert reason in result['issues']
    assert 'points' not in result and not result['full_brief_compliance']


@pytest.mark.parametrize('change',[
    {'scanned_count':1}, {'population_count':3}, {'elements':[]},
    {'read_errors':['AccessDenied']}, {'phases':[]},
])
def test_partial_or_failed_population_never_becomes_a_verified_phase(change):
    data=capture();data.update(change)
    assert audit_scope(data,SOURCE)['phase_status']=='insufficient_evidence'


def test_per_element_read_error_prevents_phase_acceptance():
    data=capture();data['elements'][0]['errors']=['CreatedPhaseId:InvalidOperationException']
    assert audit_scope(data,SOURCE)['phase_status']=='insufficient_evidence'


def test_design_option_membership_requires_review_even_when_it_is_the_only_used_option():
    data=capture();data['design_options']=[{'id':'20','is_primary':True}]
    data['elements'][0]['design_option_id']='20'
    result=audit_scope(data,SOURCE)
    assert result['single_option_status']=='requires_explicit_option_scope'
    assert result['used_design_option_ids']==['20']


def test_unused_options_are_disclosed_but_not_invented_as_submitted_geometry():
    data=capture();data['design_options']=[{'id':'20','is_primary':False}]
    result=audit_scope(data,SOURCE)
    assert result['single_option_status']=='verified_main_model_only'
    assert result['unused_design_option_ids']==['20']


def test_nonphasable_elements_are_counted_without_inventing_a_phase():
    data=capture();data['elements'][0].update(has_phases=False,created_phase_id=None)
    result=audit_scope(data,SOURCE)
    assert result['phase_status']=='verified_single_effective_phase'
    assert result['nonphasable_count']==1


def test_rejects_changed_source_duplicate_ids_and_unknown_schema():
    with pytest.raises(ValueError):audit_scope(capture(),'b'*64)
    data=capture();data['elements'][1]['element_id']='10'
    with pytest.raises(ValueError):audit_scope(data,SOURCE)
    data=deepcopy(capture());data['schema']='some_other_capture'
    with pytest.raises(ValueError):audit_scope(data,SOURCE)


@pytest.mark.parametrize('field,value',[
    ('created_phase_id', 0), ('demolished_phase_id', []),
    ('room_phase_id', {}), ('design_option_id', False),
    ('created_phase_id', '-1'), ('design_option_id', 'option'),
])
def test_malformed_element_references_fail_closed(field,value):
    data=capture();data['elements'][0][field]=value
    with pytest.raises(ValueError):audit_scope(data,SOURCE)


@pytest.mark.parametrize('field',[
    'created_phase_id','demolished_phase_id','room_phase_id','design_option_id',
])
def test_omitted_scope_fields_cannot_be_verified(field):
    data=capture();del data['elements'][0][field]
    result=audit_scope(data,SOURCE)
    assert result['phase_status']=='insufficient_evidence'
    assert result['single_option_status']=='insufficient_evidence'


def test_boolean_counts_are_not_native_population_counts():
    data=capture();data['elements']=data['elements'][:1]
    data.update(population_count=True,scanned_count=True)
    assert audit_scope(data,SOURCE)['phase_status']=='insufficient_evidence'


def test_nonphasable_room_without_readable_room_phase_is_not_verified():
    data=capture();data['elements'][1].update(has_phases=False,created_phase_id=None,room_phase_id=None)
    result=audit_scope(data,SOURCE)
    assert result['phase_status']=='insufficient_evidence'
    assert 'room_phase_unavailable' in result['issues']


def test_nonphasable_room_with_registered_room_phase_still_supplies_phase_evidence():
    data=capture();data['elements'][1].update(has_phases=False,created_phase_id=None)
    assert audit_scope(data,SOURCE)['phase_status']=='verified_single_effective_phase'


def test_omitted_class_cannot_hide_a_room_phase_requirement():
    data=capture();del data['elements'][1]['class']
    assert audit_scope(data,SOURCE)['phase_status']=='insufficient_evidence'
