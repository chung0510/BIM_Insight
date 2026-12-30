"""Excel rating sheets round-trip into the evaluator's CSV without inventing human truth."""
import importlib.util
from pathlib import Path

import pytest
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / 'data/exports/revit65_week01_07_2026-12-03/independent-reference-kit/corpus-ratings-rater-1.csv'


def sheet_module():
    spec = importlib.util.spec_from_file_location('rating_sheet', ROOT / 'scripts/revit65-rating-sheet.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.skipif(not TEMPLATE.exists(), reason='private rating kit is not in this checkout')
def test_export_fill_import_round_trip(tmp_path):
    from backend.research.revit65_acceptance import _human, _records
    module = sheet_module()
    xlsx = tmp_path / 'phieu.xlsx'
    assert module.export(TEMPLATE, xlsx)['rows'] == 1625
    book = load_workbook(xlsx)
    rater, sheet = book[module.RATER], book[module.SHEET]
    assert 'điểm máy' not in ' '.join(str(c.value) for c in sheet[1]).lower()
    rater['B2'] = 'gv-01'
    for row in range(4, 4 + len(module.FLAGS)):
        rater[f'B{row}'] = 'Có'
    automatic = next(r for r in range(2, sheet.max_row + 1) if sheet[f'G{r}'].value == 'Tự động')
    manual = next(r for r in range(2, sheet.max_row + 1) if sheet[f'G{r}'].value == 'Rà soát')
    sheet[f'K{automatic}'] = sheet[f'H{automatic}'].value
    sheet[f'M{automatic}'] = 'Đã kiểm view mặt bằng tầng 1 và tầng 2.'
    sheet[f'L{manual}'] = 'Có'
    book.save(xlsx)
    record = tmp_path / 'verification.json'
    record.write_text('{"rater":"gv-01"}', encoding='utf-8')
    result = module.import_sheet(xlsx, TEMPLATE, tmp_path / 'out.csv', record)
    assert (result['scored'], result['insufficient_evidence'], result['pending']) == (1, 1, 1623)
    assert result['warnings'] == []
    rows = _records(tmp_path / 'out.csv')
    scored = [r for r in rows if r['status'] == 'scored']
    assert len(scored) == 1 and _human(scored[0]) and scored[0]['points'] == float(sheet[f'H{automatic}'].value)
    assert sum(r['status'] == 'insufficient_evidence' for r in rows) == 1
    assert all(r['provenance'] == 'human_pending' for r in rows if r['status'] == 'pending')


@pytest.mark.skipif(not TEMPLATE.exists(), reason='private rating kit is not in this checkout')
def test_import_rejects_points_outside_rubric_and_missing_reason(tmp_path):
    module = sheet_module()
    xlsx = tmp_path / 'phieu.xlsx'
    module.export(TEMPLATE, xlsx)
    book = load_workbook(xlsx)
    book[module.SHEET]['K2'] = '7'
    book[module.SHEET]['M2'] = 'Có căn cứ.'
    book.save(xlsx)
    with pytest.raises(SystemExit, match='không thuộc'):
        module.import_sheet(xlsx, TEMPLATE, tmp_path / 'bad.csv')
    assert not (tmp_path / 'bad.csv').exists()


KIT = ROOT / 'data/exports/revit65_domain_adapter_audit_2026-12-23/expert-kit/rater-1'


@pytest.mark.skipif(not KIT.exists(), reason='private expert kit is not in this checkout')
def test_current_kit_grades_and_ab_feedback_round_trip(tmp_path):
    import csv
    module = sheet_module()
    xlsx = tmp_path / 'phieu.xlsx'
    result = module.export(KIT / 'grades.csv', xlsx, KIT / 'feedback.csv')
    assert (result['rows'], result['feedback_rows']) == (1300, 58)
    book = load_workbook(xlsx)
    book[module.RATER]['B2'] = 'gv-01'
    feedback = book[module.FEEDBACK]
    for column in 'FGHIJ':
        feedback[f'{column}2'] = '2'
    feedback['F3'] = '1'
    book.save(xlsx)
    with pytest.raises(SystemExit, match='đủ 5 ô'):
        module.import_sheet(xlsx, KIT / 'grades.csv', tmp_path / 'g.csv', None, KIT / 'feedback.csv', tmp_path / 'f.csv')
    feedback['F3'] = None
    book.save(xlsx)
    done = module.import_sheet(xlsx, KIT / 'grades.csv', tmp_path / 'g2.csv', None, KIT / 'feedback.csv', tmp_path / 'f2.csv')
    assert done['feedback']['rated'] == 1 and done['pending'] == 1300
    with (tmp_path / 'f2.csv').open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    with (KIT / 'feedback.csv').open(encoding='utf-8-sig', newline='') as stream:
        original = list(csv.DictReader(stream))
    assert [r['answer_JSON'] for r in rows] == [r['answer_JSON'] for r in original]
    assert rows[0]['factual_grounding_0_2'] == '2' and rows[0]['provenance'] == 'human'
    assert rows[1]['provenance'] == original[1]['provenance']
