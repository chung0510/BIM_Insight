from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from pymongo.errors import AutoReconnect, ConfigurationError, OperationFailure, ServerSelectionTimeoutError
import pytest

from app import main
from test_api import AUTH, TOKEN


@pytest.mark.parametrize('error,reason,retryable', [
    (ServerSelectionTimeoutError('SSL handshake failed: TLSV1_ALERT_INTERNAL_ERROR'), 'database_tls_rejected', True),
    (ServerSelectionTimeoutError('SSL CERTIFICATE_VERIFY_FAILED'), 'database_certificate_invalid', False),
    (OperationFailure('Authentication failed', code=18), 'database_authentication_failed', False),
    (OperationFailure('not authorized', code=13), 'database_permission_denied', False),
    (ConfigurationError('DNS query NXDOMAIN'), 'database_dns_unavailable', True),
    (ConfigurationError('Unsupported option'), 'database_configuration_invalid', False),
    (AutoReconnect('primary changed'), 'database_unavailable', True),
])
@pytest.mark.parametrize('path', ['/api/auth/state', '/api/projects'])
def test_database_failures_are_safe_actionable_and_consistent(tmp_path, monkeypatch, error, reason, retryable, path):
    mongo = MagicMock()
    database = mongo.__getitem__.return_value
    database.auth_users.find_one.side_effect = error
    database.auth_sessions.find_one.side_effect = error
    monkeypatch.setattr(main, 'connect_database', lambda *_: mongo)
    app = main.create_app(api_token=TOKEN, data_dir=tmp_path)
    with TestClient(app, base_url='http://127.0.0.1') as client:
        response = client.get(path, headers={**AUTH, 'X-BIM-Session': 'a' * 43})
    assert response.status_code == 503
    assert response.json() == {'detail': 'database_unavailable', 'reason': reason, 'retryable': retryable}
    assert ('Retry-After' in response.headers) == retryable
    assert str(error) not in response.text


def test_read_recovers_on_same_client_without_fallback_or_replaying_writes(tmp_path, monkeypatch):
    mongo = MagicMock()
    database = mongo.__getitem__.return_value
    database.auth_users.find_one.side_effect = [AutoReconnect('temporary outage'), {'_id': 'bootstrap'}]
    connections = []
    monkeypatch.setattr(main, 'connect_database', lambda *args: connections.append(args) or mongo)
    with TestClient(main.create_app(api_token=TOKEN, data_dir=tmp_path), base_url='http://127.0.0.1') as client:
        failed = client.get('/api/auth/state', headers=AUTH)
        assert failed.status_code == 503 and failed.json()['retryable'] is True
        assert client.get('/api/auth/state', headers=AUTH).json() == {'setup_required': False}
    assert len(connections) == 1
    database.auth_users.insert_one.assert_not_called()
    database.auth_users.update_one.assert_not_called()
    mongo.close.assert_called_once()


def test_diagnostics_never_expose_connection_credentials(tmp_path, monkeypatch):
    mongo = MagicMock()
    mongo.__getitem__.return_value.auth_users.find_one.side_effect = ServerSelectionTimeoutError(
        'TLSV1_ALERT_INTERNAL_ERROR mongodb+srv://private-user:private-secret@private.mongodb.net/secret-db')
    monkeypatch.setattr(main, 'connect_database', lambda *_: mongo)
    with TestClient(main.create_app(api_token=TOKEN, data_dir=tmp_path), base_url='http://127.0.0.1') as client:
        response = client.get('/api/auth/state', headers=AUTH)
    assert response.json()['reason'] == 'database_tls_rejected'
    for secret in ['private-user', 'private-secret', 'secret-db', 'mongodb+srv://']:
        assert secret not in response.text
