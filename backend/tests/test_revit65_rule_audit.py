"""Technical agreement must expose missing cases and cannot become expert accuracy."""
from copy import deepcopy

import pytest

from app.revit65_contract import load_profile
from research.revit65_rule_audit import summarize_rule_rows

PROFILE, _ = load_profile()
AUTO = [d for d in PROFILE['criteria'] if d['mode'] == 'automatic']


def rows(building='TEST-001', value=0):
    return [dict(building_id=building, criterion_id=d['id'], max_points=d['max_points'],
                 predicted_points=value, reference_points=value, predicted_status='failed',
                 reference_status='failed', native_can_check=True, measurement_matches=True,
                 population_matches=True) for d in AUTO]


def test_missing_buildings_remain_in_denominator_and_human_metrics_stay_null():
    report = summarize_rule_rows(rows(), ['TEST-001', 'TEST-002'])
    assert report['coverage']['expected_rows'] == 104
    assert report['coverage']['machine_scored_rows'] == 52
    assert report['coverage']['machine_score_fraction'] == .5
    assert report['professional_accuracy']['mae_points'] is None
    assert report['professional_accuracy']['icc_2_1'] is None
    assert report['technical_agreement']['f1_macro'] is None
    assert report['technical_agreement']['f1_undefined_criteria'] == 52
    assert report['acceptance']['all_expected_native_rows_agree'] is False


def test_nulls_are_not_zero_and_f1_uses_full_credit_as_positive():
    data = rows()
    maximum = data[0]['max_points']
    data[0].update(predicted_points=maximum, reference_points=0,
                   predicted_status='passed', measurement_matches=False)
    data[1].update(predicted_points=None, reference_points=None,
                   predicted_status='not_assessable', reference_status='not_assessable')
    report = summarize_rule_rows(data, ['TEST-001'])
    metrics = report['technical_agreement']
    assert metrics['numeric_comparisons'] == 51
    assert metrics['mae_points'] == pytest.approx(maximum / 51)
    assert metrics['mae_fraction'] == pytest.approx(1 / 51)
    assert metrics['fp'] == 1 and metrics['tp'] == 0 and metrics['fn'] == 0
    assert metrics['f1_micro'] == 0
    assert report['coverage']['machine_null_rows'] == 1
    assert len(report['disagreements']) == 1


def test_score_agreement_does_not_hide_measurement_mismatch():
    data = rows()
    data[0]['measurement_matches'] = False
    report = summarize_rule_rows(data, ['TEST-001'])
    assert report['technical_agreement']['mae_points'] == 0
    assert report['acceptance']['all_expected_native_rows_agree'] is False
    assert report['disagreements'][0]['criterion_id'] == data[0]['criterion_id']


def test_duplicate_or_foreign_building_and_criterion_cannot_inflate_coverage():
    data = rows()
    with pytest.raises(ValueError):
        summarize_rule_rows(data + [deepcopy(data[0])], ['TEST-001'])
    with pytest.raises(ValueError):
        summarize_rule_rows(data, ['TEST-002'])
    data[0]['criterion_id'] = 'M29'
    with pytest.raises(ValueError):
        summarize_rule_rows(data, ['TEST-001'])


def test_missing_reference_does_not_become_numeric_agreement():
    data = rows()
    data[0].update(native_can_check=False, reference_status=None, reference_points=None,
                   measurement_matches=None, population_matches=None)
    report = summarize_rule_rows(data, ['TEST-001'])
    assert report['technical_agreement']['numeric_comparisons'] == 51
    assert report['coverage']['native_reference_unavailable_rows'] == 1
    assert report['acceptance']['all_expected_native_rows_agree'] is False


def test_incompatible_partial_machine_points_and_changed_maximum_are_rejected():
    data = rows()
    data[0]['predicted_points'] = data[0]['max_points'] / 2
    with pytest.raises(ValueError):
        summarize_rule_rows(data, ['TEST-001'])
    data = rows()
    data[0]['max_points'] = 999
    with pytest.raises(ValueError):
        summarize_rule_rows(data, ['TEST-001'])
