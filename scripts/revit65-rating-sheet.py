"""Teacher-friendly Excel sheet for the blinded Revit 65 rating CSVs, and back.

export: technical rating CSV -> .xlsx with only the columns a teacher fills,
        rubric anchors as drop-downs and no machine results (blinded).
import: filled .xlsx -> CSV in exactly the template's columns and order, ready for
        scripts/revit65-evaluate-independent.py. Nothing here creates expert truth:
        rows count as human only with a named teacher and a verification record.
"""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / 'backend/app/revit65-profile.json'
SHEET, RATER, GUIDE, FEEDBACK = 'Phieu cham', 'Nguoi cham', 'Huong dan', 'Phan hoi AB'
DIMENSIONS = ('factual_grounding_0_2', 'citation_fidelity_0_2', 'action_specificity_0_2',
              'uncertainty_handling_0_2', 'Vietnamese_clarity_0_2')
DIMENSION_TEXT = ('Đúng dữ kiện', 'Đúng/đủ căn cứ', 'Hướng dẫn cụ thể', 'Giữ đúng chỗ chưa chắc', 'Tiếng Việt rõ')
FLAGS = ('independent_of_ai', 'independent_of_other_rater', 'blinded_to_predictions', 'blinded_to_other_rater', 'identity_verified')
FLAG_TEXT = {
    'independent_of_ai': 'Tôi chấm độc lập, không dùng gợi ý hay điểm của AI',
    'independent_of_other_rater': 'Tôi chấm độc lập với người chấm còn lại',
    'blinded_to_predictions': 'Tôi không xem điểm máy/AI của các công trình này trước khi chấm',
    'blinded_to_other_rater': 'Tôi không xem phiếu của người chấm còn lại',
    'identity_verified': 'Danh tính người chấm đã được xác minh (ghi trong biên bản xác minh)',
}
HEADERS = ['STT', 'Công trình', 'Mã nhóm công trình', 'Tiêu chí', 'Tên tiêu chí', 'Nhóm', 'Cách đánh giá', 'Điểm tối đa',
           'Yêu cầu', 'Mức điểm hợp lệ', 'ĐIỂM (chọn)', 'KHÔNG ĐỦ CĂN CỨ (Có)', 'NHẬN XÉT / CĂN CỨ', '_key']
FILL = PatternFill('solid', fgColor='FFF4D6')
YES = {'có', 'co', 'x', 'yes', 'true', '1'}


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def sha(path):
    with Path(path).open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def definitions():
    return {c['id']: c for c in json.loads(PROFILE.read_text(encoding='utf-8'))['criteria']}


def fmt(value):
    value = Decimal(str(value)).normalize()
    return format(value, 'f') if value != value.to_integral() else str(int(value))


def anchors(definition):
    maximum = Decimal(str(definition['max_points']))
    if definition['mode'] == 'manual' and definition['scoring_levels']:
        values = {Decimal(str(level['fraction'])) * maximum for level in definition['scoring_levels']}
    else:
        values = {Decimal(0), maximum}
    return [fmt(v) for v in sorted(values)]


def key(row):
    return '|'.join((row['slot_id'] or '', row['source_id'], row['criterion_id'], row['report_sha256']))


