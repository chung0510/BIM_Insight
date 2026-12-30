"""Teacher overrides retain machine observations and source-bound reasons."""
from fastapi import HTTPException

from .revit65_contract import number


def apply_automatic_overrides(criteria, overrides, source_sha256):
    """Change only the grade's owned copy; never the imported source report."""
    try:
        if not isinstance(overrides, list) or len(overrides) > 52:
            raise ValueError
        automatic = {r['id']: r for r in criteria if r['mode'] == 'automatic'}
        normalized, seen = [], set()
        for value in overrides:
            if not isinstance(value, dict) or set(value) != {'id', 'points', 'note', 'evidence_ids'}:
                raise ValueError
            identifier = value['id']
            if identifier not in automatic or identifier in seen:
                raise ValueError
            seen.add(identifier)
            row = automatic[identifier]
            points, note, refs = number(value['points']), value['note'], value['evidence_ids']
            allowed = {'source:' + source_sha256, *(
                f"{identifier}:{ref['kind']}:{ref['element_id']}" for ref in row['evidence'])}
            if (points not in (0, number(row['max_points'])) or not isinstance(note, str)
                    or not 12 <= len(note.strip()) <= 2000 or not isinstance(refs, list)
                    or not 1 <= len(refs) <= 9 or any(not isinstance(r, str) for r in refs)
                    or len(refs) != len(set(refs)) or not set(refs) <= allowed):
                raise ValueError
            recorded = {'id': identifier, 'points': float(points), 'note': note.strip(), 'evidence_ids': list(refs)}
            row.update(status='automatic_overridden', points=float(points), override={
                'original_points': row['points'], 'original_status': row['status'],
                'note': recorded['note'], 'evidence_ids': recorded['evidence_ids']})
            normalized.append(recorded)
        return normalized
    except (ValueError, TypeError, KeyError):
        raise HTTPException(422, 'revit_automatic_override_invalid') from None
