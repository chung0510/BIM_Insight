"""Whole-report context with rule-derived statistics and bounded Qwen feedback."""
import copy
import json

from fastapi import HTTPException

from .revit_feedback import (
    _hash, _unique_keys, build_evidence, compact_prompt_messages, FeedbackProposal, MAX_REFERENCES,
)


CONTEXT_LABELS = {
    'personal': 'Tự kiểm cá nhân và rà soát theo ủy quyền đã lưu',
    'class_draft': 'Đánh giá lớp bản nháp đã lưu',
    'class_published': 'Đánh giá lớp đã công bố',
    'class_ungraded': 'Bài nộp chưa có đánh giá lớp',
}


def _category(row):
    points = row['points']
    return ('pending' if points is None else 'passed' if points == row['max_points']
            else 'failed' if points == 0 else 'partial')


def _statistics(rows):
    assessed = [r for r in rows if r['points'] is not None]
    earned = sum(r['points'] for r in assessed)
    return {
        'counts': {key: sum(_category(r) == key for r in rows)
                   for key in ('passed', 'partial', 'failed', 'pending')},
        'score': {'earned': earned, 'assessed_max': sum(r['max_points'] for r in assessed),
                  'assessed_count': len(assessed), 'total_points': earned if len(assessed) == 65 else None},
    }


def build_overall_evidence(report, assessment, context):
    """Use the canonical report plus a server-recomputed saved assessment, never raw prose."""
    build_evidence(report)  # Validate all 65 source rows, not only the priority subset.
    try:
        if context['kind'] not in CONTEXT_LABELS:
            raise ValueError
        rows = assessment['criteria']
        source_rows = {r['id']: r for r in report['criteria']}
        from .revit_grading import apply_automatic_overrides
        expected = copy.deepcopy(report['criteria'])
        apply_automatic_overrides(expected, assessment.get('automatic_overrides', []), report['source']['sha256'])
        expected_rows = {r['id']: r for r in expected}
        if len(rows) != 65 or len({r['id'] for r in rows}) != 65:
            raise ValueError
        for row in rows:
            original = source_rows[row['id']]
            if row['mode'] == 'automatic':
                if row != expected_rows[row['id']]:
                    raise ValueError
            elif (any(row.get(k) != v for k, v in original.items() if k not in ('points', 'status', 'review_note'))
                  or set(row) - (set(original) | {'review_note'})
                  or (row['points'] is not None and (type(row['points']) not in (int, float)
                      or row['points'] not in (0, row['max_points'] / 2, row['max_points'])
                      or row['status'] != 'manual_reviewed' or not row.get('review_note', '').strip()))
                  or (row['points'] is None and row['status'] != 'manual_pending')):
                raise ValueError
        digest = [{k: r[k] for k in ('id', 'title', 'group', 'mode', 'status', 'points', 'max_points')}
                  for r in rows]
        for row in digest:
            if 'override' in expected_rows[row['id']]:
                row['override'] = copy.deepcopy(expected_rows[row['id']]['override'])
        statistics = _statistics(digest)
        overview = {
            'criterion_count': 65, **statistics, 'assessment': {**context, 'label': CONTEXT_LABELS[context['kind']]},
            'criteria': digest,
            'groups': [{'group': group, 'criterion_count': len(group_rows), **_statistics(group_rows)}
                       for group in ('drawing', 'model') if (group_rows := [r for r in digest if r['group'] == group])],
            'strength_ids': [r['id'] for r in digest if _category(r) == 'passed'],
            'improvement_ids': [r['id'] for r in digest if _category(r) in ('failed', 'partial')],
            'pending_ids': [r['id'] for r in digest if _category(r) == 'pending'],
        }
        # Balance unresolved outcomes across drawing/model; saved zero/half review scores outrank passes.
        selected = []
        for category in ('failed', 'partial', 'pending'):
            unresolved = [r for r in rows if _category(r) == category]
            for group in ('drawing', 'model'):
                match = next((r for r in unresolved if r['group'] == group), None)
                if match and len(selected) < 4:
                    selected.append(match['id'])
        order = {'failed': 0, 'partial': 1, 'pending': 2, 'passed': 3}
        for row in sorted(rows, key=lambda r: (order[_category(r)], r['id'])):
            if len(selected) == 4:
                break
            if row['id'] not in selected:
                selected.append(row['id'])
        detail = build_evidence(report, selected)
        effective = {r['id']: r for r in rows}
        criteria, citations = [], dict(detail['citation_map'])
        for row in detail['criteria']:
            saved = effective[row['id']]
            if saved['status'] == 'manual_reviewed':
                key = row['id'] + ':saved_review'
                citations[key] = {'criterion_id': row['id'], 'kind': 'saved_manual_review',
                                  'report_id': detail['source']['report_id'], 'grade_id': context['grade_id']}
                row = {**row, 'status': 'manual_reviewed', 'points': saved['points'],
                       'observation': f"Đánh giá rà soát đã lưu ghi mốc {saved['points']/saved['max_points']*100:g}% điểm cho tiêu chí; đây là điểm đã lưu, không phải điểm Qwen cấp mới.",
                       'suggestion_options': ['Đối chiếu căn cứ rà soát đã lưu với yêu cầu của tiêu chí; bổ sung hoặc sửa nội dung được xác nhận rồi kiểm tra lại.',
                                              row['suggestion_options'][1]],
                       'evidence_ids': [*row['evidence_ids'][:MAX_REFERENCES], key],
                       'omitted_reference_count': row['omitted_reference_count'] + max(0, len(row['evidence_ids']) - MAX_REFERENCES)}
            elif saved['status'] == 'automatic_overridden':
                key = row['id'] + ':saved_override'
                citations[key] = {'criterion_id': row['id'], 'kind': 'saved_automatic_override',
                                  'report_id': detail['source']['report_id'], 'grade_id': context['grade_id'],
                                  'evidence_ids': saved['override']['evidence_ids']}
                row = {**row, 'status': 'automatic_overridden', 'points': saved['points'],
                       'observation': f"Đánh giá đã lưu điều chỉnh điểm máy từ {saved['override']['original_points']} thành {saved['points']:g}/{saved['max_points']:g} theo căn cứ; dữ kiện mô hình gốc được giữ nguyên, Qwen không cấp điểm mới.",
                       'suggestion_options': ['Đối chiếu lý do điều chỉnh và minh chứng đã lưu với yêu cầu tiêu chí; sửa hồ sơ nếu cần rồi tự kiểm lại.',
                                              row['suggestion_options'][1]],
                       'evidence_ids': [*row['evidence_ids'][:MAX_REFERENCES], key],
                       'omitted_reference_count': row['omitted_reference_count'] + max(0, len(row['evidence_ids']) - MAX_REFERENCES)}
            criteria.append(row)
        overview['priority_ids'] = selected
        c, score = statistics['counts'], statistics['score']
        summary = (f"Đối chiếu đủ 65 tiêu chí: {c['passed']} đạt, {c['partial']} đạt một phần, "
                   f"{c['failed']} chưa đạt, {c['pending']} thiếu dữ kiện. "
                   + (f"Tổng điểm đã lưu: {score['total_points']:g}/100." if score['total_points'] is not None
                      else f"Phần đã đánh giá: {score['earned']:g}/{score['assessed_max']:g}; chưa có tổng /100."))
        limitations = [*detail['limitations'],
                      'Thống kê đủ 65 mục do luật và đánh giá đã lưu tính; Qwen giải thích tối đa 4 mục ưu tiên. '
                      'Mức đạt một phần của mục rà soát lấy từ đánh giá đã lưu; Qwen không cấp điểm mới.']
        evidence = {'schema': 'bim_insight_revit_overall_evidence_v1', 'overview': overview, 'detail': detail,
                    'criteria': criteria, 'citation_map': citations,
                    'summary_options': [summary], 'limitations': limitations}
        return {**evidence, 'signature': _hash(evidence)}
    except (KeyError, ValueError, TypeError, AttributeError):
        raise HTTPException(422, 'revit_feedback_evidence_invalid') from None


