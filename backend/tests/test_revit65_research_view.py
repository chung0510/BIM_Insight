"""The derived numeric view must not expose originals or promote TEST/AI to ground truth."""
import json
from pathlib import Path

import pytest

from backend.app.revit65_contract import fingerprint
from test_revit65 import candidate


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
    return path


def freeze(manifest, rows):
    data = json.loads(manifest.read_text('utf-8'))
    record = write(manifest.parent / 'split-freeze.json', {'schema': 'bim_insight_revit65_user_split_v1',
        'rubric_sha256': json.loads(Path(rows[0]['report']).read_text('utf-8'))['rubric_sha256'],
        'assignments': {row['source_code']: {key: row[key] for key in ('slot_id', 'split', 'group_id',
        'origin_sha256', 'source_sha256', 'report_sha256')} for row in rows}})
    data['split_freeze'] = {'record_file': str(record), 'record_sha256': fingerprint(record)}
    write(manifest, data)


@pytest.fixture
def dataset(tmp_path, candidate):
    raw = candidate
    raw['source']['file_name'] = 'Sensitive Person alice@example.com.rvt'
    raw['results'][0]['evidence'] = [{'element_id': '123', 'kind': 'view',
                                    'name': 'Alice Secret 0901234567 C:\\private\\file.rvt'}]
    source = tmp_path / 'private.rvt'
    source.write_bytes(b'private native fixture')
    raw['source']['sha256'] = fingerprint(source)
    report = write(tmp_path / 'native.json', raw)
    entry = {'source_code': 'CAL1', 'group_id': 'building-one', 'split': 'calibration', 'variant': 'original',
             'report': str(report), 'source_rvt': str(source), 'origin_sha256': fingerprint(source), 'reviews': [],
             'rights': {'status': 'approved', 'local_only': True, 'allowed_uses': ['calibration', 'evaluation']}}
    manifest = write(tmp_path / 'manifest.json', {'schema': 'bim_insight_revit65_dataset_manifest_v1', 'sources': [entry], 'training_exports_allowed': False})
    row = {'slot_id': 'CAL-001', 'source_code': entry['source_code'], 'split': entry['split'],
           'source_rvt': str(source), 'report': str(report), 'original_path': str(source),
           'group_id': entry['group_id'], 'origin_sha256': fingerprint(source),
           'source_sha256': fingerprint(source), 'report_sha256': fingerprint(report)}
    selection = write(tmp_path / 'selection.json', {'rows': [row]})
    freeze(manifest, [row])
    return manifest, selection, raw, row


def test_minimizes_pii_and_preserves_null_and_source_bytes(tmp_path, dataset):
    from backend.research.revit65_research_view import export_research_view
    manifest, selection, raw, row = dataset
    result = export_research_view(manifest, selection, tmp_path / 'out')
    data = (tmp_path / 'out/records.jsonl').read_text('utf-8')
    records = [json.loads(line) for line in data.splitlines()]
    assert len(records) == 65 and result['source_count'] == 1
    assert all(term not in data for term in ('Sensitive', 'Alice', '@', '090123', 'private', row['source_sha256'], row['group_id']))
    assert all(not r['train_eligible'] and not r['expert_accepted'] for r in records)
    assert sum(r['mode'] == 'manual' and r['points'] is None for r in records) == 13
    assert [r['points'] for r in records] == [r['points'] for r in raw['results']]
    assert fingerprint(Path(row['report'])) == row['report_sha256']
    assert result['public_release_allowed'] is False
    with pytest.raises(FileExistsError):
        export_research_view(manifest, selection, tmp_path / 'out')


@pytest.mark.parametrize('key,value', [('report_sha256', 'a' * 64), ('split', 'train'), ('group_id', 'different-building')])
def test_rejects_unbound_or_training_selection_before_writing(tmp_path, dataset, key, value):
    from backend.research.revit65_research_view import export_research_view
    manifest, selection, _, row = dataset
    row[key] = value
    write(selection, {'rows': [row]})
    with pytest.raises(ValueError):
        export_research_view(manifest, selection, tmp_path / 'out')
    assert not (tmp_path / 'out').exists()


