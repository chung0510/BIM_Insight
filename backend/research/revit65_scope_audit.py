"""Read full native phase/option evidence; never infer room purpose or award points."""
import re


def audit_scope(capture, expected_source_sha256):
    if (not isinstance(capture, dict) or capture.get('schema') != 'bim_insight_revit65_scope_evidence_v1'
            or not isinstance(expected_source_sha256, str)
            or not re.fullmatch('[0-9a-f]{64}', expected_source_sha256)
            or capture.get('source_sha256') != expected_source_sha256):
        raise ValueError('Scope evidence is not bound to this native snapshot.')
    phases, options, elements = (capture.get(key) for key in ('phases', 'design_options', 'elements'))
    if any(not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows)
           for rows in (phases, options, elements)):
        raise ValueError('Invalid scope populations.')

    def ids(rows, key):
        values = [row.get(key) for row in rows]
        if any(not isinstance(value, str) or not re.fullmatch('[0-9]+', value) for value in values) or len(set(values)) != len(values):
            raise ValueError('Invalid or duplicate native identifiers.')
        return set(values)

    phase_ids, option_ids = ids(phases, 'id'), ids(options, 'id')
    ids(elements, 'element_id')
    incomplete = (not phase_ids or not elements or capture.get('read_errors') != []
                  or any(type(capture.get(key)) is not int or capture[key] != len(elements)
                         for key in ('population_count', 'scanned_count')))
    effective, used_options, issues = set(), set(), set()
    nonphasable = 0
    for element in elements:
        references = ('created_phase_id', 'demolished_phase_id', 'room_phase_id', 'design_option_id')
        if any(key not in element for key in references):
            incomplete = True
        for key in references:
            value = element.get(key)
            if value is not None and (not isinstance(value, str) or not re.fullmatch('[0-9]+', value)):
                raise ValueError('Invalid native phase or option reference.')
        if (element.get('errors') != [] or not isinstance(element.get('has_phases'), bool)
                or not isinstance(element.get('class'), str) or not element['class']):
            incomplete = True
        if element.get('has_phases') is True:
            created = element.get('created_phase_id')
            if created is None:
                issues.add('phasable_element_without_created_phase')
            else:
                effective.add(created)
            demolished = element.get('demolished_phase_id')
            if demolished is not None:
                issues.add('demolished_elements_present')
                if demolished not in phase_ids:
                    issues.add('unregistered_phase_reference')
        else:
            nonphasable += 1
        room_phase = element.get('room_phase_id')
        if element.get('class') == 'Room' and room_phase is None:
            incomplete = True
            issues.add('room_phase_unavailable')
        if room_phase is not None:
            effective.add(room_phase)
        option = element.get('design_option_id')
        if option is not None:
            used_options.add(option)
    if effective - phase_ids:
        issues.add('unregistered_phase_reference')
    if len(effective) > 1:
        issues.add('multiple_effective_phases')
    if used_options - option_ids:
        issues.add('unregistered_design_option_reference')
    phase_issues = issues - {'unregistered_design_option_reference'}
    return {
        'source_sha256': expected_source_sha256,
        'phase_status': ('insufficient_evidence' if incomplete or not effective else
                         'requires_scope_correction' if phase_issues else 'verified_single_effective_phase'),
        'single_option_status': ('insufficient_evidence' if incomplete else
                                 'requires_explicit_option_scope' if used_options else 'verified_main_model_only'),
        'registered_phase_count': len(phase_ids), 'effective_phase_ids': sorted(effective),
        'unused_phase_ids': sorted(phase_ids - effective), 'used_design_option_ids': sorted(used_options),
        'unused_design_option_ids': sorted(option_ids - used_options), 'issues': sorted(issues),
        'scanned_elements': len(elements), 'nonphasable_count': nonphasable,
        'full_brief_compliance': False,
        'limitation': 'Full population phase evidence does not establish storey use, room program, correct detailing or an independent professional reference.'}
