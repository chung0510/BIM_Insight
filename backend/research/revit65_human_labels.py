"""Human-written Revit feedback labels, checked before any training.

A person (lecturer, BIM reviewer or the student author, recorded as such) writes
free-text feedback for single-criterion cases. The writer sees the same facts
the model will see: the grounded guidance prompt from backend.app.revit_guidance.
Each label must pass that module's validator: numbers taken from the facts, the
measured value and threshold stated for automatic criteria, exact evidence IDs
and limitations, no scores, approval or compliance claims.

  export    write one deterministic batch: a JSON record and a CSV sheet to fill in Excel
  assemble  read the filled CSV, add the verbatim evidence IDs and limitations, append labels
  check     validate a labels file against the batch's evidence

The labels record who wrote them. They are not expert-accepted truth until a
separate, accountable review says so; this script never sets that flag.
"""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from fastapi import HTTPException

from backend.app.revit_guidance import build_guidance, prompt_messages, validate_feedback

CONTRACT = 'revit65_guidance_explain_v1'
PROVENANCE = 'human'
ROLES = ('lecturer', 'bim_reviewer', 'student_author')
SPLITS = ('train', 'validation', 'test')
SHEET_FIELDS = ['case_id', 'tieu_chi', 'trang_thai', 'do_duoc', 'nguong', 'don_vi', 'yeu_cau', 'gioi_han',
                'nhan_xet_may', 'goi_y_may', 'minh_chung_native',
                'TOM_TAT', 'NHAN_XET', 'GOI_Y']


def _sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _rows(dataset, split):
    path = Path(dataset) / f'{split}.jsonl'
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def stratum(row):
    criterion = row['evidence']['criteria'][0]
    return f"{criterion['mode']}:{criterion['status']}"


def ordered(rows):
    """Round-robin over (mode,status) strata, then buildings, so every batch is mixed."""
    buckets = {}
    for row in sorted(rows, key=lambda r: r['metadata']['case_id']):
        buckets.setdefault(stratum(row), {}).setdefault(row['metadata']['group_id'], []).append(row)
    queues = {key: [] for key in sorted(buckets)}
    for key, groups in buckets.items():
        while groups:
            for group in sorted(list(groups)):
                queues[key].append(groups[group].pop(0))
                if not groups[group]:
                    del groups[group]
    result = []
    while any(queues.values()):
        for key in sorted(queues):
            if queues[key]:
                result.append(queues[key].pop(0))
    return result


def case_prompt(row):
    """The model's prompt: the grounded guidance contract on the row's signed evidence."""
    detail = build_guidance(row['evidence'])
    return detail, prompt_messages(detail, compact=True)


def _sheet_row(case_id, facts):
    if len(facts['criteria']) != 1:
        raise ValueError(f'Only single-criterion cases fit the sheet: {case_id}')
    row = facts['criteria'][0]
    native = facts.get('manual_evidence')
    return {'case_id': case_id, 'tieu_chi': f"{row['id']} — {row['title']}", 'trang_thai': row['status'],
            'do_duoc': '' if row['measured'] is None else row['measured'], 'nguong': row['threshold'], 'don_vi': row['unit'],
            'yeu_cau': row['requirement'], 'gioi_han': row['limitation'], 'nhan_xet_may': row['observation'],
            'goi_y_may': ' | '.join(row['suggestion_options']),
            'minh_chung_native': '' if not native else json.dumps(native, ensure_ascii=False, separators=(',', ':')),
            'TOM_TAT': '', 'NHAN_XET': '', 'GOI_Y': ''}


def export(dataset, split, index, size, output):
    rows = ordered(_rows(dataset, split))
    batch = rows[index * size:(index + 1) * size]
    if not batch:
        raise SystemExit('Batch is empty')
    output = Path(output)
    sheet = output.with_suffix('.csv')
    if output.exists() or sheet.exists():
        raise SystemExit(f'{output} or {sheet} already exists')
    cases = []
    for row in batch:
        _, messages = case_prompt(row)
        cases.append({'case_id': row['metadata']['case_id'], 'group_id': row['metadata']['group_id'],
                      'variant': row['metadata'].get('variant'), 'stratum': stratum(row),
                      'prompt_sha256': _sha(messages), 'facts': json.loads(messages[1]['content'])})
    system = case_prompt(batch[0])[1][0]['content']
    record = {'schema': 'bim_insight_revit65_human_label_batch_v1', 'contract': CONTRACT, 'split': split,
              'batch_index': index, 'batch_size': size, 'dataset': str(dataset), 'system': system,
              'system_sha256': hashlib.sha256(system.encode()).hexdigest(), 'cases': cases}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    with sheet.open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=SHEET_FIELDS)
        writer.writeheader()
        writer.writerows(_sheet_row(case['case_id'], case['facts']) for case in cases)
    return {'cases': len(cases), 'sheet': str(sheet), 'strata': dict(Counter(c['stratum'] for c in cases))}


