"""Bounded, allowlisted native review evidence; never include source prose in ML input."""
import json
import math
import re


CRITERION_SECTIONS = {
    'D25':['sheets','viewports'], 'D26':['dimensions','annotations','views'],
    'D27':['tags','text_notes','annotations'], 'D28':['views','types','envelope'],
    'D29':['views','levels','doors','stairs'], 'D30':['schedules','doors','rooms'],
    'D31':['sheets','views','schedules'], 'M29':['levels','rooms','views'],
    'M30':['envelope','warnings'], 'M31':['doors','rooms'], 'M32':['stairs','warnings'],
    'M33':['types','envelope','doors'], 'M34':['views','warnings'],
}
SECTIONS = {name for names in CRITERION_SECTIONS.values() for name in names}
IDS = set(('element_id category_id type_id level_id owner_view_id host_id sheet_id view_id '
           'generating_level_id template_id primary_view_id phase_id from_room_id to_room_id '
           'created_phase_id demolished_phase_id design_option_id base_level_id top_level_id '
           'parameter_id family_id family_category_id material_id').split())
NUMERIC = set(('width_mm height_mm sill_height_mm clear_opening_width_mm elevation_mm project_elevation_mm '
               'base_elevation_mm top_elevation_mm base_offset_mm top_offset_mm riser_height_mm tread_depth_mm '
               'area_m2 text_size_mm value_internal rotation_rad scale field_id actual_riser_count desired_riser_count '
               'segment_count segment_override_count field_count filter_count body_row_count body_column_count '
               'body_cell_population body_cells_scanned populated_cells_in_scanned_scope body_cells_omitted '
               'titleblock_count viewport_overlap_pair_count viewport_outside_sheet_count dimension_count '
               'text_note_count tag_count orphan_tag_count character_count riser_count tread_count instance_count '
               'is_building_story population_count omitted_count physical_element_count geometry_descriptor_count '
               'geometry_read_error_count document_save_number').split())
FLAGS = set(('has_value_override has_prefix_suffix is_orphaned has_leader is_itemized hidden calculated '
             'has_name has_number hand_flipped facing_flipped mirrored crop_active join_allowed_start '
             'join_allowed_end has_geometry native_stairs_api_available is_in_place population_available').split())
CONTAINERS = set(('bounds_mm crop_bounds_mm label_bounds_mm min_mm max_mm origin_mm basis_x basis_y basis_z '
                  'placement_mm position_mm direction hand_direction facing_direction view_direction outline_mm '
                  'box_min_mm box_max_mm offset_mm view_range dependent_view_ids viewport_ids titleblocks '
                  'schedule_instance_ids placed_sheet_ids section_reference_ids elevation_reference_ids '
                  'callout_reference_ids referenced_element_ids tagged_element_ids fields boundary_element_ids '
                  'landing_ids railing_ids runs warning_ids warning_element_ids joined_element_ids material_ids '
                  'compound_layers failing_element_ids additional_element_ids element_ids').split())
VIEW_TYPES = set(('Undefined FloorPlan CeilingPlan Elevation ThreeD Schedule DrawingSheet ProjectBrowser '
                  'Report Rendering Legend AreaPlan Section Detail DraftingView CostReport LoadsReport PresureLossReport '
                  'ColumnSchedule PanelSchedule Walkthrough EngineeringPlan Internal SystemsAnalysisReport').split())
ENUMS = {
    'view_type':VIEW_TYPES, 'native_class':{'Wall','Floor','RoofBase','FootPrintRoof','ExtrusionRoof','WallType','FloorType','RoofType','FamilySymbol'},
    'rotation':{'None','Clockwise','Counterclockwise','UpsideDown'},
    'orientation':{'Horizontal','Vertical','AnyModelDirection'},
    'field_type':{'Instance','ElementType','Count','ViewBased','Formula','Percentage','Room','Space','Material','ProjectInfo','FromRoom','ToRoom','RevitLinkInstance','RevitLinkType','StructuralMaterial','Analytical'},
    'function':{'None','Structure','Substrate','Insulation','Finish1','Finish2','Membrane','StructuralDeck','Variable'},
    'plane':{'TopClipPlane','CutPlane','BottomClipPlane','ViewDepthPlane','UnderlayBottom','UnderlayTop'},
    'severity':{'None','Warning','Error','DocumentCorruption'},
    'clear_opening_status':{'not_exposed_by_builtin_parameter'},
    'swing_evidence':{'orientation_only_swing_arc_not_measured'},
    'geometry_gap_check':{'not_performed_bbox_is_not_clash_or_contact_evidence'},
    'label_bounds_status':{'native_empty_outline'},
}
LIMITATIONS = [
    'Native samples support delegated review; they do not award manual points or verify design compliance.',
    'Fields ending _mm use mm, _m2 use m2; value_internal retains native units (feet/radians). Bounds and viewport overlaps are screening evidence, not verified contacts.',
    'Coverage and omitted counts apply to the stated population. Door nominal dimensions do not establish clear opening or swing clearance.',
]


def _require(value, message='Invalid bounded manual evidence'):
    if not value:
        raise ValueError(message)


def _count(value):
    _require(type(value) is int and 0 <= value <= 100_000_000)
    return value


def _number(value):
    _require(type(value) in (int,float) and math.isfinite(value) and abs(value) <= 1e16)
    return value


