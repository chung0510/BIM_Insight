import hashlib
import json

import pytest

from app import revit_native
from test_access import access_workspace, actors, headers
from test_api import AUTH
from test_revit65 import candidate
from test_revit_routes import ready


@pytest.mark.parametrize('revoke', [False, True])
def test_native_capture_ingests_only_bound_snapshot_after_fresh_auth(access_workspace, candidate, monkeypatch, revoke):
    client, database, directory = access_workspace; cloud = ready(client)
    _, user, _, _ = actors(client)
    monkeypatch.setattr(revit_native, 'native_status', lambda: {'available': True, 'local_only': True, 'code': 'ready'})
    assert client.get('/api/revit/native/status', headers=headers(user)).json()['available'] is True
    assert client.get('/api/revit/native/status', headers=AUTH).status_code == 401
    original = b'original-unmodified-upload'
    saved = b'saved-Revit-2027-snapshot'
    async def capture(request, inspections, source_path, work_dir):
        assert source_path.read_bytes() == original and source_path.name.endswith('.rvt')
        work_dir.mkdir()
        source = work_dir / 'captured.rvt'; source.write_bytes(saved)
        raw = dict(candidate); raw['source'] = {**raw['source'], 'sha256': hashlib.sha256(saved).hexdigest()}
        report = work_dir / 'captured.json'; report.write_text(json.dumps(raw), encoding='utf-8')
        if revoke: database.auth_sessions.delete_many({'user_id': user['user']['id']})
        return {'report_path': report, 'source_path': source, 'origin_sha256': hashlib.sha256(original).hexdigest()}
    monkeypatch.setattr(revit_native, 'capture_uploaded_rvt', capture)
    response = client.post('/api/revit/reviews/extract', headers=headers(user), files={'source': ('my.rvt', original, 'application/octet-stream')})
    if revoke:
        assert response.status_code == 401 and not cloud.reviews
    else:
        assert response.status_code == 201, response.text
        review = response.json()
        assert review['source_matched'] is True and review['source_sha256'] == hashlib.sha256(saved).hexdigest()
        assert review['native_capture']['origin_sha256'] == hashlib.sha256(original).hexdigest()
        source_file = next(f for f in review['files'] if f['kind'] == 'rvt')
        download = client.get('/api/revit/reviews/' + review['id'] + '/files/' + source_file['id'], headers=headers(user))
        assert download.content == saved and len(cloud.reviews) == 1
    assert list((directory / 'tmp').glob('revit-native-*')) == []


def test_native_rejects_invalid_extension_and_report_before_persistence(access_workspace, candidate, monkeypatch):
    client, _, directory = access_workspace; cloud = ready(client)
    _, user, _, _ = actors(client)
    async def capture(*args):
        raise AssertionError('Non-RVT input must not start Revit')
    monkeypatch.setattr(revit_native, 'capture_uploaded_rvt', capture)
    response = client.post('/api/revit/reviews/extract', headers=headers(user), files={'source': ('x.exe', b'bytes')})
    assert response.status_code == 422 and not cloud.reviews


def test_revit_json_operations_are_body_bounded(access_workspace):
    client, _, _ = access_workspace
    _, user, _, _ = actors(client)
    response = client.post('/api/revit/submissions/' + 'a' * 32 + '/analysis', headers={**headers(user), 'Content-Type': 'application/json'}, content=b'x' * (70 * 1024))
    assert response.status_code == 413, response.text[:200]


@pytest.mark.parametrize('revoke_at', ['cloud_read', 'source_copy'])
def test_import_reauthenticates_after_cloud_read_and_before_cloud_write(access_workspace, candidate, monkeypatch, revoke_at):
    import shutil
    from test_revit_routes import upload
    client, database, _ = access_workspace; cloud = ready(client)
    _, user, _, _ = actors(client)
    rpc = cloud.rpc
    def revoking_rpc(operation, payload=None):
        result = rpc(operation, payload)
        if operation == 'review_get' and revoke_at == 'cloud_read':
            database.auth_sessions.delete_many({'user_id': user['user']['id']})
        return result
    monkeypatch.setattr(cloud, 'rpc', revoking_rpc)
    copy = shutil.copy2
    def revoking_copy(*args, **kwargs):
        result = copy(*args, **kwargs)
        if revoke_at == 'source_copy':database.auth_sessions.delete_many({'user_id': user['user']['id']})
        return result
    monkeypatch.setattr(shutil, 'copy2', revoking_copy)
    response = upload(client, user, candidate)
    assert response.status_code == 401, response.text[:200]
    assert not cloud.reviews