def test_ai_review_cannot_relabel_test_or_automatic_rows(tmp_path, dataset):
    from backend.research.revit65_research_view import export_research_view
    manifest, selection, raw, row = dataset
    entry = json.loads(manifest.read_text('utf-8'))['sources'][0]
    row.update(slot_id='TEST-001', split='test')
    entry['split'] = 'test'
    write(manifest, {'schema': 'bim_insight_revit65_dataset_manifest_v1', 'sources': [entry], 'training_exports_allowed': False})
    write(selection, {'rows': [row]})
    freeze(manifest, [row])
    review = {'schema': 'bim_insight_user_delegated_ai_review_v1', 'source_report_id': raw['id'],
              'source_report_sha256': row['report_sha256'], 'model_sha256': row['source_sha256'],
              'rubric_sha256': raw['rubric_sha256'], 'expert_accepted': False, 'train_eligible': False,
              'independent_test_eligible': False, 'decisions': [{'id': 'D28', 'status': 'scored', 'points': 0,
              'fraction': 0, 'note': 'private reasoning', 'missing': []}]}
    path = write(tmp_path / 'review.json', review)
    with pytest.raises(ValueError, match='TEST'):
        export_research_view(manifest, selection, tmp_path / 'out', reviews={entry['source_code']: path})
    row.update(slot_id='CAL-001', split='calibration'); entry['split'] = 'calibration'
    write(manifest, {'schema': 'bim_insight_revit65_dataset_manifest_v1', 'sources': [entry], 'training_exports_allowed': False}); write(selection, {'rows': [row]})
    freeze(manifest, [row])
    result = export_research_view(manifest, selection, tmp_path / 'ok', reviews={entry['source_code']: path})
    records = [json.loads(line) for line in (tmp_path / 'ok/records.jsonl').read_text('utf-8').splitlines()]
    assert next(r for r in records if r['criterion_id'] == 'D28')['label_origin'] == 'delegated_ai'
    assert result['manual_scored'] == 1
    review['decisions'][0].update(id='D01', points=0 if raw['results'][0]['points'] else 2, fraction=0)
    write(path, review)
    with pytest.raises(ValueError):
        export_research_view(manifest, selection, tmp_path / 'bad', reviews={entry['source_code']: path})
    assert not (tmp_path / 'bad').exists()


def test_requires_private_research_rights_and_checks_changed_original(tmp_path, dataset):
    from backend.research.revit65_research_view import export_research_view
    manifest, selection, _, row = dataset
    data = json.loads(manifest.read_text('utf-8'))
    data['sources'][0]['rights']['status'] = 'unknown'
    write(manifest, data)
    with pytest.raises(ValueError, match='rights'):
        export_research_view(manifest, selection, tmp_path / 'out')
    data['sources'][0]['rights']['status'] = 'approved'
    write(manifest, data)
    Path(row['original_path']).write_bytes(b'changed bytes')
    with pytest.raises(ValueError, match='checksum'):
        export_research_view(manifest, selection, tmp_path / 'out')
    assert not (tmp_path / 'out').exists()


@pytest.mark.parametrize('tamper', ['slot', 'report', 'record'])
def test_rejects_selection_rebinding_against_independent_frozen_record(tmp_path, dataset, tamper):
    from backend.research.revit65_research_view import export_research_view
    manifest, selection, raw, row = dataset
    if tamper == 'slot':
        row['slot_id'] = 'CAL-099'
    elif tamper == 'report':
        raw['id'] = 'c' * 32
        write(Path(row['report']), raw)
        row['report_sha256'] = fingerprint(Path(row['report']))
    else:
        record = tmp_path / 'split-freeze.json'
        value = json.loads(record.read_text('utf-8'))
        value['assignments']['CAL1']['slot_id'] = 'CAL-099'
        write(record, value)
    write(selection, {'rows': [row]})
    with pytest.raises(ValueError, match='[Ff]r'):
        export_research_view(manifest, selection, tmp_path / 'out')
    assert not (tmp_path / 'out').exists()
