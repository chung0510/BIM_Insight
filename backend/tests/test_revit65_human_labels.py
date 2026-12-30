"""Human labels: Excel-friendly sheet round trip, verbatim IDs, strict validation."""
import csv
import json

import pytest

from test_revit_feedback import normalized
from app.revit_feedback import build_evidence
from backend.research import revit65_human_labels as labels


def _dataset(report, directory):
    automatic = [r['id'] for r in report['criteria'] if r['mode'] == 'automatic' and r['status'] in ('passed', 'failed')][:3]
    rows = [{'metadata': {'case_id': f'case:{code}', 'group_id': f'building-{i}', 'variant': 'original'},
             'evidence': build_evidence(report, [code])} for i, code in enumerate(automatic)]
    directory.mkdir()
    (directory / 'train.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
    return directory


def _fill(sheet, writer):
    with sheet.open(encoding='utf-8-sig', newline='') as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        writer(row)
    with sheet.open('w', encoding='utf-8-sig', newline='') as handle:
        out = csv.DictWriter(handle, fieldnames=labels.SHEET_FIELDS)
        out.writeheader()
        out.writerows(rows)


def _good(row):
    row['TOM_TAT'] = f"{row['tieu_chi']}: đo được {row['do_duoc']}, ngưỡng {row['nguong']}."
    row['NHAN_XET'] = f"Mô hình ghi nhận {row['do_duoc']} {row['don_vi']}, ngưỡng của tiêu chí là {row['nguong']}."
    row['GOI_Y'] = row['goi_y_may'].split(' | ')[0]


def test_sheet_round_trip_produces_valid_human_labels(normalized, tmp_path):
    data = _dataset(normalized, tmp_path / 'data')
    batch = tmp_path / 'work' / 'train-000.json'
    result = labels.export(data, 'train', 0, 30, batch)
    sheet = batch.with_suffix('.csv')
    assert result['cases'] == 3 and sheet.is_file()
    _fill(sheet, _good)
    out = tmp_path / 'work' / 'labels.jsonl'
    assert labels.assemble(batch, sheet, out, 'GV-01', 'lecturer') == {'appended': 3, 'total': 3}
    report = labels.check(data, batch, out)
    assert report['passed'] == 3 and report['missing'] == [] and report['reasons'] == {}
    line = json.loads(out.read_text(encoding='utf-8').splitlines()[0])
    assert line['provenance'] == 'human' and line['author'] == {'id': 'GV-01', 'role': 'lecturer'}
    assert line['expert_accepted'] is False
    with pytest.raises(SystemExit):  # appending the same cases twice is refused
        labels.assemble(batch, sheet, out, 'GV-01', 'lecturer')


def test_partial_rows_missing_author_and_score_claims_are_rejected(normalized, tmp_path):
    data = _dataset(normalized, tmp_path / 'data')
    batch = tmp_path / 'work' / 'train-000.json'
    labels.export(data, 'train', 0, 30, batch)
    sheet = batch.with_suffix('.csv')

    def partial(row):
        row['NHAN_XET'] = 'Chỉ điền một ô.'
    _fill(sheet, partial)
    with pytest.raises(SystemExit):
        labels.assemble(batch, sheet, tmp_path / 'work' / 'a.jsonl', 'GV-01', 'lecturer')

    def scored(row):
        _good(row)
        row['GOI_Y'] = 'Sửa xong sẽ cho thêm 2 điểm cho tiêu chí này.'
    _fill(sheet, scored)
    with pytest.raises(SystemExit):
        labels.assemble(batch, sheet, tmp_path / 'work' / 'b.jsonl', ' ', 'lecturer')
    out = tmp_path / 'work' / 'c.jsonl'
    labels.assemble(batch, sheet, out, 'GV-01', 'lecturer')
    report = labels.check(data, batch, out)
    assert report['passed'] == 0 and report['reasons'] == {'unsupported_claim': 3}