def label_line(case_id, output, author_id, role):
    return json.dumps({'case_id': case_id, 'provenance': PROVENANCE, 'contract': CONTRACT,
                       'author': {'id': author_id, 'role': role}, 'written_at': datetime.now(timezone.utc).isoformat(),
                       'expert_accepted': False, 'output': output}, ensure_ascii=False)


def assemble(batch_path, sheet_path, output, author_id, role):
    """Join the writer's text with the fields the contract requires verbatim.

    The writer fills TOM_TAT, NHAN_XET and GOI_Y. evidence_ids and limitations
    must equal the facts byte for byte, so they are copied here rather than
    retyped; the writer's text is not altered. Blank rows are skipped.
    """
    if not author_id.strip() or role not in ROLES:
        raise SystemExit(f'A named author and a role in {ROLES} are required')
    batch = json.loads(Path(batch_path).read_text(encoding='utf-8'))
    facts = {case['case_id']: case['facts'] for case in batch['cases']}
    output = Path(output)
    done = set()
    if output.exists():
        done = {json.loads(line)['case_id'] for line in output.read_text(encoding='utf-8').splitlines() if line.strip()}
    lines, partial = [], []
    with Path(sheet_path).open(encoding='utf-8-sig', newline='') as handle:
        for item in csv.DictReader(handle):
            case = item['case_id']
            texts = [item.get(k, '').strip() for k in ('TOM_TAT', 'NHAN_XET', 'GOI_Y')]
            if not any(texts):
                continue
            if not all(texts):
                partial.append(case)
                continue
            if case not in facts or case in done:
                raise SystemExit(f'Unknown or already labelled case: {case}')
            row = facts[case]['criteria'][0]
            lines.append(label_line(case, {
                'summary': texts[0],
                'findings': [{'criterion_id': row['id'], 'observation': texts[1], 'suggestion': texts[2],
                              'evidence_ids': list(row['evidence_ids'])}],
                'limitations': list(facts[case]['limitations']), 'requires_review': True}, author_id.strip(), role))
            done.add(case)
    if partial:
        raise SystemExit(f'Fill all three of TOM_TAT, NHAN_XET, GOI_Y or leave the row blank: {partial}')
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('a', encoding='utf-8') as handle:
        handle.writelines(line + '\n' for line in lines)
    return {'appended': len(lines), 'total': len(done)}


def check(dataset, batch_path, labels_path):
    """Validate every label; report reason codes. Nothing is fixed silently."""
    batch = json.loads(Path(batch_path).read_text(encoding='utf-8'))
    rows = {r['metadata']['case_id']: r for r in _rows(dataset, batch['split'])}
    wanted = [case['case_id'] for case in batch['cases']]
    prompts = {case['case_id']: case['prompt_sha256'] for case in batch['cases']}
    seen, results = set(), []
    for number, line in enumerate(Path(labels_path).read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip():
            continue
        label = json.loads(line)
        case = label.get('case_id')
        if case not in prompts or case in seen:
            results.append({'line': number, 'case_id': case, 'pass': False, 'reason': 'unknown_or_duplicate_case'})
            continue
        seen.add(case)
        detail, messages = case_prompt(rows[case])
        author = label.get('author') or {}
        reason = None
        if _sha(messages) != prompts[case]:
            reason = 'prompt_changed'
        elif (label.get('provenance') != PROVENANCE or not str(author.get('id', '')).strip()
              or author.get('role') not in ROLES or label.get('expert_accepted') is not False):
            reason = 'provenance'
        else:
            try:
                validate_feedback(json.dumps(label['output'], ensure_ascii=False), detail)
            except HTTPException as error:
                reason = (error.headers or {}).get('X-BIM-AI-Reason', 'schema')
        results.append({'line': number, 'case_id': case, 'pass': reason is None, 'reason': reason})
    return {'labelled': len(seen), 'expected': len(wanted), 'missing': [c for c in wanted if c not in seen],
            'passed': sum(r['pass'] for r in results), 'reasons': dict(Counter(r['reason'] for r in results if not r['pass'])),
            'failures': [r for r in results if not r['pass']]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    e = sub.add_parser('export')
    e.add_argument('--dataset', required=True)
    e.add_argument('--split', choices=SPLITS, default='train')
    e.add_argument('--batch-index', type=int, required=True)
    e.add_argument('--batch-size', type=int, default=30)
    e.add_argument('--output', required=True, help='batch JSON; the CSV sheet is written next to it')
    a = sub.add_parser('assemble')
    a.add_argument('--batch', required=True)
    a.add_argument('--sheet', required=True)
    a.add_argument('--output', required=True)
    a.add_argument('--author-id', required=True)
    a.add_argument('--role', choices=ROLES, required=True)
    c = sub.add_parser('check')
    c.add_argument('--dataset', required=True)
    c.add_argument('--batch', required=True)
    c.add_argument('--labels', required=True)
    args = parser.parse_args()
    if args.command == 'export':
        result = export(args.dataset, args.split, args.batch_index, args.batch_size, args.output)
    elif args.command == 'assemble':
        result = assemble(args.batch, args.sheet, args.output, args.author_id, args.role)
    else:
        result = check(args.dataset, args.batch, args.labels)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
