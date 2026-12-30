"""Local capture boundaries; fake only the external Revit worker, never launch Revit."""
import asyncio
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

from fastapi import HTTPException
import pytest

from app import revit_native


class ConnectedRequest:
    async def is_disconnected(self):
        return False


class CaptureWorker:
    def __init__(self, *, escape=False, error=None, wrong_hash=False):
        self.escape, self.error, self.wrong_hash = escape, error, wrong_hash

    async def run_job(self, request, arguments, output, memory_gb, **options):
        if self.error:
            return {}, self.error
        config = json.loads(Path(arguments[arguments.index('-ConfigPath') + 1]).read_text())
        work = Path(config['work_dir'])
        snapshot = work / 'capture' / 'native-source-2027.rvt'
        snapshot.parent.mkdir()
        snapshot.write_bytes(b'saved-native-snapshot')
        report = work / 'capture' / 'report.json'
        digest = hashlib.sha256(snapshot.read_bytes()).hexdigest()
        report.write_text(json.dumps({'source': {'sha256': 'b' * 64 if self.wrong_hash else digest}}))
        return {'status': 'captured', 'original_unchanged': True,
                'report_path': str(work.parent / 'outside.json' if self.escape else report),
                'source_path': str(snapshot), 'origin_sha256': config['origin_sha256']}, None


def ready(monkeypatch):
    monkeypatch.setattr(revit_native, 'native_status', lambda **_: {'available': True, 'local_only': True, 'code': 'ready'})
    monkeypatch.setattr(revit_native.psutil, 'virtual_memory', lambda: SimpleNamespace(available=8*1024**3))
    monkeypatch.setattr(revit_native, '_available_commit_bytes', lambda: 8*1024**3, raising=False)


def test_native_status_does_not_offer_capture_on_hosted_non_windows(tmp_path):
    status = revit_native.native_status(platform_name='posix', workspace_root=tmp_path)
    assert status['available'] is False and status['local_only'] is True
    assert status['code'] == 'revit_native_windows_required'


@pytest.mark.parametrize('available,commit,expected', [
    (4*1024**3-1, 8*1024**3, False), (4*1024**3, 2*1024**3, True),
    (8*1024**3, 8*1024**3, True), (8*1024**3, 2*1024**3-1, False),
    (8*1024**3, OSError('Cannot read Windows commit'), False),
])
def test_native_status_checks_the_same_startup_memory_reserve(tmp_path, monkeypatch, available, commit, expected):
    monkeypatch.setattr(revit_native, '_dotnet_sdk_available', lambda: True)
    install = tmp_path / 'Revit'
    install.mkdir()
    for name in ('Revit.exe', 'RevitAPI.dll', 'RevitAPIUI.dll'):
        (install / name).touch()
    helper = tmp_path / 'revit-addin/research/BimInsight.Revit.Corpus/CaptureUploaded.ps1'
    helper.parent.mkdir(parents=True)
    helper.touch()
    helper.with_name('MemoryReserve.ps1').touch()
    monkeypatch.setattr(revit_native.shutil, 'which', lambda _: 'dotnet')
    monkeypatch.setattr(revit_native.psutil, 'process_iter', lambda _: [])
    monkeypatch.setattr(revit_native.psutil, 'virtual_memory', lambda: SimpleNamespace(available=available))
    def read_commit():
        if isinstance(commit, OSError):
            raise commit
        return commit
    monkeypatch.setattr(revit_native, '_available_commit_bytes', read_commit, raising=False)
    status = revit_native.native_status(platform_name='nt', workspace_root=tmp_path, revit_install_dir=install)
    assert status['available'] is expected
    assert status['code'] == ('ready' if expected else 'revit_native_memory_unavailable')


def test_native_status_preserves_busy_reason_before_memory_check(tmp_path, monkeypatch):
    monkeypatch.setattr(revit_native, '_dotnet_sdk_available', lambda: True)
    install = tmp_path / 'Revit'
    install.mkdir()
    for name in ('Revit.exe', 'RevitAPI.dll', 'RevitAPIUI.dll'):
        (install / name).touch()
    helper = tmp_path / 'revit-addin/research/BimInsight.Revit.Corpus/CaptureUploaded.ps1'
    helper.parent.mkdir(parents=True)
    helper.touch()
    helper.with_name('MemoryReserve.ps1').touch()
    monkeypatch.setattr(revit_native.shutil, 'which', lambda _: 'dotnet')
    monkeypatch.setattr(revit_native.psutil, 'process_iter', lambda _: [SimpleNamespace(info={'name': 'Revit.exe'})])
    monkeypatch.setattr(revit_native.psutil, 'virtual_memory', lambda: pytest.fail('Preserve the existing Revit busy reason'))
    assert revit_native.native_status(platform_name='nt', workspace_root=tmp_path, revit_install_dir=install)['code'] == 'revit_native_busy'


