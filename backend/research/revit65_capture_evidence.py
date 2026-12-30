"""Verify private native capture files before admitting a marked working copy."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from backend.app.revit65_contract import validate_report
from backend.app.revit_plan import assignment_conformance
from pypdf import PdfReader

KINDS=('DrawingSheet','FloorPlan','CeilingPlan','Section','Elevation','ThreeD')


def _require(value,message):
    if not value:raise ValueError(message)


def _read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def _sha(path):
    with Path(path).open('rb') as file:return hashlib.file_digest(file,'sha256').hexdigest()


def _inside(value,root):
    path=Path(value).resolve()
    _require(path.is_file() and path.is_relative_to(root),'Capture file missing or outside its run directory')
    return path


def _export_file(root,row,extension):
    name=row.get('file')
    _require(isinstance(name,str) and name.endswith(extension) and not any(c in name for c in '/\\:\x00'),'Invalid export filename')
    path=_inside(root/name,root)
    _require(_sha(path)==row.get('sha256'),'Export file hash mismatch')
    return path


def _levels(report):
    section=report['manual_evidence']['sections']['levels']
    _require(section.get('complete') is True and section.get('omitted_count')==0 and section.get('read_error_count')==0,'Incomplete level evidence')
    return {r['element_id']:(r.get('elevation_mm'),r.get('project_elevation_mm'),r.get('is_building_story')) for r in section['samples']}


def _renders(state,baseline,job,root):
    manifest_path=_inside(state['render_manifest'],root);manifest=_read(manifest_path)
    _require(state.get('physical_signature_match') is True and state.get('sanitized_copy') is False,'Original private render source was not verified')
    _require(manifest.get('schema')=='bim_insight_revit65_native_renders_v1' and manifest.get('sanitized_copy') is False
             and manifest.get('source_is_private_sanitized_copy') is False and manifest.get('anonymized') is False
             and manifest.get('requires_visual_privacy_review') is True,'Private render metadata mismatch')
    previous_path=Path(job['baseline_render_manifest'])
    _require(_sha(previous_path)==job['baseline_render_manifest_sha256'],'Baseline render manifest changed')
    population=_read(previous_path)['population_by_kind']
    _require(manifest.get('population_by_kind')==population and manifest.get('max_views_per_kind')==10,'Printable view population or export limit changed')
    expected=Counter({kind:min(population.get(kind,0),10) for kind in KINDS if population.get(kind,0)})
    exports=manifest.get('exports',[])
    _require(expected and len(exports)==sum(expected.values())==manifest.get('selected_view_count'),'Requested view coverage is incomplete')
    allowed={kind:set() for kind in KINDS}
    for row in baseline['manual_evidence']['sections']['views']['samples']:
        if row.get('view_type') in allowed:allowed[row['view_type']].add(row['element_id'])
    allowed['DrawingSheet']={row['element_id'] for row in baseline['manual_evidence']['sections']['sheets']['samples']}
    seen=set();actual=Counter()
    for row in exports:
        kind=row.get('view_type');identifier=row.get('view_id')
        _require(row.get('status')=='exported' and kind in allowed and identifier in allowed[kind] and identifier not in seen,'PNG export failed, duplicated or references an unknown view')
        seen.add(identifier);actual[kind]+=1
        _export_file(manifest_path.parent,row,'.png')
    _require(actual==expected,'PNG view-kind coverage is incomplete')
    sheets=baseline['manual_evidence']['sections']['sheets']
    if sheets['population_count']==0:
        _require(not actual['DrawingSheet'] and manifest.get('pdf') is None,'Unexpected PDF/sheet export for a document with no sheets')
        return {'png_count':len(exports),'pdf_status':'not_applicable_no_sheets','pdf_pages':0}
    _require(sheets.get('complete') is True and sheets.get('omitted_count')==0,'Incomplete source sheet inventory')
    expected_sheets=sorted(allowed['DrawingSheet'],key=int)[:10]
    exported_sheets=[row['view_id'] for row in exports if row['view_type']=='DrawingSheet']
    pdf=manifest.get('pdf')
    _require(isinstance(pdf,dict) and pdf.get('status')=='exported','Requested PDF was not exported')
    ids=pdf.get('sheet_ids',[])
    _require(len(ids)==len(set(ids)) and set(ids)==set(expected_sheets)==set(exported_sheets),'PDF sheet coverage differs from the source selection')
    pdf_path=_export_file(manifest_path.parent,pdf,'.pdf')
    with pdf_path.open('rb') as file:
        pages=len(PdfReader(file).pages)
    _require(pages==len(expected_sheets),'PDF page count differs from the requested sheets')
    return {'png_count':len(exports),'pdf_status':'exported','pdf_pages':pages}


def verify_capture(state_path,job,*,structured_only=False):
    """A successful process is insufficient: prove bytes, roles, flags and outputs."""
    state=_read(state_path);root=Path(state['run_directory']).resolve()
    _require(state.get('status')=='captured' and state.get('stage')=='finished' and state.get('original_unchanged') is True
             and state.get('snapshot_unchanged_after_close') is True,'Native capture did not finish with stable source bytes')
    _require(_sha(job['source_path'])==job['source_sha256']==state.get('source_sha256')
             and _sha(job['original_path'])==job['original_sha256'],'Original/input RVT changed')
    baseline_path=Path(job['baseline_report_path'])
    _require(_sha(baseline_path)==job['baseline_report_sha256'],'Baseline report changed')
    baseline=_read(baseline_path);validate_report(baseline)
    _require(baseline['source']['sha256']==job['source_sha256'],'Baseline report and input RVT differ')
    raw=_read(_inside(state['report_path'],root));validated=validate_report(raw)
    _require(_sha(_inside(state['snapshot_path'],root))==raw['source']['sha256'],'Marked RVT does not match its report')
    context=raw.get('assignment_context',{})
    _require(assignment_conformance(raw,validated)['template_verified'] and context.get('building_story_level_ids')==job['building_story_level_ids']
             and context.get('roof_level_id')==job['roof_level_id'],'Assignment role IDs differ from the approved source roles')
    _require(_levels(raw)==_levels(baseline),'Individual source level elevations or Building Story flags changed')
    automatic=lambda report:[row for row in report['results'] if row['mode']=='automatic']
    _require(len(automatic(raw))==52 and automatic(raw)==automatic(baseline) and raw['facts']==baseline['facts'],'Automatic results or their measured facts changed')
    _require(all(row['points'] is None and row['status']=='manual_pending' for row in raw['results'] if row['mode']=='manual'),'Native capture contains unexpected manual grades')
    for key in ('physical_element_count','physical_unique_id_sha256','geometry_placement_sha256','geometry_read_error_count'):
        expected=baseline['manual_evidence']['identity'].get(key)
        _require(expected is not None and raw['manual_evidence']['identity'].get(key)==expected,'Physical source identity changed or is incomplete')
    result={'status':'captured','exact_roles_verified':True,'individual_level_flags_unchanged':True,'all_52_machine_results_unchanged':True,
            'measured_facts_unchanged':True,'physical_identity_unchanged':True,'source_bytes_verified':True,'png_count':0,'pdf_status':'not_requested','pdf_pages':0}
    if not structured_only:
        try:result.update(_renders(state,baseline,job,root))
        except (OSError,ValueError,KeyError,TypeError) as error:
            result.update(status='partial_render_evidence',render_error=str(error),pdf_status='incomplete_or_unverified')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state',type=Path,required=True);parser.add_argument('--jobs',type=Path,required=True)
    parser.add_argument('--model-id',required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--structured-only',action='store_true');args=parser.parse_args()
    jobs=[row for row in _read(args.jobs)['jobs'] if row['model_id']==args.model_id]
    _require(len(jobs)==1,'Expected one bound candidate job')
    result=verify_capture(args.state,jobs[0],structured_only=args.structured_only)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status']},ensure_ascii=False))
