from collections import Counter
import hashlib

import pytest

from backend.research.revit65_corpus import group_buildings, assign_splits, canonical_proposal, verify_private_inventory


def model(identifier, ids, geometry=None):
    return {'model_id':identifier,'original_sha256':identifier*64,'identity':{},
            'private_inventory':{'physical_population_count':len(ids),'physical_omitted_count':0,'physical_read_error_count':0,
                                 'physical_descriptors':[{'unique_id_sha256':str(item),'geometry_descriptor':str((geometry or ids)[i])} for i,item in enumerate(ids)]}}


def test_variants_and_reset_guid_copies_stay_in_one_building():
    a=model('a',list(range(100)));b=model('b',list(range(90))+list(range(200,210)))
    c=model('c',list(range(500,600)),list(range(100)));d=model('d',list(range(900,1000)))
    result=group_buildings([a,b,c,d])
    assert result['model_groups']['a']==result['model_groups']['b']==result['model_groups']['c']
    assert result['model_groups']['d']!=result['model_groups']['a']
    assert {row['reason'] for row in result['matches']}=={'physical_unique_id_overlap','coarse_geometry_copy_candidate'}


def test_shared_template_ids_or_empty_models_do_not_join_unrelated_buildings():
    a=model('a',list(range(3))+list(range(100,200)));b=model('b',list(range(3))+list(range(300,400)))
    assert group_buildings([a,b,model('c',[]),model('d',[])])['group_count']==4


@pytest.mark.parametrize('version',[None,'','00000000-0000-0000-0000-000000000000','not-a-version-guid'])
def test_missing_legacy_document_version_does_not_merge_different_buildings(version):
    a=model('a',list(range(30)));b=model('b',list(range(100,130)))
    a['original_document_version_guid']=b['original_document_version_guid']=version
    result=group_buildings([a,b])
    assert result['group_count']==2 and not result['matches']


def test_real_document_version_still_catches_copies_with_reset_element_ids():
    a=model('a',list(range(30)));b=model('b',list(range(100,130)))
    a['original_document_version_guid']=b['original_document_version_guid']='46bf69f4-7676-46a1-8ae5-b8724de92caf'
    result=group_buildings([a,b])
    assert result['group_count']==1 and result['matches'][0]['reason']=='identical_original_document_version'


def test_incomplete_identity_is_not_treated_as_proof_of_independence():
    a=model('a',list(range(10)));a['private_inventory']['physical_omitted_count']=5
    result=group_buildings([a,model('b',list(range(100,110)))])
    assert result['unresolved_models']==['a']


def test_reset_guid_models_without_comparable_geometry_are_held_out_of_training():
    a=model('a',list(range(20)),['category|class|unavailable']*20)
    result=group_buildings([a,model('b',list(range(100,120)))])
    assert result['unresolved_models']==['a']


def test_split_assignment_is_deterministic_and_covers_all_three_partitions():
    groups=[f'building-{i}' for i in range(8)]
    a=assign_splits(groups);b=assign_splits(list(reversed(groups)))
    assert a==b
    assert Counter(a.values())=={'train':4,'validation':2,'test':2}
    with pytest.raises(ValueError):assign_splits(groups[:2])


def test_buildings_used_for_earlier_development_cannot_become_final_test():
    groups=[f'building-{i}' for i in range(8)]
    splits=assign_splits(groups,force_train=groups[:3])
    assert all(splits[group]=='train' for group in groups[:3])
    assert {'validation','test'} <= set(splits.values())
    with pytest.raises(ValueError):assign_splits(groups[:3],force_train=groups[:2])


@pytest.mark.parametrize('tamper',['source_path','population','geometry'])
def test_private_inventory_cannot_be_swapped_or_detached_from_native_report(tmp_path,tamper):
    descriptor='category|Wall|0,0,0,1000,1000,3000'
    state={'snapshot_path':str(tmp_path/'source.rvt')}
    report={'manual_evidence':{'identity':{'physical_element_count':1,'geometry_placement_sha256':hashlib.sha256((descriptor+'\n').encode()).hexdigest()}}}
    inventory={'schema':'bim_insight_revit65_private_inventory_v1','source_path':state['snapshot_path'],
               'physical_population_count':1,'physical_omitted_count':0,'physical_read_error_count':0,
               'physical_descriptors':[{'unique_id_sha256':'a'*64,'geometry_descriptor':descriptor}]}
    verify_private_inventory(state,report,inventory)
    if tamper=='source_path':inventory['source_path']=str(tmp_path/'another.rvt')
    elif tamper=='population':inventory['physical_population_count']=2
    else:inventory['physical_descriptors'][0]['geometry_descriptor']='changed'
    with pytest.raises(ValueError):verify_private_inventory(state,report,inventory)
