"""Independent score calculations on private native rows, not independent human ground truth."""
from collections import Counter
import math
import re


class Unavailable(ValueError):
    pass


class NativeReadError(ValueError):
    pass


KINDS={'floor_plans':'FloorPlan','ceiling_plans':'CeilingPlan','elevations':'Elevation',
       'sections':'Section','three_d':'ThreeD','details':'Detail'}
DRAWING={'FloorPlan','CeilingPlan','Elevation','Section','Detail'}


def reference_for_definition(definition,raw,source_sha256,*,allowed_scales,level_tolerance_mm):
    if (not isinstance(raw,dict) or raw.get('schema')!='bim_insight_revit65_private_audit_inputs_v1'
            or not isinstance(source_sha256,str) or not re.fullmatch('[0-9a-f]{64}',source_sha256)
            or raw.get('source_sha256')!=source_sha256 or {'facts','results','criteria'}.intersection(raw)):
        raise ValueError('Reference requires source-bound raw observations without engine predictions.')
    result={'can_check':False,'expected_status':None,'expected_points':None,'value':None,
            'population':None,'evidence_ids':[],'reason':None}

    def table(name):
        data=raw.get('tables',{}).get(name)
        if not isinstance(data,dict):raise Unavailable('missing_table:'+name)
        if data.get('read_error') is not None:raise NativeReadError('native_table_read_error:'+name)
        rows=data.get('rows')
        if (not isinstance(rows,list) or any(not isinstance(r,dict) for r in rows)
                or any(type(data.get(k)) is not int or data[k]!=len(rows) for k in ('population_count','scanned_count'))
                or type(data.get('omitted_count')) is not int or data['omitted_count']!=0):raise Unavailable('partial_table:'+name)
        ids=[r.get('element_id') for r in rows]
        if (any(not isinstance(i,str) or not re.fullmatch('[0-9]+',i) for i in ids)
                or len(set(ids))!=len(ids) or any(not isinstance(r.get('errors'),dict) for r in rows)):
            raise Unavailable('invalid_native_rows:'+name)
        return rows

    def field(row,key):
        if key in row['errors']:raise NativeReadError('native_field_read_error:'+key)
        if key not in row:raise Unavailable('missing_native_field:'+key)
        return row[key]

    def finite(value):
        if type(value) not in (int,float) or not math.isfinite(value):raise Unavailable('invalid_native_measurement')
        return value

    def boolean(row,key):
        value=field(row,key)
        if type(value) is not bool:raise Unavailable('invalid_native_boolean:'+key)
        return value

    def identifier(row,key):
        value=field(row,key)
        if value is not None and (not isinstance(value,str) or not re.fullmatch('[0-9]+',value)):
            raise Unavailable('invalid_native_reference:'+key)
        return value

    def normalize(value):
        if value is None:return ''
        if not isinstance(value,str):raise Unavailable('invalid_native_label')
        return ' '.join(value.split()).upper()

    def invalid(rows,predicate):
        return sum(bool(predicate(r)) for r in rows),len(rows),[r['element_id'] for r in rows]

    def count(rows):return len(rows),1,[r['element_id'] for r in rows]

    def measured(metric):
        if metric=='units.length_mm':
            if raw.get('units_read_error'):raise NativeReadError('native_units_unreadable')
            if any(not isinstance(raw.get(k),str) or not raw[k] for k in ('length_unit_type_id','millimeters_unit_type_id')):raise Unavailable('missing_native_units')
            return int(raw['length_unit_type_id']==raw['millimeters_unit_type_id']),1,[]
        if metric.startswith('views.'):
            views=table('views');suffix=metric.split('.')[1]
            if suffix in KINDS:return count([v for v in views if field(v,'view_type')==KINDS[suffix]])
            if suffix=='plans_without_level':return invalid([v for v in views if field(v,'view_type') in ('FloorPlan','CeilingPlan')],lambda v:identifier(v,'generating_level_id') is None)
            if suffix=='invalid_scales':return invalid([v for v in views if field(v,'view_type') in DRAWING],lambda v:field(v,'scale') not in allowed_scales)
        simple={'sheets.count':'sheets','levels.count':'levels','grids.count':'grids','walls.count':'walls',
                'floors.count':'floors','roofs.count':'roofs','doors.count':'doors','windows.count':'windows',
                'stairs.count':'stairs','rooms.count':'rooms','ceilings.count':'ceilings',
                'links.revit_instances':'revit_links','links.cad_instances':'cad_links','warnings.count':'warnings'}
        if metric in simple:
            value,population,ids=count(table(simple[metric]))
            return value,population,[] if metric=='warnings.count' else ids
        if metric.startswith('sheets.'):
            rows=table('sheets');suffix=metric.split('.')[1]
            if suffix=='without_titleblock':return invalid(rows,lambda r:field(r,'titleblock_count')==0)
            if suffix=='blank_labels':return invalid(rows,lambda r:not normalize(field(r,'number')) or not normalize(field(r,'name')))
            if suffix=='duplicate_names':
                names=Counter(normalize(field(r,'name')) for r in rows)
                return invalid(rows,lambda r:names[normalize(field(r,'name'))]>1)
        if metric.startswith('placed.'):
            sheets={r['element_id'] for r in table('sheets')}
            if metric=='placed.schedules':
                scheduled={r['element_id'] for r in table('schedules')}
                used={field(r,'schedule_id') for r in table('schedule_placements') if field(r,'owner_view_id') in sheets}
                return len(scheduled&used),1,sorted(scheduled&used)
            used={field(r,'view_id') for r in table('viewports') if field(r,'sheet_id') in sheets}
            return count([r for r in table('views') if field(r,'view_type')==KINDS[metric.split('.')[1]] and r['element_id'] in used])
        if metric.startswith('schedules.'):
            category=raw['category_ids'][metric.split('.')[1]]
            return count([r for r in table('schedules') if field(r,'category_id')==category])
        if metric.startswith('annotations.'):
            view_ids={r['element_id'] for r in table('views') if field(r,'view_type') in DRAWING}
            suffix=metric.split('.')[1]
            name={'dimensions':'dimensions','text_notes':'text_notes','tags':'tags','orphan_tags':'tags'}[suffix]
            rows=[r for r in table(name) if field(r,'owner_view_id') in view_ids]
            if suffix=='orphan_tags':return invalid(rows,lambda r:boolean(r,'is_orphaned'))
            return count(rows)
        if metric=='levels.building_story_count':
            rows=table('levels')
            if any(field(r,'is_building_story') is None for r in rows):raise NativeReadError('native_building_story_flag_unavailable')
            if any(type(field(r,'is_building_story')) is not int for r in rows):raise Unavailable('invalid_native_building_story_flag')
            if any(field(r,'is_building_story') not in (0,1) for r in rows):raise NativeReadError('native_building_story_flag_unavailable')
            return sum(field(r,'is_building_story')==1 for r in rows),1,[r['element_id'] for r in rows]
        if metric=='levels.duplicate_elevations':
            rows=table('levels');elevations={r['element_id']:finite(field(r,'project_elevation_internal')) for r in rows}
            return invalid(rows,lambda r:any(i!=r['element_id'] and abs(z-elevations[r['element_id']])*304.8<=level_tolerance_mm for i,z in elevations.items()))
        if metric.startswith('rooms.'):
            rows=table('rooms');suffix=metric.split('.')[1]
            if suffix=='nonpositive_area':return invalid(rows,lambda r:finite(field(r,'area_internal'))<=0)
            if suffix=='blank_numbers':return invalid(rows,lambda r:not normalize(field(r,'number')))
            if suffix=='duplicate_numbers':
                numbers=Counter(normalize(field(r,'number')) for r in rows)
                return invalid(rows,lambda r:numbers[normalize(field(r,'number'))]>1)
        if metric in ('doors.invalid_host','windows.invalid_host'):
            return invalid(table(metric.split('.')[0]),lambda r:identifier(r,'host_id') is None)
        if metric=='openings.nonpositive_sizes':
            rows=table('doors')+table('windows')
            def bad_size(r):
                width,height=finite(field(r,'width_internal')),finite(field(r,'height_internal'))
                return width<=0 or height<=0
            return invalid(rows,bad_size)
        if metric.startswith('walls.'):
            rows=table('walls');suffix=metric.split('.')[1]
            if suffix=='invalid_base_level':return invalid(rows,lambda r:not boolean(r,'base_is_level'))
            if suffix=='nonpositive_height':return invalid(rows,lambda r:finite(field(r,'z_span_internal'))<=0)
            if suffix=='nonpositive_width':return invalid(rows,lambda r:finite(field(r,'width_internal'))<=0)
        if metric=='floors.nonpositive_area':return invalid(table('floors'),lambda r:finite(field(r,'area_internal'))<=0)
        if metric=='elements.unassigned_materials':
            return invalid(table('walls')+table('floors')+table('roofs'),lambda r:len(field(r,'material_ids'))==0)
        if metric=='families.in_place':return invalid(table('family_instances'),lambda r:boolean(r,'is_in_place'))
        raise Unavailable('unsupported_metric:'+metric)

    try:
        value,population,ids=measured(definition['metric'])
        result.update(can_check=True,value=value,population=population,evidence_ids=ids)
        if population<definition['minimum_population']:return {**result,'expected_status':'not_assessable','reason':'below_minimum_population'}
        threshold=definition['threshold']
        passed={'minimum':value>=threshold,'maximum':value<=threshold,'equal':value==threshold}[definition['comparison']]
        return {**result,'expected_status':'passed' if passed else 'failed','expected_points':definition['max_points'] if passed else 0}
    except NativeReadError as error:
        return {**result,'can_check':True,'expected_status':'not_assessable','reason':str(error)}
    except (Unavailable,KeyError,TypeError,ValueError) as error:
        return {**result,'reason':str(error) or type(error).__name__}
