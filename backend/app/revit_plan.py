"""Versioned plan interchange and assignment-template checks, separate from rubric scores."""
import copy
import hashlib
import json
from pathlib import Path
import re
import sys

from .revit65_contract import ROOT


PLAN_PROFILE_ALIAS = 'BIM-ARCH-RVT2027-v1'
TEMPLATE_ID = 'BIM_INSIGHT_TWO_STORY_RVT2027_V1'
TEMPLATE_GUID = 'f40e4cd4-a0ef-4837-aad2-e867f4d01651'


def load_template_profile():
    path = ROOT/'revit-addin/template/bim-insight-two-story-v1.json'
    if getattr(sys, 'frozen', False) or not path.is_file():
        path = Path(__file__).with_name('bim-insight-two-story-v1.json')
    raw = path.read_bytes()
    profile = json.loads(raw)
    if profile.get('template_id',profile.get('id')) != TEMPLATE_ID or profile.get('template_version',profile.get('version')) != '1.0.0':
        raise ValueError('Unknown assignment template profile')
    return {**profile,'id':TEMPLATE_ID,'version':'1.0.0'}, hashlib.sha256(raw).hexdigest()


def normalize_plan_report(report):
    """2.1 exchange still needs the same format, locked rubric, source proofs and all 65 rows."""
    if not isinstance(report, dict):
        raise ValueError('Expected a report object')
    normalized = copy.deepcopy(report)
    if normalized.get('schema_version') == '2.1.0' and normalized.get('format') == 'bim_insight_revit_review_v1':
        normalized['schema_version'] = '2.2.0'
    return normalized


def assignment_conformance(raw, validated):
    state = {'plan_profile_alias': PLAN_PROFILE_ALIAS, 'template_id': TEMPLATE_ID,
             'input_schema_version': raw.get('schema_version'), 'template_verified': False,
             'scope_ready': False, 'physical_scope_verified': False, 'issues': []}
    context = raw.get('assignment_context')
    if not isinstance(context, dict) or context.get('present') is not True:
        state['issues'].append('template_marker_missing')
    else:
        try:
            profile, digest = load_template_profile()
            levels, roof = context.get('building_story_level_ids'), context.get('roof_level_id')
            valid_ids = (isinstance(levels, list) and len(levels) == 2 and len(set(levels)) == 2
                         and all(isinstance(i, str) and re.fullmatch(r'[1-9][0-9]{0,18}', i) for i in levels)
                         and isinstance(roof, str) and re.fullmatch(r'[1-9][0-9]{0,18}', roof)
                         and roof not in levels)
            state['template_verified'] = bool(valid_ids and all(context.get(k) == v for k, v in {
                'schema': 'bim_insight_assignment_template_v1', 'template_id': TEMPLATE_ID,
                'template_version': profile['version'], 'template_sha256': digest,
                'marker_guid': TEMPLATE_GUID, 'source_sha256': validated['source']['sha256']}.items()))
            state['template_sha256'] = digest
            if not state['template_verified']:
                state['issues'].append('template_marker_mismatch')
        except (OSError, ValueError, TypeError, KeyError):
            state['issues'].append('template_profile_unavailable')
    rows = {r['id']: r for r in validated['criteria']}
    # M01 still grades the original flag value; it does not control dataset/template admission.
    state['building_story_count'] = rows['M01']['measured']
    if rows['M03']['measured'] is None or rows['M03']['measured'] < 3:
        state['issues'].append('level_scope_unverified')
    # This is a research-scope indicator; scored mistakes never become class admission failures.
    state['scope_ready'] = state['template_verified'] and not state['issues']
    return state
