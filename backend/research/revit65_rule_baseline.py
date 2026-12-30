"""Compare the deterministic rule with the weak labels and a saved adapter run.

No model is loaded. Agreement with delegated AI labels is not grading accuracy:
the labels were themselves produced from rules, so this measures how much of the
target a trained adapter adds beyond a few lines of code.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

from backend.app.revit_feedback import validate_feedback

SPLITS = ('train', 'validation', 'test')
RULES = {
    # Matches revit65_augmentation.bounded_proposal (controlled_fault labels).
    'status_rule': lambda status: 1 if status == 'failed' else 0,
    # Matches the original-building labels.
    'first_option_rule': lambda status: 0,
}


def rule_proposal(evidence, choose):
    return {'summary': evidence['summary_options'][0],
            'findings': [{'criterion_id': row['id'], 'observation': row['observation'],
                          'suggestion': row['suggestion_options'][min(choose(row['status']), len(row['suggestion_options']) - 1)],
                          'evidence_ids': list(row['evidence_ids'])} for row in evidence['criteria']],
            'limitations': list(evidence['limitations']), 'requires_review': True}


def label_choices(row):
    """(variant, status, chosen suggestion index) for every finding of the stored target."""
    target = json.loads(row['messages'][-1]['content'])
    criteria = {c['id']: c for c in row['evidence']['criteria']}
    variant = row['metadata'].get('variant', 'unknown')
    for finding in target['findings']:
        criterion = criteria[finding['criterion_id']]
        options = criterion['suggestion_options']
        index = options.index(finding['suggestion']) if finding['suggestion'] in options else None
        yield variant, criterion['status'], index


def read_split(directory, split):
    path = Path(directory) / (split + '.jsonl')
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def evaluate_rows(rows):
    result = {'examples': len(rows)}
    for name, choose in RULES.items():
        valid = exact = 0
        by_variant = Counter()
        totals = Counter()
        for row in rows:
            proposal = rule_proposal(row['evidence'], choose)
            try:
                checked = validate_feedback(json.dumps(proposal, ensure_ascii=False), row['evidence'])
                valid += 1
            except Exception:
                checked = None
            variant = row['metadata'].get('variant', 'unknown')
            totals[variant] += 1
            if checked is not None and checked == json.loads(row['messages'][-1]['content']):
                exact += 1
                by_variant[variant] += 1
        result[name] = {'validator_pass': valid, 'weak_label_exact_agreement': exact,
                        'agreement_by_variant': {k: [by_variant[k], totals[k]] for k in sorted(totals)}}
    choices = Counter(f'{variant}|{status}|option_{index}' for row in rows for variant, status, index in label_choices(row))
    result['label_choices'] = dict(sorted(choices.items()))
    return result


def label_consistency(splits):
    """A status maps to one suggestion option unless the label generators disagree."""
    seen = {}
    for rows in splits.values():
        for row in rows:
            for variant, status, index in label_choices(row):
                seen.setdefault(status, Counter())[(variant, index)] += 1
    conflicts = {status: {f'{v}|option_{i}': n for (v, i), n in sorted(c.items(), key=str)}
                 for status, c in seen.items() if len({i for _, i in c}) > 1}
    return {'consistent': not conflicts, 'conflicting_statuses': conflicts}


def coverage_gap(splits):
    """Decisions present in train but never exercised by validation/test."""
    def decisions(rows):
        return {(status, index) for row in rows for _, status, index in label_choices(row)}
    trained = decisions(splits['train'])
    held = decisions(splits['validation']) | decisions(splits['test'])
    return sorted(f'{status}|option_{index}' for status, index in trained - held)


def compare_report(report, test_rows):
    """Score the rule on exactly the test cases the adapter run generated for."""
    selected = report.get('test_selection', {}).get('selected_case_ids') or []
    by_case = {row['metadata']['case_id']: row for row in test_rows}
    rows = [by_case[case] for case in selected if case in by_case]
    comparison = report.get('heldout_comparison', {})
    models = {name: {'pass_counts': value.get('pass_counts'), 'mean_generation_seconds': value.get('mean_generation_seconds'),
                     'examples': len(value.get('generation', []))} for name, value in comparison.items()}
    return {'selected_test_cases': len(selected), 'matched_test_cases': len(rows),
            'rule_on_same_cases': evaluate_rows(rows) if rows else None, 'models': models,
            'validation_token_loss': {'base': report.get('baseline_validation', {}).get('token_loss'),
                                      'adapter': report.get('selected_adapter_validation', {}).get('token_loss')}}


def run(dataset, training_report=None):
    splits = {split: read_split(dataset, split) for split in SPLITS}
    result = {'schema': 'bim_insight_revit65_rule_baseline_v1', 'dataset': str(Path(dataset).resolve()),
              'scope': 'agreement_with_delegated_ai_labels_not_grading_accuracy', 'domain_accuracy': None,
              'splits': {split: evaluate_rows(rows) for split, rows in splits.items()},
              'label_consistency': label_consistency(splits), 'heldout_missing_train_decisions': coverage_gap(splits)}
    if training_report:
        report = json.loads(Path(training_report).read_text(encoding='utf-8'))
        result['training_report'] = str(Path(training_report).resolve())
        result['adapter_comparison'] = compare_report(report, splits['test'])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, required=True)
    parser.add_argument('--training-report', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a new output file')
    result = run(args.dataset, args.training_report)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2, allow_nan=False)
    summary = {split: {name: value[name]['weak_label_exact_agreement'] for name in RULES} | {'examples': value['examples']}
               for split, value in result['splits'].items()}
    print(json.dumps({'splits': summary, 'label_consistency': result['label_consistency']['consistent'],
                      'heldout_missing_train_decisions': result['heldout_missing_train_decisions']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
