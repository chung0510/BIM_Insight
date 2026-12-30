"""Source-bound implementation audit. Native observations are not expert ground truth."""
from collections import Counter
import math

from backend.app.revit65_contract import load_profile, require, validate_report
from backend.research.revit65_native_reference import reference_for_definition


def audit_case(report, raw_observations, building_id):
    """Recalculate each rule from primitive native rows, independently of report facts."""
    validated = validate_report(report)
    source_sha = validated['source']['sha256']
    require(raw_observations.get('source_sha256') == source_sha, 'Native source hash mismatch')
    profile, rubric_sha = load_profile()
    definitions = {d['id']: d for d in profile['criteria'] if d['mode'] == 'automatic'}
    results = {r['id']: r for r in validated['criteria']}
    output = []
    for identifier, definition in definitions.items():
        row = results[identifier]
        reference = reference_for_definition(definition, raw_observations, source_sha,
            allowed_scales=profile['allowed_drawing_scales'],
            level_tolerance_mm=profile['level_elevation_tolerance_mm'])
        fact = report['facts'].get(definition['metric'])
        measurement_matches = population_matches = None
        if reference['can_check']:
            # A failed primitive read has a status reference but no numeric reference.
            measurement_matches = (fact is not None and fact.get('value') == reference['value']) if reference['value'] is not None else row['measured'] is None
            population_matches = (fact is not None and fact.get('population') == reference['population']) if reference['population'] is not None else True
        output.append({'building_id': building_id, 'criterion_id': identifier, 'metric': definition['metric'],
            'source_sha256': source_sha, 'rubric_sha256': rubric_sha, 'max_points': definition['max_points'],
            'predicted_points': row['points'], 'predicted_status': row['status'],
            'predicted_measured': row['measured'], 'predicted_assessment_reason': row.get('assessment_reason'),
            'reference_points': reference['expected_points'], 'reference_status': reference['expected_status'],
            'reference_value': reference['value'], 'reference_population': reference['population'],
            'native_can_check': reference['can_check'], 'reference_reason': reference['reason'],
            'measurement_matches': measurement_matches, 'population_matches': population_matches})
    return output


def summarize_rule_rows(rows, expected_building_ids):
    """Report MAE/F1 for implementation agreement; retain nulls in coverage totals."""
    rows, buildings = list(rows), list(expected_building_ids)
    require(bool(buildings) and len(buildings) == len(set(buildings)) and all(isinstance(b, str) and b for b in buildings), 'Expected building IDs must be unique')
    profile, rubric_sha = load_profile()
    definitions = {d['id']: d for d in profile['criteria'] if d['mode'] == 'automatic'}
    seen, numeric, disagreements = set(), [], []
    for row in rows:
        key = row.get('building_id'), row.get('criterion_id')
        require(key[0] in buildings and key[1] in definitions and key not in seen, 'Duplicate or foreign rule-audit row')
        seen.add(key)
        maximum = definitions[key[1]]['max_points']
        require(type(row.get('max_points')) in (int, float) and row['max_points'] == maximum, 'Criterion maximum changed')
        for field in ('predicted_points', 'reference_points'):
            points = row.get(field)
            require(points is None or (type(points) in (int, float) and math.isfinite(points) and points in (0, maximum)), 'Invalid automatic points')
        require(type(row.get('native_can_check')) is bool, 'Native reference availability must be explicit')
        if row['predicted_points'] is not None and row['reference_points'] is not None and row['native_can_check']:
            numeric.append(row)
        agree = (row['native_can_check'] and row['predicted_status'] == row['reference_status']
                 and row['predicted_points'] == row['reference_points']
                 and row.get('measurement_matches') is True and row.get('population_matches') is True)
        if not agree:
            disagreements.append(row)

    def counts(group):
        pairs = [(r['predicted_points'] == r['max_points'], r['reference_points'] == r['max_points']) for r in group]
        tp = sum(a and b for a, b in pairs)
        fp = sum(a and not b for a, b in pairs)
        fn = sum(not a and b for a, b in pairs)
        tn = sum(not a and not b for a, b in pairs)
        denominator = 2 * tp + fp + fn
        return {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
                'f1': 2 * tp / denominator if denominator else None,
                'f1_reason': None if denominator else 'no_positive_predictions_or_reference'}

    per_criterion = {}
    for identifier in definitions:
        group = [r for r in numeric if r['criterion_id'] == identifier]
        per_criterion[identifier] = {'numeric_comparisons': len(group), **counts(group),
            'mae_points': math.fsum(abs(r['predicted_points'] - r['reference_points']) for r in group) / len(group) if group else None}
    pooled = counts(numeric)
    defined_f1 = [r['f1'] for r in per_criterion.values() if r['f1'] is not None]
    expected_rows = len(buildings) * len(definitions)
    machine_scored = sum(r['predicted_points'] is not None for r in rows)
    native_checked = sum(r['native_can_check'] for r in rows)
    machine_null = [r for r in rows if r['predicted_points'] is None]
    summary = {
        'schema': 'bim_insight_revit65_native_rule_audit_v1', 'rubric_sha256': rubric_sha,
        'evaluation_kind': 'independent_calculation_on_same_native_extraction',
        'positive_class': 'full_criterion_credit',
        'technical_agreement': {
            'numeric_comparisons': len(numeric),
            'mae_points': math.fsum(abs(r['predicted_points'] - r['reference_points']) for r in numeric) / len(numeric) if numeric else None,
            'mae_fraction': math.fsum(abs(r['predicted_points'] - r['reference_points']) / r['max_points'] for r in numeric) / len(numeric) if numeric else None,
            **{k: pooled[k] for k in ('tp', 'fp', 'fn', 'tn')}, 'f1_micro': pooled['f1'],
            'f1_macro': math.fsum(defined_f1) / len(defined_f1) if defined_f1 else None,
            'f1_defined_criteria': len(defined_f1), 'f1_undefined_criteria': len(definitions) - len(defined_f1),
            'per_criterion': per_criterion},
        'coverage': {'expected_buildings': len(buildings), 'buildings_with_rows': len({r['building_id'] for r in rows}),
            'expected_rows': expected_rows, 'observed_rows': len(rows), 'missing_rows': expected_rows - len(rows),
            'machine_scored_rows': machine_scored, 'machine_null_rows': len(machine_null),
            'machine_score_fraction': machine_scored / expected_rows,
            'native_reference_checked_rows': native_checked,
            'native_reference_unavailable_rows': expected_rows - native_checked,
            'numeric_comparison_fraction': len(numeric) / expected_rows,
            'machine_null_reasons': dict(Counter(r.get('predicted_assessment_reason') or 'unspecified' for r in machine_null))},
        'disagreements': disagreements,
        'acceptance': {'all_expected_native_rows_agree': len(rows) == expected_rows and not disagreements,
                       'coverage_goal_95_percent_met': machine_scored / expected_rows >= .95,
                       'independent_professional_acceptance': False},
        'professional_accuracy': {'mae_points': None, 'f1_macro': None, 'icc_2_1': None,
            'reason': 'No source-bound independent expert reference; same-extractor agreement does not validate professional design quality.'},
        'limitations': [
            'Primitive Revit observations and production facts share an extractor boundary; a common extraction error can affect both.',
            'Null rows remain in coverage denominators and are not converted to zero scores.',
            'This audit does not establish room use, author intent, correct detailing, building safety or professional accuracy.',
            'ICC cannot be inferred from repeated AI outputs or independent rule implementations.'],
    }
    return summary
