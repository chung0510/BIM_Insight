"""The rule baseline must expose label conflicts and held-out coverage gaps."""
import json

from test_revit_feedback import normalized
from app.revit_feedback import build_evidence, compact_prompt_messages
from backend.research.revit65_rule_baseline import rule_proposal, run, RULES


def record(report, code, split, variant, choose):
    evidence = build_evidence(report, [code])
    target = rule_proposal(evidence, choose)
    return {'messages': [*compact_prompt_messages(evidence), {'role': 'assistant', 'content': json.dumps(target, ensure_ascii=False)}],
            'metadata': {'case_id': f'{split}:{variant}:{code}', 'variant': variant, 'split': split}, 'evidence': evidence}


def write(directory, splits):
    directory.mkdir()
    for split, rows in splits.items():
        (directory / (split + '.jsonl')).write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')


def test_rule_baseline_reports_conflicting_generators_and_untested_decision(normalized, tmp_path):
    failed = [r['id'] for r in normalized['criteria'] if r['status'] == 'failed']
    passed = [r['id'] for r in normalized['criteria'] if r['status'] == 'passed']
    assert failed and passed
    status, first = RULES['status_rule'], RULES['first_option_rule']
    write(tmp_path / 'data', {
        'train': [record(normalized, failed[0], 'train', 'controlled_fault', status),
                  record(normalized, failed[0], 'train', 'original', first)],
        'validation': [record(normalized, passed[0], 'validation', 'original', first)],
        'test': [record(normalized, failed[0], 'test', 'original', first)]})
    result = run(tmp_path / 'data')
    assert result['domain_accuracy'] is None
    assert result['splits']['test']['first_option_rule']['weak_label_exact_agreement'] == 1
    assert result['splits']['test']['status_rule']['weak_label_exact_agreement'] == 0
    assert result['splits']['train']['status_rule']['validator_pass'] == 2
    assert result['label_consistency']['consistent'] is False
    assert set(result['label_consistency']['conflicting_statuses']) == {'failed'}
    assert result['heldout_missing_train_decisions'] == ['failed|option_1']