def _empty_label_outline(value):
    if not isinstance(value,list) or len(value)!=2 or any(not isinstance(point,list) or len(point)!=3 for point in value):
        return False
    # Revit's empty Outline uses +/-1e30 internal feet, converted by this extractor to +/-3.048e32 mm.
    return (all(type(v) in (int,float) and math.isfinite(v) and (abs(v)<=1e16 or math.isclose(abs(v),3.048e32,rel_tol=1e-12)) for point in value for v in point)
            and all(math.isclose(value[0][i],3.048e32,rel_tol=1e-12) and math.isclose(value[1][i],-3.048e32,rel_tol=1e-12) for i in (0,1)))


def _array(value, depth):
    _require(depth <= 10)
    if value is None:
        return None
    if isinstance(value, list):
        _require(len(value) <= 200)
        return [_array(item,depth+1) for item in value]
    if isinstance(value, dict):
        return _section(value,depth+1) if 'samples' in value else _sample(value,depth+1)
    if type(value) is str:
        _require(bool(re.fullmatch(r'-?[0-9]{1,19}',value)))
        return value
    return _number(value)


def _sample(value, depth=0):
    _require(isinstance(value,dict) and len(value) <= 200 and depth <= 10)
    safe={}
    for key,item in value.items():
        if key in IDS:
            _require(item is None or isinstance(item,str) and bool(re.fullmatch(r'-?[0-9]{1,19}',item)))
            safe[key]=item
        elif key in NUMERIC:
            safe[key]=None if item is None else _number(item)
        elif key in FLAGS:
            _require(item is None or type(item) is bool)
            safe[key]=item
        elif key=='label_bounds_mm' and _empty_label_outline(item):
            safe[key]=None
            safe['label_bounds_status']='native_empty_outline'
        elif key in CONTAINERS:
            safe[key]=_array(item,depth+1)
        elif key in ENUMS:
            if item is None or isinstance(item,str) and item in ENUMS[key]:
                safe[key]=item
        elif key=='failure_definition_guid':
            _require(isinstance(item,str) and bool(re.fullmatch(r'[a-fA-F0-9-]{36}',item)))
            safe[key]=item
    return safe


def _section(value, depth=0):
    _require(isinstance(value,dict) and depth <= 10)
    fields=('population_count','scanned_count','sample_limit','read_error_count','captured_count','omitted_count')
    counts={key:_count(value.get(key)) for key in fields}
    pop,scan,limit,errors,captured,omitted=(counts[key] for key in fields)
    samples=value.get('samples');complete=value.get('complete')
    _require(1 <= limit <= 200 and isinstance(samples,list) and len(samples)==captured
             and captured <= scan <= min(limit,pop) and errors <= max(1,scan)
             and omitted==pop-captured and type(complete) is bool
             and complete==(scan==pop and errors==0))
    summary=value.get('summary',{})
    _require(isinstance(summary,dict) and len(summary)<=200)
    safe_summary={key:(_number(item) if type(item) is not bool else item) for key,item in summary.items()
                  if key in NUMERIC or key in FLAGS or key.startswith('count_') and key[6:] in VIEW_TYPES}
    return {**counts,'complete':complete,'summary':safe_summary,'samples':[_sample(item,depth+1) for item in samples]}


def sanitize_manual_evidence(value):
    if value is None:
        return None
    _require(isinstance(value,dict) and value.get('schema')=='bim_insight_revit65_manual_evidence_v1')
    _require(len(json.dumps(value,ensure_ascii=False,allow_nan=False)) <= 8_000_000)
    # The additive extractor may fail independently of the 52 automatic rules.
    if value.get('sections')=={} and value.get('criterion_sections')=={} and value.get('identity')=={}:
        return None
    _require(value.get('criterion_sections')==CRITERION_SECTIONS)
    sections=value.get('sections')
    _require(isinstance(sections,dict) and set(sections)==SECTIONS)
    identity=value.get('identity',{})
    _require(isinstance(identity,dict))
    safe_identity={key:_count(identity[key]) for key in ('physical_element_count','geometry_descriptor_count','geometry_read_error_count','document_save_number') if key in identity}
    for key in ('physical_unique_id_sha256','geometry_placement_sha256'):
        if key in identity:
            _require(isinstance(identity[key],str) and bool(re.fullmatch(r'[a-f0-9]{64}',identity[key])))
            safe_identity[key]=identity[key]
    return {'schema':value['schema'],'identity':safe_identity,'criterion_sections':CRITERION_SECTIONS,
            'sections':{name:_section(section) for name,section in sections.items()},'limitations':list(LIMITATIONS)}


def feedback_manual_evidence(value, identifiers):
    if value is None:
        return None
    safe=sanitize_manual_evidence(value)
    if safe is None:
        return None
    result={}
    for identifier in identifiers:
        if identifier in CRITERION_SECTIONS:
            result[identifier]={}
            for name in CRITERION_SECTIONS[identifier]:
                section=safe['sections'][name]
                # Raw bounded native samples remain in the report. A prompt carries at most two per section.
                samples=[]
                for raw in section['samples'][:2]:
                    sample={key:item for key,item in raw.items() if key in IDS or key in NUMERIC or key in FLAGS or key in ENUMS}
                    # Preserve relationship population counts without copying potentially large nested ID/sample lists.
                    for key,item in raw.items():
                        if isinstance(item,dict) and key in CONTAINERS and 'population_count' in item:
                            sample[key]={field:item[field] for field in ('population_count','captured_count','omitted_count','complete') if field in item}
                    samples.append(sample)
                result[identifier][name]={**{key:section[key] for key in ('population_count','scanned_count','captured_count','omitted_count','read_error_count','complete','summary')},
                                          'prompt_sample_count':len(samples),'samples':samples}
    return result or None
