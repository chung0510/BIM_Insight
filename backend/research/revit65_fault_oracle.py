"""Measure the 65-criterion rule against faults whose effect is known in advance.

Each of the 10 train buildings has two native Revit states made by
.local/revit65-train148-20261214/native-source/TrainingAugmentation.cs:
drawing_practice (P) and controlled_fault (F, built from P). The fault step
performs fixed, known edits. The expected outcome below is derived from that
code, not from the rule, so agreement is an independent check of extraction
and scoring for these criteria:

  * delete generated views, keeping 1 FloorPlan, 1 CeilingPlan, 3 Elevation,
    1 Section (originals were already removed in P; checked on the audit table)
  * set scale 1:75 on the first drawing view (75 is not an allowed scale)
  * delete the title block of the first sheet; give two sheets the same name
  * add 2 unplaced Rooms with the same number
  * add 1 Level at the elevation of the lowest Level (Building Story off);
    the generator used Level.Elevation, which can differ from the project
    elevation, so whether a duplicate really formed is checked on the raw
    audit Level table (tolerance from the profile) and the expectation follows
  * delete 1 of the 4 generated grids (original grids were removed in P)

Criteria that no fault edit touches must keep their status and measured value
(false-alarm check). M11 and M26 are excluded: unplaced Rooms and new warnings
may legitimately change them, so no firm expectation exists. M18 is expected to
keep its blank-number count (the new Rooms are numbered); with no Room before,
the count becomes 0.

Limits: synthetic faults on 10 train buildings, the same edit set each time,
16 of 52 automatic criteria with an expected change, no manual criterion. This is not
accuracy on real student submissions.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

GENERATOR = 'TrainingAugmentation.cs (controlled_fault step)'

# Views kept per type after the fault step (`keep` in the generator).
KEPT_VIEWS = {'FloorPlan': 1, 'CeilingPlan': 1, 'Elevation': 3, 'Section': 1}

# criterion -> (expected F status, kind of value check, value spec, why)
FAULTS = {
    'D01': ('failed', 'exact_views', 'FloorPlan', 'Xóa mặt bằng, chỉ giữ 1'),
    'D02': ('failed', 'exact_views', 'CeilingPlan', 'Xóa mặt bằng trần, chỉ giữ 1'),
    'D03': ('failed', 'exact_views', 'Elevation', 'Xóa mặt đứng, chỉ giữ 3'),
    'D04': ('failed', 'exact_views', 'Section', 'Xóa mặt cắt, chỉ giữ 1'),
    'D11': ('failed', 'exact_placed', 'FloorPlan', 'Mặt bằng trên tờ còn 1'),
    'D12': ('failed', 'exact_placed', 'Elevation', 'Mặt đứng trên tờ còn 3'),
    'D13': ('failed', 'exact_placed', 'Section', 'Mặt cắt trên tờ còn 1'),
    'D08': ('failed', 'at_least', 1, 'Xóa khung tên của 1 tờ'),
    'D10': ('failed', 'at_least', 1, 'Đặt trùng tên 2 tờ'),
    'D24': ('failed', 'at_least', 1, 'Đổi tỷ lệ view thành 1:75'),
    'M04': ('failed', 'exact', 3, 'Xóa 1 trong 4 trục'),
    'M17': ('failed', 'at_least', 2, 'Thêm 2 Room chưa đặt (diện tích 0)'),
    'M19': ('failed', 'at_least', 1, 'Thêm 2 Room cùng số hiệu'),
    'M28': ('failed', 'at_least', 1, 'Thêm 1 Level trùng cao độ'),
    'M03': (None, 'delta', 1, 'Thêm 1 Level (số Level tăng đúng 1)'),
    'M18': (None, 'same_or_zero', None, 'Room mới có số hiệu, không thêm Room trống số'),
}
FEET_TO_MM = 304.8
# Corrections made after the first run (2026-12-26), each justified by the
# generator code or the raw audit table, never by the rule's own output.
ORACLE_REVISIONS = [
    'M18 moved from the unchanged set to an explicit expectation: the fault adds Rooms, so a building with no Room '
    'before becomes assessable (blank-number count 0).',
    'M28 expectation now depends on whether the added Level really coincides with another Level in project elevation '
    '(raw audit Level table, profile tolerance). In TRAIN-07 it was created about 50 mm away, so no duplicate formed.',
]
NO_EXPECTATION = {'M11': 'Room chưa đặt có thể được đếm hoặc không',
                  'M26': 'Lỗi cố ý có thể sinh thêm warning'}


def _sha_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _load(path, expected_sha):
    if _sha_file(path) != expected_sha:
        raise ValueError(f'Hash mismatch: {path}')
    return json.loads(Path(path).read_text(encoding='utf-8'))


def surviving_originals(audit_rows, alias):
    """Original (non-generated) drawing views still present in F, by type."""
    prefix = alias + ' — '
    return Counter(r['view_type'] for r in audit_rows
                   if r['view_type'] in KEPT_VIEWS and not r['name'].startswith(prefix))


def duplicate_level_formed(level_rows, created, tolerance_mm):
    ids = [e['element_id'] for e in created if e['kind'] == 'controlled_duplicate_level']
    rows = {r['element_id']: r for r in level_rows}
    for identifier in ids:
        z = rows[identifier]['project_elevation_internal']
        if any(other != identifier and abs(r['project_elevation_internal'] - z) * FEET_TO_MM <= tolerance_mm
               for other, r in rows.items()):
            return True
    return False


def expected_value(kind, spec, before, originals):
    if kind == 'same_or_zero':
        return 0 if before is None else before
    if kind == 'exact_views':
        return KEPT_VIEWS[spec] + originals[spec]
    if kind == 'exact_placed':
        # Every generated view had its own sheet; original sheets were removed in P.
        return KEPT_VIEWS[spec]
    if kind == 'exact':
        return spec
    if kind == 'delta':
        return None if before is None else before + spec
    return None


def value_ok(kind, spec, expected, measured):
    if measured is None:
        return False
    if kind == 'at_least':
        return measured >= spec
    return measured == expected


def evaluate_group(alias, practice, fault, audit_tables, created, profile):
    rules = {c['id']: c for c in profile['criteria']}
    p = {r['id']: r for r in practice['results']}
    f = {r['id']: r for r in fault['results']}
    originals = surviving_originals(audit_tables['views']['rows'], alias)
    level_fault = duplicate_level_formed(audit_tables['levels']['rows'], created, profile['level_elevation_tolerance_mm'])
    faults, unchanged = [], []
    for code, (status, kind, spec, why) in FAULTS.items():
        realized = True
        if code == 'M28' and not level_fault:
            realized, status, kind, spec = False, None, 'same_or_zero', None
        expected = expected_value(kind, spec, p[code]['measured'], originals)
        if expected is not None:  # a known value fixes the status through the criterion threshold
            rule = rules[code]
            status = 'passed' if {'minimum': expected >= rule['threshold'], 'maximum': expected <= rule['threshold'],
                                  'equal': expected == rule['threshold']}[rule['comparison']] else 'failed'
        measured = f[code]['measured']
        injected = FAULTS[code][0] == 'failed' and realized and status == 'failed'
        faults.append({'criterion_id': code, 'fault': why, 'fault_realized': realized, 'injected': injected, 'before_status': p[code]['status'], 'before_measured': p[code]['measured'],
                       'expected_status': status, 'expected_value': expected if kind != 'at_least' else f'>={spec}',
                       'status': f[code]['status'], 'measured': measured,
                       'status_ok': f[code]['status'] == status, 'value_ok': value_ok(kind, spec, expected, measured)})
    for code, rule in rules.items():
        if rule['mode'] != 'automatic' or code in FAULTS or code in NO_EXPECTATION:
            continue
        unchanged.append({'criterion_id': code, 'before_status': p[code]['status'], 'status': f[code]['status'],
                          'before_measured': p[code]['measured'], 'measured': f[code]['measured'],
                          'status_same': p[code]['status'] == f[code]['status'],
                          'value_same': p[code]['measured'] == f[code]['measured']})
    return {'alias': alias, 'surviving_original_views': dict(originals), 'duplicate_level_formed': level_fault,
            'faults': faults, 'unchanged': unchanged}


def summarize(groups):
    faults = [row for g in groups for row in g['faults']]
    unchanged = [row for g in groups for row in g['unchanged']]
    per = {}
    for row in faults:
        item = per.setdefault(row['criterion_id'], {'fault': row['fault'], 'cases': 0, 'status_ok': 0, 'value_ok': 0,
                                                    'already_failed_before': 0})
        item['cases'] += 1
        item['status_ok'] += row['status_ok']
        item['value_ok'] += row['value_ok']
        item['already_failed_before'] += row['before_status'] == 'failed'
    injected = [r for r in faults if r['injected']]
    fresh = [r for r in injected if r['before_status'] != 'failed']
    return {
        'buildings': len(groups),
        'fault_checks': len(faults),
        'status_agreement': sum(r['status_ok'] for r in faults),
        'value_agreement': sum(r['value_ok'] for r in faults),
        'injected_failures': len(injected),
        'detected_failures': sum(r['status'] == 'failed' for r in injected),
        'newly_injected_failures': len(fresh),
        'newly_injected_detected': sum(r['status'] == 'failed' for r in fresh),
        'faults_not_realized': [{'criterion_id': r['criterion_id'], 'alias': g['alias'], 'status': r['status']}
                                for g in groups for r in g['faults'] if not r['fault_realized']],
        'unchanged_checks': len(unchanged),
        'unchanged_status_same': sum(r['status_same'] for r in unchanged),
        'unchanged_value_same': sum(r['value_same'] for r in unchanged),
        'false_alarms': sum(r['before_status'] != 'failed' and r['status'] == 'failed' for r in unchanged),
        'per_criterion': per,
        'mismatches': [{'alias': g['alias'], **r} for g in groups for r in g['faults'] if not (r['status_ok'] and r['value_ok'])]
                      + [{'alias': g['alias'], **r} for g in groups for r in g['unchanged'] if not (r['status_same'] and r['value_same'])],
    }


def run(inventory_path, profile_path, output):
    output = Path(output)
    if output.exists():
        raise SystemExit(f'{output} already exists')
    inventory = json.loads(Path(inventory_path).read_text(encoding='utf-8'))
    profile = json.loads(Path(profile_path).read_text(encoding='utf-8'))
    groups = []
    for group in inventory['groups']:
        states = {s['state']: s for s in group['states']}
        fault, practice = states['controlled_fault'], states['drawing_practice']
        if fault['previous_report_sha256'] != practice['report_sha256']:
            raise ValueError(f"{group['alias']}: fault state is not built on the practice state")
        groups.append(evaluate_group(group['alias'],
                                     _load(practice['report_file'], practice['report_sha256']),
                                     _load(fault['report_file'], fault['report_sha256']),
                                     _load(fault['audit_file'], fault['audit_sha256'])['tables'],
                                     group['created_fault_elements'], profile))
    report = {'schema': 'bim_insight_revit65_fault_oracle_v1', 'created_at': datetime.now(timezone.utc).isoformat(),
              'generator': GENERATOR, 'inventory_sha256': _sha_file(inventory_path), 'profile_sha256': _sha_file(profile_path),
              'oracle_source': 'expected outcomes derived from the generator edit list, not from the rule',
              'excluded_no_expectation': NO_EXPECTATION, 'oracle_revisions': ORACLE_REVISIONS,
              'limitations': ['10 train buildings, one identical synthetic edit set per building',
                              '16 of 52 automatic criteria checked against an expected change; 34 checked for false alarms; '
                              '13 manual criteria not covered',
                              'Faults are generated exercises, not errors found in real student submissions'],
              'summary': summarize(groups), 'groups': groups}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return report['summary']


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--inventory', default='data/exports/revit65_train_addition_2026-12-14/native-inventory.json')
    parser.add_argument('--profile', default='backend/app/revit65-profile.json')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    summary = run(args.inventory, args.profile, args.output)
    print(json.dumps({k: v for k, v in summary.items() if k not in ('per_criterion', 'mismatches')}, ensure_ascii=False, indent=2))
    for code, item in summary['per_criterion'].items():
        print(f"{code}  {item['status_ok']}/{item['cases']} trạng thái  {item['value_ok']}/{item['cases']} giá trị  "
              f"(đã trượt từ trước: {item['already_failed_before']})  {item['fault']}")
    for row in summary['mismatches']:
        print('LỆCH', json.dumps(row, ensure_ascii=False))


if __name__ == '__main__':
    main()
