"""Export a minimized numeric CAL/TEST view; originals and label reasoning stay private."""
from collections import Counter
import json
from pathlib import Path
import re

from backend.app.revit65_contract import fingerprint, load_profile, read_json, require, validate_report
from backend.research.revit65_acceptance import check_public_payload
from backend.research.revit65_dataset import _path, _reviews


def export_research_view(manifest_path, selection_path, output, *, reviews=None):
    """Validate all bindings before creating a fresh, non-training research export."""
    manifest_path, selection_path, output = map(lambda p: Path(p).resolve(), (manifest_path, selection_path, output))
    if output.exists():
        raise FileExistsError('Research exports are immutable; choose a fresh output')
    manifest, selection = read_json(manifest_path), read_json(selection_path)
    require(manifest.get('schema') == 'bim_insight_revit65_dataset_manifest_v1', 'Unsupported research manifest')
    require(manifest.get('training_exports_allowed') is False, 'CAL/TEST cannot be exported for training')
    entries, rows, reviews = manifest['sources'], selection['rows'], reviews or {}
    require(1 <= len(entries) == len(rows) <= 10000, 'Selection must cover the complete manifest')
    sources = {entry['source_code']: entry for entry in entries}
    require(len(sources) == len(entries) and set(reviews) <= sources.keys(), 'Invalid source/review identity')
    profile, rubric_sha = load_profile()
    freeze_ref = manifest.get('split_freeze')
    require(isinstance(freeze_ref, dict), 'Frozen assignment record is required')
    freeze_path = _path(freeze_ref.get('record_file'), manifest_path.parent)
    require(fingerprint(freeze_path) == freeze_ref.get('record_sha256'), 'Frozen assignment checksum mismatch')
    freeze = read_json(freeze_path)
    frozen = freeze.get('assignments')
    require(freeze.get('schema') == 'bim_insight_revit65_user_split_v1' and freeze.get('rubric_sha256') == rubric_sha
            and isinstance(frozen, dict) and frozen.keys() == sources.keys(), 'Frozen assignment coverage/rubric mismatch')
    definitions = {row['id']: row for row in profile['criteria']}
    records, bindings, seen, lineage, aliases = [], [], set(), {}, {}
    for row in rows:
        code, slot, split = row['source_code'], row['slot_id'], row['split']
        require(code in sources and code not in seen and slot not in aliases.values(), 'Duplicate or unknown selection')
        require(isinstance(frozen[code], dict) and all(frozen[code].get(key) == row.get(key) for key in
                ('slot_id', 'split', 'group_id', 'origin_sha256', 'source_sha256', 'report_sha256')),
                'Frozen assignment binding mismatch')
        require(split in ('calibration', 'test') and re.fullmatch(('CAL' if split == 'calibration' else 'TEST') + r'-[0-9]{3}', slot), 'Invalid research split/slot')
        entry = sources[code]
        require(all(entry[key] == row[key] for key in ('group_id', 'origin_sha256', 'split')), 'Manifest/selection binding mismatch')
        rights = entry.get('rights', {})
        require(rights.get('status') == 'approved' and rights.get('local_only') is True
                and ('calibration' if split == 'calibration' else 'evaluation') in rights.get('allowed_uses', []),
                'Private research rights are required for this split')
        for key in ('report', 'source_rvt'):
            require(_path(entry[key], manifest_path.parent) == _path(row[key], selection_path.parent), 'Manifest/selection file mismatch')
        report_path, source_path, original_path = (_path(row[key], selection_path.parent) for key in ('report', 'source_rvt', 'original_path'))
        for path, key in ((report_path, 'report_sha256'), (source_path, 'source_sha256'), (original_path, 'origin_sha256')):
            require(fingerprint(path) == row[key], 'Input checksum mismatch: ' + key)
        normalized = validate_report(read_json(report_path))
        require(normalized['source']['sha256'] == row['source_sha256'], 'RVT/report mismatch')
        for sha in (row['origin_sha256'], row['source_sha256']):
            require(sha not in lineage or lineage[sha] == (row['group_id'], split), 'Source lineage crosses groups/splits')
            lineage[sha] = (row['group_id'], split)
        require(row['group_id'] not in aliases, 'One building cannot occupy two CAL/TEST slots')
        aliases[row['group_id']] = slot
        require(split != 'test' or (code not in reviews and not entry.get('reviews')), 'TEST labels must remain independently held out')
        paths = [str(Path(reviews[code]).resolve())] if code in reviews else entry.get('reviews', [])
        labels, inventory = _reviews({**entry, 'reviews': paths}, {'base': manifest_path.parent, 'sha256': row['report_sha256']}, normalized, definitions)
        for criterion in normalized['criteria']:
            decisions = labels.get(criterion['id'], [])
            require(len(decisions) <= 1, 'Ambiguous review revision; select one explicit version')
            label = decisions[0] if decisions else None
            require(not label or label['provenance'] == 'ai', 'This view keeps delegated AI separate from independent human reference')
            automatic = criterion['mode'] == 'automatic'
            points = criterion['points'] if automatic or label is None else label['points']
            records.append({'schema': 'bim_insight_revit65_numeric_research_v1', 'building_alias': slot,
                'split': split, 'rubric_sha256': rubric_sha, 'criterion_id': criterion['id'], 'mode': criterion['mode'],
                'max_points': criterion['max_points'], 'measured': criterion['measured'], 'points': points,
                'status': criterion['status'] if automatic or label is None else label['status'],
                'label_origin': 'native_rule' if automatic else 'delegated_ai' if label else 'unreviewed',
                'train_eligible': False, 'expert_accepted': False, 'independent_reference': False})
        bindings.append({'building_alias': slot, 'source_code': code, 'group_id': row['group_id'], 'split': split,
            'original_path': str(original_path), 'source_rvt': str(source_path), 'report_path': str(report_path),
            **{key: row[key] for key in ('origin_sha256', 'source_sha256', 'report_sha256')},
            'rights': entry['rights'], 'reviews': inventory})
        seen.add(code)
    summary = {'schema': 'bim_insight_revit65_numeric_research_summary_v1', 'source_count': len(bindings),
        'criterion_rows': len(records), 'split_sources': dict(Counter(row['split'] for row in bindings)),
        'manual_scored': sum(row['mode'] == 'manual' and row['points'] is not None for row in records),
        'unknown_rows': sum(row['points'] is None for row in records), 'rubric_sha256': rubric_sha,
        'training_exports_allowed': False, 'public_release_allowed': False, 'human_ground_truth_created': False,
        'privacy_scope': 'numeric allowlist; direct identifiers and free text omitted; originals remain private; reidentification risk not certified zero'}
    require(check_public_payload({'summary': summary, 'records': records})['safe'], 'Private field in numeric view')
    # shortcut: interrupted writes leave a partial folder; use a fresh export path until resumable publishing is needed.
    output.mkdir(parents=True)
    (output / 'private').mkdir()
    with (output / 'records.jsonl').open('x', encoding='utf-8') as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + '\n')
    for path, data in ((output / 'summary.json', summary), (output / 'private/bindings.json', {
            'manifest_sha256': fingerprint(manifest_path), 'selection_sha256': fingerprint(selection_path), 'sources': bindings})):
        with path.open('x', encoding='utf-8') as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write('\n')
    return summary
