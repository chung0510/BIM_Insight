import copy
import pytest
from backend.research.revit65_augmentation import require_train_lineage,numeric_fact_changed,filter_unique,select_balanced
from backend.tests.test_revit65 import candidate
from backend.app.revit65_contract import validate_report,load_profile
from backend.research.revit65_augmentation import make_candidate


def parent(**changes):
    return {'split':'train','group_id':'house-a','origin_sha256':'a'*64,'parent_source_sha256':'b'*64,
            'rights':{'status':'approved','anonymized':True,'allowed_uses':['training','evaluation']},**changes}


@pytest.mark.parametrize('split',['validation','test','calibration','development'])
def test_heldout_source_cannot_be_relabelled_as_train(split):
    with pytest.raises(ValueError,match='train group'):require_train_lineage(parent(split=split),{'house-a'},set())


@pytest.mark.parametrize('field',['origin_sha256','parent_source_sha256'])
def test_known_heldout_ancestor_is_rejected_even_with_train_label(field):
    item=parent();item[field]='f'*64
    with pytest.raises(ValueError,match='held-out'):require_train_lineage(item,{'house-a'},{'f'*64})


def test_unapproved_group_and_missing_rights_are_rejected():
    with pytest.raises(ValueError):require_train_lineage(parent(group_id='house-b'),{'house-a'},set())
    with pytest.raises(ValueError):require_train_lineage(parent(rights={}),{'house-a'},set())


def test_id_name_and_report_uuid_changes_do_not_create_a_new_case():
    before={'id':'1','facts':{'metric':{'value':2,'population':1,'complete':True,'evidence':[{'element_id':'10'}]}}}
    after=copy.deepcopy(before);after['id']='2';after['facts']['metric']['evidence']=[{'element_id':'99','name':'new wording'}]
    assert numeric_fact_changed(before,after,'metric')is False


@pytest.mark.parametrize('key,value',[('value',3),('population',0),('complete',False)])
def test_real_native_fact_or_missing_population_changes_are_detected(key,value):
    before={'facts':{'m':{'value':2,'population':1,'complete':True}}};after=copy.deepcopy(before);after['facts']['m'][key]=value
    assert numeric_fact_changed(before,after,'m')is True


def row(group,prompt,semantic,criterion='D01',status='passed'):
    return {'metadata':{'split':'train','group_id':group,'prompt_sha256':prompt,'semantic_change_sha256':semantic,
       'case_id':group+':'+prompt,'numeric_change_verified':True,'expert_accepted':False,'independent_test_eligible':False,'criterion_id':criterion},
       'automatic_rule':{'status':status}}


def test_existing_and_frozen_prompt_hashes_are_excluded():
    a,b=row('a','known','s1'),row('a','new','s2')
    accepted,rejected=filter_unique([a,b],{'known'})
    assert accepted==[b]and len(rejected)==1


def test_new_ids_cannot_duplicate_the_same_numeric_transition_within_parent():
    a,b=row('a','p1','same'),row('a','p2','same')
    accepted,rejected=filter_unique([a,b],set())
    assert accepted==[a]and rejected[0]['reason']=='duplicate_numeric_transition_within_parent'


def test_selection_covers_each_parent_instead_of_filling_from_one_house():
    pool=[row(g,f'{g}{i}',f's{g}{i}',criterion=f'D{i+1:02d}',status='failed'if i%2 else'passed')for g in ['a','b','c']for i in range(8)]
    chosen=select_balanced(pool,14,{'a','b','c'});counts={g:sum(r['metadata']['group_id']==g for r in chosen)for g in ['a','b','c']}
    assert sorted(counts.values())==[4,5,5]
    assert len({r['metadata']['prompt_sha256']for r in chosen})==14


def test_missing_native_group_or_insufficient_candidates_blocks_selection():
    with pytest.raises(ValueError):select_balanced([row('a','p1','s1')],148,{'a'})
    with pytest.raises(ValueError):select_balanced([row('a','p1','s1')],1,{'a','b'})


@pytest.mark.parametrize('field',['expert_accepted','independent_test_eligible'])
def test_ai_candidates_cannot_claim_expert_or_independent_test_eligibility(field):
    sample=row('a','p1','s1');sample['metadata'][field]=True
    with pytest.raises(ValueError):filter_unique([sample],set())


def case_arguments(candidate):
    profile,_=load_profile();after=copy.deepcopy(candidate);before=copy.deepcopy(candidate)
    before['facts']['views.floor_plans']['value']=7
    next(r for r in before['results']if r['id']=='D01')['measured']=7
    return {'normalized':validate_report(after),'before':before,'after':after,
            'definition':next(c for c in profile['criteria']if c['id']=='D01'),'parent':parent(),
            'state_name':'drawing_practice','report_sha256':'c'*64,'previous_report_sha256':'d'*64,'authorization_sha256':'e'*64,
            'verified_source_sha256':after['source']['sha256']}


def test_new_feedback_retains_machine_points_and_explicit_ai_provenance(candidate):
    args=case_arguments(candidate);result=make_candidate(**args)
    assert result['automatic_rule']['points']==2
    assert result['metadata']['label_provenance']=='ai_delegated'
    assert result['metadata']['expert_accepted']is False
    assert result['metadata']['train_eligible']is False
    assert result['metadata']['weak_label_training_authorized']is True
    assert result['proposal']['requires_review']is True
    assert 'points'not in result['proposal']and result['change']['before']['value']==7


def test_report_switching_cannot_attach_a_label_to_another_source(candidate):
    args=case_arguments(candidate);args['normalized']['source']['sha256']='f'*64
    with pytest.raises(ValueError,match='source bytes'):make_candidate(**args)


def test_altered_automatic_score_is_rejected_even_with_stale_normalization(candidate):
    args=case_arguments(candidate);args['after']['results'][0]['points']=0
    with pytest.raises(ValueError):make_candidate(**args)


def test_native_cases_without_actual_fact_change_are_not_counted(candidate):
    args=case_arguments(candidate);args['before']=copy.deepcopy(args['after']);args['before']['id']='f'*32
    with pytest.raises(ValueError,match='ID-only'):make_candidate(**args)


def test_controlled_augmentation_does_not_manufacture_manual_scores(candidate):
    args=case_arguments(candidate);profile,_=load_profile();args['definition']=next(c for c in profile['criteria']if c['id']=='M29')
    with pytest.raises(ValueError,match='manual'):make_candidate(**args)