def _check(evidence):
    try:
        if (evidence['schema'] != 'bim_insight_revit_overall_evidence_v1'
                or evidence['signature'] != _hash({k: v for k, v in evidence.items() if k != 'signature'})
                or len(evidence['overview']['criteria']) != 65):
            raise ValueError
        compact_prompt_messages(evidence['detail'])
    except (KeyError, ValueError, TypeError, AttributeError):
        raise HTTPException(422, 'revit_feedback_evidence_invalid') from None


def overall_prompt_messages(evidence):
    _check(evidence)
    messages = compact_prompt_messages(evidence['detail'])
    facts = json.loads(messages[1]['content'])
    view = evidence['overview']
    facts.update(summary_options=evidence['summary_options'], limitations=evidence['limitations'],
                 criteria=[{k: r[k] for k in ('id', 'title', 'mode', 'status', 'requirement', 'limitation',
                                              'observation', 'suggestion_options', 'evidence_ids')}
                           for r in evidence['criteria']],
                 coverage=[[r['id'], r['status'], r['points']] for r in view['criteria']],
                 coverage_fields=['criterion_id', 'saved_status', 'saved_points'],
                 overall={'counts': view['counts'], 'score': view['score'], 'groups': view['groups'],
                          'assessment': view['assessment']['label']})
    messages[0]['content'] += (' This is a whole-report overview. Read all 65 coverage rows as evidence. '
                               'Return findings ONLY for the supplied priority criteria, in order. '
                               'The summary and aggregate scores are computed by the backend, not predictions. '
                               'Never convert pending evidence to a fail or a pass.')
    messages[1]['content'] = json.dumps(facts, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    return messages


def validate_overall_feedback(text, evidence):
    _check(evidence)
    try:
        if not isinstance(text, str) or len(text) > 32768:
            raise ValueError
        stripped = text.strip()
        if stripped.startswith('```json') and stripped.endswith('```'):
            stripped = stripped[7:-3].strip()
        raw = json.loads(stripped, object_pairs_hook=_unique_keys,
                         parse_constant=lambda v: (_ for _ in ()).throw(ValueError()))
        if not isinstance(raw, dict) or raw.get('requires_review') is not True:
            raise ValueError
        proposal = FeedbackProposal.model_validate(raw).model_dump()
        if proposal['summary'] not in evidence['summary_options']:
            raise ValueError
        if (not isinstance(proposal['limitations'], list)
                or len(proposal['limitations']) != len(evidence['limitations'])
                or set(proposal['limitations']) != set(evidence['limitations'])):
            raise ValueError
        if [r['criterion_id'] for r in proposal['findings']] != evidence['overview']['priority_ids']:
            raise HTTPException(422, 'ai_output_invalid', headers={'X-BIM-AI-Reason': 'coverage'})
        for finding, row in zip(proposal['findings'], evidence['criteria'], strict=True):
            if (finding['evidence_ids'] != row['evidence_ids']
                    or any(evidence['citation_map'][key]['criterion_id'] != row['id'] for key in finding['evidence_ids'])
                    or finding['observation'] != row['observation']
                    or finding['suggestion'] not in row['suggestion_options']):
                raise ValueError
        return proposal
    except (KeyError, ValueError, TypeError, AttributeError):
        raise HTTPException(422, 'ai_output_invalid', headers={'X-BIM-AI-Reason': 'unsupported_claim'}) from None
