"""Real files and reports exercise capture admission; no Revit launch or model validation."""
import copy
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path

import pytest
from pypdf import PdfWriter
from test_revit65 import candidate
from test_revit_manual_evidence import evidence_block
from backend.app.revit_plan import load_template_profile,TEMPLATE_GUID


def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value),encoding='utf-8')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(pack,*,structured_only=False):
    module_name='backend.research.revit65_capture_evidence'
    assert importlib.util.find_spec(module_name) is not None, 'Native capture evidence verifier is not implemented'
    return importlib.import_module(module_name).verify_capture(pack['state_path'],pack['job'],structured_only=structured_only)


@pytest.fixture
def pack(tmp_path,candidate):
    baseline=copy.deepcopy(candidate);baseline['manual_evidence']=evidence_block()
    identity=baseline['manual_evidence']['identity']
    identity.update(geometry_placement_sha256='c'*64,geometry_read_error_count=0)
    sections=baseline['manual_evidence']['sections']
    levels=[{'element_id':i,'elevation_mm':z,'project_elevation_mm':z,'is_building_story':flag} for i,z,flag in [('101',0,1),('102',3000,1),('103',6000,0)]]
    def section(samples):return {'population_count':len(samples),'scanned_count':len(samples),'sample_limit':40,'read_error_count':0,'complete':True,'captured_count':len(samples),'omitted_count':0,'summary':{},'samples':samples}
    sections['levels']=section(levels)
    sections['views']=section([{'element_id':'123','view_type':'FloorPlan'}])
    sections['sheets']=section([{'element_id':'201'}])
    source=tmp_path/'original.rvt';source.write_bytes(b'fixture-original-not-a-native-Revit-model')
    baseline['source']['sha256']=sha(source)
    baseline_path=tmp_path/'baseline.json';save(baseline_path,baseline)
    old_render=tmp_path/'baseline-renders.json'
    save(old_render,{'population_by_kind':{'FloorPlan':1,'DrawingSheet':1}})
    run=tmp_path/'work';private=run/'private';private.mkdir(parents=True)
    rvt=private/'assignment-working-copy-2027.rvt';rvt.write_bytes(b'fixture-marked-copy-not-a-native-Revit-model')
    raw=copy.deepcopy(baseline);raw['source'].update(file_name=rvt.name,sha256=sha(rvt))
    profile,digest=load_template_profile()
    raw['assignment_context']={'schema':'bim_insight_assignment_template_v1','template_id':profile['id'],'template_version':profile['version'],'template_sha256':digest,'marker_guid':TEMPLATE_GUID,'source_sha256':sha(rvt),'present':True,'building_story_level_ids':['101','102'],'roof_level_id':'103'}
    report=private/'report.json';save(report,raw)
    renders=run/'renders';renders.mkdir()
    exports=[]
    for view_id,kind in [('123','FloorPlan'),('201','DrawingSheet')]:
        file=renders/(view_id+'.png');file.write_bytes(b'fixture-export-'+view_id.encode())
        exports.append({'view_id':view_id,'view_type':kind,'status':'exported','file':file.name,'sha256':sha(file)})
    pdf=renders/'sheets.pdf';writer=PdfWriter();writer.add_blank_page(100,100);writer.write(pdf)
    manifest={'schema':'bim_insight_revit65_native_renders_v1','anonymized':False,'sanitized_copy':False,'source_is_private_sanitized_copy':False,'requires_visual_privacy_review':True,'population_by_kind':{'FloorPlan':1,'DrawingSheet':1},'selected_view_count':2,'max_views_per_kind':10,'exports':exports,'pdf':{'status':'exported','file':pdf.name,'sha256':sha(pdf),'sheet_ids':['201']}}
    manifest_path=renders/'renders.json';save(manifest_path,manifest)
    state={'status':'captured','stage':'finished','original_unchanged':True,'snapshot_unchanged_after_close':True,'source_sha256':sha(source),'run_directory':str(run),'report_path':str(report),'snapshot_path':str(rvt),'render_manifest':str(manifest_path),'physical_signature_match':True,'sanitized_copy':False}
    state_path=run/'capture-result.json';save(state_path,state)
    job={'model_id':'27','source_path':str(source),'source_sha256':sha(source),'original_path':str(source),'original_sha256':sha(source),'baseline_report_path':str(baseline_path),'baseline_report_sha256':sha(baseline_path),'baseline_render_manifest':str(old_render),'baseline_render_manifest_sha256':sha(old_render),'building_story_level_ids':['101','102'],'roof_level_id':'103','original_building_story_flag_count':2,'expected_identity':{k:identity[k] for k in ['physical_unique_id_sha256','geometry_placement_sha256']}}
    return locals()


