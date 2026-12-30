import json
from pathlib import Path

from backend.research import revit65_fault_oracle as oracle

PROFILE = json.loads((Path(__file__).resolve().parents[1] / 'app' / 'revit65-profile.json').read_text(encoding='utf-8'))
ALIAS = 'TRAIN-XX'


def _status(code, value):
    rule = next(c for c in PROFILE['criteria'] if c['id'] == code)
    if value is None:
        return 'not_assessable'
    ok = {'minimum': value >= rule['threshold'], 'maximum': value <= rule['threshold'], 'equal': value == rule['threshold']}[rule['comparison']]
    return 'passed' if ok else 'failed'


def _report(values):
    return {'results': [{'id': c['id'], 'measured': values.get(c['id'], 0 if c['comparison'] == 'maximum' else c['threshold']),
                         'status': _status(c['id'], values.get(c['id'], 0 if c['comparison'] == 'maximum' else c['threshold']))}
                        for c in PROFILE['criteria'] if c['mode'] == 'automatic']}


PRACTICE = {'D01': 2, 'D02': 2, 'D03': 4, 'D04': 2, 'D11': 2, 'D12': 4, 'D13': 2, 'D08': 0, 'D10': 0, 'D24': 0,
            'M04': 4, 'M17': 0, 'M19': 0, 'M28': 0, 'M03': 4, 'M18': None}
FAULT = {'D01': 1, 'D02': 1, 'D03': 3, 'D04': 1, 'D11': 1, 'D12': 3, 'D13': 1, 'D08': 1, 'D10': 2, 'D24': 1,
         'M04': 3, 'M17': 2, 'M19': 2, 'M28': 2, 'M03': 5, 'M18': 0}


def _tables(dup_offset_ft=0.0):
    views = [{'view_type': t, 'name': f'{ALIAS} — {t} {i + 1}'} for t, n in oracle.KEPT_VIEWS.items() for i in range(n)]
    levels = [{'element_id': '1', 'project_elevation_internal': 0.0}, {'element_id': '2', 'project_elevation_internal': 10.0},
              {'element_id': '9', 'project_elevation_internal': dup_offset_ft}]
    return {'views': {'rows': views}, 'levels': {'rows': levels}}


CREATED = [{'kind': 'controlled_duplicate_level', 'element_id': '9'}]


def _run(fault_values, tables=None):
    group = oracle.evaluate_group(ALIAS, _report(PRACTICE), _report(fault_values), tables or _tables(), CREATED, PROFILE)
    return oracle.summarize([group])


def test_rule_matching_every_known_fault_scores_full_agreement():
    summary = _run(FAULT)
    assert summary['status_agreement'] == summary['fault_checks'] == len(oracle.FAULTS)
    assert summary['injected_failures'] == summary['detected_failures'] == 14
    assert summary['unchanged_status_same'] == summary['unchanged_checks'] and summary['false_alarms'] == 0
    assert summary['mismatches'] == []


def test_missed_fault_and_false_alarm_are_both_reported():
    values = {**FAULT, 'D10': 0, 'M05': 0}  # rule misses duplicate sheet names; walls flip to failed
    summary = _run(values)
    assert summary['detected_failures'] == 13
    assert summary['false_alarms'] == 1
    assert {r['criterion_id'] for r in summary['mismatches']} == {'D10', 'M05'}


def test_level_not_at_same_elevation_is_not_counted_as_an_injected_fault():
    # 50 mm away from level 1: no duplicate formed, so the rule must not flag M28.
    tables = _tables(dup_offset_ft=50 / oracle.FEET_TO_MM)
    summary = _run({**FAULT, 'M28': 0}, tables)
    assert summary['injected_failures'] == 13 and summary['detected_failures'] == 13
    assert summary['faults_not_realized'] == [{'criterion_id': 'M28', 'alias': ALIAS, 'status': 'passed'}]
    assert summary['mismatches'] == []


def test_surviving_original_view_raises_the_expected_count():
    tables = _tables()
    tables['views']['rows'].append({'view_type': 'FloorPlan', 'name': 'Original active plan'})
    summary = _run({**FAULT, 'D01': 2})  # without the surviving view, 2 plans would be a missed deletion
    assert any(r['criterion_id'] == 'D01' for r in summary['mismatches'])
    group = oracle.evaluate_group(ALIAS, _report(PRACTICE), _report({**FAULT, 'D01': 2}), tables, CREATED, PROFILE)
    d01 = next(r for r in group['faults'] if r['criterion_id'] == 'D01')
    assert d01['expected_value'] == 2 and d01['expected_status'] == 'passed' and d01['value_ok'] and not d01['injected']