def test_native_status_requires_the_memory_helper_before_accepting_uploads(tmp_path, monkeypatch):
    install = tmp_path / 'Revit'
    install.mkdir()
    for name in ('Revit.exe', 'RevitAPI.dll', 'RevitAPIUI.dll'):
        (install / name).touch()
    helper = tmp_path / 'revit-addin/research/BimInsight.Revit.Corpus/CaptureUploaded.ps1'
    helper.parent.mkdir(parents=True)
    helper.touch()
    monkeypatch.setattr(revit_native.shutil, 'which', lambda _: 'dotnet')
    monkeypatch.setattr(revit_native.psutil, 'process_iter', lambda _: [])
    monkeypatch.setattr(revit_native.psutil, 'virtual_memory', lambda: SimpleNamespace(available=8*1024**3))
    status = revit_native.native_status(platform_name='nt', workspace_root=tmp_path, revit_install_dir=install)
    assert status['available'] is False and status['code'] == 'revit_native_helper_unavailable'


def test_capture_preserves_upload_and_returns_only_bound_work_files(tmp_path, monkeypatch):
    ready(monkeypatch)
    original = tmp_path / 'original.rvt'
    original.write_bytes(b'original-rvt')
    work = tmp_path / 'work'
    receipt = asyncio.run(revit_native.capture_uploaded_rvt(ConnectedRequest(), CaptureWorker(), original, work))
    assert receipt['origin_sha256'] == hashlib.sha256(b'original-rvt').hexdigest()
    assert Path(receipt['source_path']).read_bytes() == b'saved-native-snapshot'
    assert Path(receipt['report_path']).resolve().is_relative_to(work.resolve())
    assert original.read_bytes() == b'original-rvt'
    assert (work / 'input' / 'uploaded.rvt').read_bytes() == b'original-rvt'


@pytest.mark.parametrize('worker,code', [
    (CaptureWorker(escape=True), 'revit_native_invalid_receipt'),
    (CaptureWorker(wrong_hash=True), 'revit_native_source_mismatch'),
    (CaptureWorker(error='processing_timeout'), 'processing_timeout'),
    (CaptureWorker(error='processing_memory_limit'), 'processing_memory_limit'),
])
def test_capture_rejects_unbound_output_or_reports_worker_limits(tmp_path, monkeypatch, worker, code):
    ready(monkeypatch)
    source = tmp_path / 'original.rvt'
    source.write_bytes(b'original-rvt')
    with pytest.raises(HTTPException) as error:
        asyncio.run(revit_native.capture_uploaded_rvt(ConnectedRequest(), worker, source, tmp_path / 'work'))
    assert error.value.detail == code
    assert source.read_bytes() == b'original-rvt'


def test_capture_checks_disconnect_before_starting_revit(tmp_path, monkeypatch):
    ready(monkeypatch)
    class DisconnectedRequest:
        async def is_disconnected(self):
            return True
    source = tmp_path / 'original.rvt'
    source.write_bytes(b'original-rvt')
    with pytest.raises(HTTPException) as error:
        asyncio.run(revit_native.capture_uploaded_rvt(DisconnectedRequest(), CaptureWorker(), source, tmp_path / 'work'))
    assert error.value.detail == 'inspection_cancelled'
    assert not (tmp_path / 'work' / 'capture-config.json').exists()


@pytest.mark.parametrize('limit', ['physical', 'commit', 'probe_error'])
def test_capture_rejects_low_memory_before_copy_or_worker_start(tmp_path, monkeypatch, limit):
    ready(monkeypatch)
    if limit == 'physical':
        monkeypatch.setattr(revit_native.psutil, 'virtual_memory', lambda: SimpleNamespace(available=3*1024**3))
    elif limit == 'commit':
        monkeypatch.setattr(revit_native, '_available_commit_bytes', lambda: 2*1024**3-1, raising=False)
    else:
        def unavailable():
            raise OSError('Cannot read Windows commit')
        monkeypatch.setattr(revit_native, '_available_commit_bytes', unavailable, raising=False)
    source = tmp_path / 'original.rvt'
    source.write_bytes(b'original-rvt')
    class NeverStart:
        async def run_job(self, *args, **kwargs):
            pytest.fail('A worker must not start below the host RAM reserve')
    with pytest.raises(HTTPException) as error:
        asyncio.run(revit_native.capture_uploaded_rvt(ConnectedRequest(), NeverStart(), source, tmp_path / 'work'))
    assert error.value.detail == 'revit_native_memory_unavailable'
    assert not (tmp_path / 'work').exists()
    assert source.read_bytes() == b'original-rvt'