def test_complete_private_capture_requires_valid_source_roles_all_exports_and_pdf(pack):
    result=verify(pack)
    assert result['status']=='captured' and result['png_count']==2 and result['pdf_pages']==1
    assert result['exact_roles_verified'] and result['individual_level_flags_unchanged'] and result['all_52_machine_results_unchanged']


@pytest.mark.parametrize('kind',['all_failed','one_failed','missing_png','bad_png_hash','zero_exports','pdf_failed','missing_pdf','pdf_wrong_sheet','pdf_wrong_pages','escaped_png','dropped_printable_kind'])
def test_incomplete_or_mismatched_render_evidence_never_becomes_captured(pack,kind):
    m=pack['manifest']
    if kind=='all_failed':
        for e in m['exports']:e.update(status='failed')
        m['pdf']={'status':'failed'}
    elif kind=='one_failed':m['exports'][0]['status']='failed'
    elif kind=='missing_png':(pack['renders']/m['exports'][0]['file']).unlink()
    elif kind=='bad_png_hash':m['exports'][0]['sha256']='0'*64
    elif kind=='zero_exports':m['exports']=[];m['selected_view_count']=0
    elif kind=='pdf_failed':m['pdf']={'status':'failed'}
    elif kind=='missing_pdf':pack['pdf'].unlink()
    elif kind=='pdf_wrong_sheet':m['pdf']['sheet_ids']=['999']
    elif kind=='pdf_wrong_pages':
        writer=PdfWriter();writer.add_blank_page(100,100);writer.add_blank_page(100,100);writer.write(pack['pdf']);m['pdf']['sha256']=sha(pack['pdf'])
    elif kind=='escaped_png':m['exports'][0]['file']='../outside.png'
    elif kind=='dropped_printable_kind':m['population_by_kind']={'FloorPlan':1};m['exports']=m['exports'][:1];m['selected_view_count']=1
    save(pack['manifest_path'],m)
    assert verify(pack)['status']=='partial_render_evidence'


@pytest.mark.parametrize('kind',['wrong_story','wrong_roof','swapped_flags','changed_fact','changed_machine_row','changed_geometry'])
def test_marker_presence_and_aggregate_flags_cannot_hide_source_changes(pack,kind):
    raw=pack['raw']
    if kind=='wrong_story':raw['assignment_context']['building_story_level_ids']=['101','103'];raw['assignment_context']['roof_level_id']='102'
    elif kind=='wrong_roof':raw['assignment_context']['roof_level_id']='999'
    elif kind=='swapped_flags':
        levels=raw['manual_evidence']['sections']['levels']['samples'];levels[0]['is_building_story']=0;levels[2]['is_building_story']=1
    elif kind=='changed_fact':next(iter(raw['facts'].values()))['detail']='Changed source fact'
    elif kind=='changed_machine_row':next(r for r in raw['results'] if r['mode']=='automatic')['explanation']='Changed source result'
    elif kind=='changed_geometry':raw['manual_evidence']['identity']['geometry_placement_sha256']='d'*64
    save(pack['report'],raw)
    with pytest.raises(ValueError):verify(pack)


def test_background_marker_capture_does_not_claim_renders(pack):
    pack['state'].pop('render_manifest');pack['state'].pop('physical_signature_match');pack['state'].pop('sanitized_copy')
    save(pack['state_path'],pack['state'])
    result=verify(pack,structured_only=True)
    assert result['status']=='captured' and result['png_count']==0 and result['pdf_status']=='not_requested'


def test_zero_native_sheets_makes_pdf_inapplicable_not_missing(pack):
    pack['baseline']['manual_evidence']['sections']['sheets'].update(population_count=0,scanned_count=0,captured_count=0,samples=[])
    pack['raw']['manual_evidence']['sections']['sheets']=copy.deepcopy(pack['baseline']['manual_evidence']['sections']['sheets'])
    save(pack['baseline_path'],pack['baseline']);save(pack['report'],pack['raw']);pack['job']['baseline_report_sha256']=sha(pack['baseline_path'])
    save(pack['old_render'],{'population_by_kind':{'FloorPlan':1}});pack['job']['baseline_render_manifest_sha256']=sha(pack['old_render'])
    m=pack['manifest'];m.update(population_by_kind={'FloorPlan':1},exports=m['exports'][:1],selected_view_count=1,pdf=None);save(pack['manifest_path'],m)
    result=verify(pack)
    assert result['status']=='captured' and result['pdf_status']=='not_applicable_no_sheets'