def read_template(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        return reader.fieldnames, list(reader)


def export(template, output, feedback=None):
    require(not Path(output).exists(), 'Chọn tên file Excel mới; không ghi đè.')
    fields, rows = read_template(template)
    require(rows and 'criterion_id' in fields, 'CSV mẫu không hợp lệ.')
    known = definitions()
    book = Workbook()
    guide = book.active
    guide.title = GUIDE
    for line in [
        'PHIẾU CHẤM ĐỘC LẬP — REVIT 65 TIÊU CHÍ',
        '',
        '1. Điền thông tin ở trang "Nguoi cham" trước.',
        '2. Ở trang "Phieu cham", mỗi dòng là một tiêu chí của một công trình. Mở RVT/PDF của công trình đó để chấm.',
        '3. Chỉ điền các cột màu vàng: chọn ĐIỂM trong danh sách, hoặc ghi "Có" ở KHÔNG ĐỦ CĂN CỨ nếu không đủ căn cứ.',
        '4. Khi đã cho điểm, ghi ngắn gọn căn cứ ở cột NHẬN XÉT (ví dụ tên view/sheet đã kiểm).',
        '5. Để trống cả hai cột nếu chưa chấm dòng đó. Không sửa các cột khác và không xóa dòng.',
        '6. Chấm độc lập: không xem điểm máy, phản hồi AI hay phiếu của người chấm khác.',
        '',
        'Mục tự động chỉ có hai mức 0 hoặc điểm tối đa; mục rà soát dùng các mức của rubric.',
        '',
        'TRANG "Phan hoi AB" (nếu có): đọc từng phản hồi trong DOC_PHAN_HOI.html, chấm 5 tiêu chí, mỗi tiêu chí 0/1/2:',
        '  0 = sai hoặc thiếu điều thiết yếu; 1 = đúng một phần hoặc còn chung chung; 2 = đúng và đủ trong phạm vi minh chứng.',
        '  Chấm đủ cả 5 ô của một dòng, hoặc để trống cả dòng. Không tìm cách đoán A/B là model nào.',
    ]:
        guide.append([line])
    guide['A1'].font = Font(bold=True, size=14)
    guide.column_dimensions['A'].width = 120

    rater = book.create_sheet(RATER)
    rater.append(['Mục', 'Giá trị (điền)'])
    rater.append(['Mã người chấm (rater_id)', ''])
    rater.append(['Vai trò (teacher/expert)', 'teacher'])
    for flag in FLAGS:
        rater.append([FLAG_TEXT[flag], 'Không'])
    choice = DataValidation(type='list', formula1='"Có,Không"', allow_blank=False)
    role = DataValidation(type='list', formula1='"teacher,expert"', allow_blank=False)
    rater.add_data_validation(choice)
    rater.add_data_validation(role)
    role.add('B3')
    choice.add(f'B4:B{3 + len(FLAGS)}')
    for cell in rater['B'][1:]:
        cell.fill = FILL
    rater.column_dimensions['A'].width = 75
    rater.column_dimensions['B'].width = 30
    rater['A1'].font = rater['B1'].font = Font(bold=True)

    sheet = book.create_sheet(SHEET)
    sheet.append(HEADERS)
    validations = {}
    for index, row in enumerate(rows, 1):
        definition = known[row['criterion_id']]
        allowed = anchors(definition)
        sheet.append([index, row['source_id'], row['building_id'], row['criterion_id'], definition['title'],
                      'Bản vẽ' if definition['group'] == 'drawing' else 'Mô hình',
                      'Tự động' if definition['mode'] == 'automatic' else 'Rà soát', fmt(definition['max_points']),
                      definition['requirement'], ' / '.join(allowed),
                      row['points'] or '', 'Có' if row['status'] == 'insufficient_evidence' else '', row['note'] or '', key(row)])
        validation = validations.get(tuple(allowed))
        if validation is None:
            validation = validations[tuple(allowed)] = DataValidation(type='list', formula1='"' + ','.join(allowed) + '"', allow_blank=True)
            sheet.add_data_validation(validation)
        validation.add(f'K{index + 1}')
    flag = DataValidation(type='list', formula1='"Có"', allow_blank=True)
    sheet.add_data_validation(flag)
    flag.add(f'L2:L{len(rows) + 1}')
    widths = [6, 12, 22, 9, 40, 10, 11, 9, 60, 16, 12, 14, 50, 4]
    for column, width in zip('ABCDEFGHIJKLMN', widths):
        sheet.column_dimensions[column].width = width
    sheet.column_dimensions['N'].hidden = True
    for cell in sheet[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(wrap_text=True, vertical='top')
    for line in sheet.iter_rows(min_row=2, min_col=9, max_col=9):
        line[0].alignment = Alignment(wrap_text=True, vertical='top')
    for column in 'KLM':
        for cell in sheet[column][1:]:
            cell.fill = FILL
    sheet.freeze_panes = 'F2'
    sheet.auto_filter.ref = f'A1:M{len(rows) + 1}'
    pairs = add_feedback_sheet(book, feedback) if feedback else 0
    book.save(output)
    return {'rows': len(rows), 'feedback_rows': pairs, 'output': str(Path(output).resolve())}


def feedback_key(row):
    return '|'.join((row['pair_id'], row['position'], row['output_sha256']))


def feedback_summary(row):
    try:
        return str(json.loads(row['answer_JSON']).get('summary', ''))[:300]
    except (ValueError, AttributeError, TypeError):
        return ''


def add_feedback_sheet(book, template):
    fields, rows = read_template(template)
    require(rows and set(DIMENSIONS) <= set(fields), 'CSV phản hồi mẫu không hợp lệ.')
    sheet = book.create_sheet(FEEDBACK)
    sheet.append(['STT', 'Cặp', 'Phản hồi', 'Nhóm', 'Tóm tắt (đọc đủ trong DOC_PHAN_HOI.html)', *DIMENSION_TEXT, 'NHẬN XÉT', '_key'])
    for index, row in enumerate(rows, 1):
        sheet.append([index, row['pair_id'], row['position'], row['cohort'], feedback_summary(row),
                      *[row[d] or '' for d in DIMENSIONS], row['note'] or '', feedback_key(row)])
    scale = DataValidation(type='list', formula1='"0,1,2"', allow_blank=True)
    sheet.add_data_validation(scale)
    scale.add(f'F2:J{len(rows) + 1}')
    for column, width in zip('ABCDEFGHIJKL', [6, 11, 9, 24, 60, 12, 12, 12, 14, 12, 45, 4]):
        sheet.column_dimensions[column].width = width
    sheet.column_dimensions['L'].hidden = True
    for cell in sheet[1]:
        cell.font = Font(bold=True)
        cell.alignment = Alignment(wrap_text=True, vertical='top')
    for column in 'FGHIJK':
        for cell in sheet[column][1:]:
            cell.fill = FILL
    for line in sheet.iter_rows(min_row=2, min_col=5, max_col=5):
        line[0].alignment = Alignment(wrap_text=True, vertical='top')
    sheet.freeze_panes = 'F2'
    return len(rows)


def number(value):
    if value is None or str(value).strip() == '':
        return None
    try:
        return Decimal(str(value).strip().replace(',', '.'))
    except InvalidOperation:
        return 'invalid'


def rater_info(book):
    info = {row[0]: row[1] for row in book[RATER].iter_rows(min_row=2, values_only=True) if row and row[0]}
    rater_id = str(info.get('Mã người chấm (rater_id)') or '').strip()
    role = str(info.get('Vai trò (teacher/expert)') or '').strip()
    flags = {flag: str(info.get(FLAG_TEXT[flag]) or '').strip().casefold() in YES for flag in FLAGS}
    require(role in ('teacher', 'expert'), 'Vai trò phải là teacher hoặc expert.')
    return rater_id, role, flags


def import_feedback(book, template, output, rater_id, role, flags, record_sha):
    require(not Path(output).exists(), 'Chọn tên file CSV phản hồi mới; không ghi đè.')
    require(FEEDBACK in book.sheetnames, 'Excel không có trang Phan hoi AB.')
    fields, rows = read_template(template)
    filled = {line[11]: line for line in book[FEEDBACK].iter_rows(min_row=2, values_only=True) if line and line[11]}
    require(set(filled) == {feedback_key(r) for r in rows}, 'Danh sách phản hồi trong Excel không khớp CSV mẫu.')
    out, errors, rated = [], [], 0
    for index, row in enumerate(rows, 2):
        line = filled[feedback_key(row)]
        values = [None if v is None or str(v).strip() == '' else str(v).strip() for v in line[5:10]]
        result = dict(row)
        if any(v is not None for v in values):
            if any(v not in ('0', '1', '2') for v in values):
                errors.append(f'Phản hồi dòng {index} ({row["pair_id"]} {row["position"]}): cần chấm đủ 5 ô, mỗi ô 0/1/2')
                continue
            result.update(dict(zip(DIMENSIONS, values)))
            rated += 1
        result.update(note=str(line[10] or '').strip(), rater_id=rater_id, role=role,
                      provenance='human' if rater_id and any(values) else row['provenance'],
                      verification_record_sha256=record_sha, **{flag: str(flags[flag]) for flag in FLAGS})
        out.append(result)
    require(not errors, 'Phiếu phản hồi còn lỗi, chưa ghi CSV:\n' + '\n'.join(errors[:50]))
    with Path(output).open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(out)
    return {'rows': len(out), 'rated': rated, 'output': str(Path(output).resolve())}


def import_sheet(sheet_path, template, output, verification_record=None, feedback_template=None, feedback_output=None):
    require(not Path(output).exists(), 'Chọn tên file CSV mới; không ghi đè.')
    require(bool(feedback_template) == bool(feedback_output), 'Cần cả --feedback-template và --feedback-output.')
    fields, rows = read_template(template)
    known = definitions()
    book = load_workbook(sheet_path, data_only=True)
    require(SHEET in book.sheetnames and RATER in book.sheetnames, 'File Excel không phải phiếu chấm do script này tạo.')
    rater_id, role, flags = rater_info(book)
    record_sha = sha(verification_record) if verification_record else ''
    filled = {}
    errors = []
    for line in book[SHEET].iter_rows(min_row=2, values_only=True):
        if not line or not line[13]:
            continue
        filled[line[13]] = (line[10], line[11], line[12])
    require(len(filled) == len(rows) and set(filled) == {key(r) for r in rows}, 'Danh sách dòng trong Excel không khớp CSV mẫu (dòng bị xóa/sửa khóa?).')
    out, scored, insufficient = [], 0, 0
    for index, row in enumerate(rows, 2):
        definition = known[row['criterion_id']]
        points, missing, note = filled[key(row)]
        value = number(points)
        missing = str(missing or '').strip().casefold() in YES
        note = str(note or '').strip()
        result = dict(row)
        if value == 'invalid' or (value is not None and fmt(value) not in anchors(definition)):
            errors.append(f'Dòng {index} ({row["source_id"]} {row["criterion_id"]}): điểm "{points}" không thuộc {anchors(definition)}')
            continue
        if value is not None and missing:
            errors.append(f'Dòng {index} ({row["source_id"]} {row["criterion_id"]}): vừa cho điểm vừa ghi không đủ căn cứ')
            continue
        if value is not None and not note:
            errors.append(f'Dòng {index} ({row["source_id"]} {row["criterion_id"]}): cần ghi căn cứ khi cho điểm')
            continue
        if value is not None:
            result.update(status='scored', points=fmt(value))
            scored += 1
        elif missing:
            result.update(status='insufficient_evidence', points='')
            insufficient += 1
        else:
            result.update(status='pending', points='')
        result.update(note=note, rater_id=rater_id, role=role,
                      provenance='human' if rater_id and (value is not None or missing) else row['provenance'],
                      verification_record_sha256=record_sha, **{flag: str(flags[flag]) for flag in FLAGS})
        out.append(result)
    require(not errors, 'Phiếu còn lỗi, chưa ghi CSV:\n' + '\n'.join(errors[:50]) + ('\n…' if len(errors) > 50 else ''))
    feedback = import_feedback(book, feedback_template, feedback_output, rater_id, role, flags, record_sha) if feedback_template else None
    with Path(output).open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(out)
    warnings = []
    if not rater_id:
        warnings.append('Chưa có mã người chấm: các dòng không được tính là nhãn người.')
    if not record_sha:
        warnings.append('Chưa có biên bản xác minh (--verification-record): bộ đánh giá sẽ không tính là người chấm độc lập.')
    if not all(flags.values()):
        warnings.append('Chưa xác nhận đủ các cam kết độc lập ở trang Nguoi cham.')
    return {'rows': len(out), 'scored': scored, 'insufficient_evidence': insufficient,
            'pending': len(out) - scored - insufficient, 'output': str(Path(output).resolve()),
            'feedback': feedback, 'warnings': warnings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    out = commands.add_parser('export', help='CSV mẫu -> Excel cho giảng viên')
    out.add_argument('--template', type=Path, required=True)
    out.add_argument('--output', type=Path, required=True)
    out.add_argument('--feedback', type=Path, help='feedback.csv của bộ chấm (thêm trang chấm phản hồi A/B)')
    back = commands.add_parser('import', help='Excel đã điền -> CSV cho bộ đánh giá')
    back.add_argument('--sheet', type=Path, required=True)
    back.add_argument('--template', type=Path, required=True)
    back.add_argument('--output', type=Path, required=True)
    back.add_argument('--verification-record', type=Path)
    back.add_argument('--feedback-template', type=Path)
    back.add_argument('--feedback-output', type=Path)
    args = parser.parse_args()
    if args.command == 'export':
        result = export(args.template, args.output, args.feedback)
    else:
        result = import_sheet(args.sheet, args.template, args.output, args.verification_record,
                              args.feedback_template, args.feedback_output)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
