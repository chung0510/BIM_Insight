"""Installed runtime prerequisites and native path limits; no Revit process is launched."""
import asyncio
import json
import pytest
from fastapi import HTTPException
import shutil
import tempfile
from pathlib import Path
from types import SimpleNamespace

from app import revit_native
from test_revit_native import CaptureWorker, ConnectedRequest, ready

REPORT_SUFFIX = 'capture/uploaded-source/' + 'a'*32 + '/private/reviews/20261218-120000-' + 'b'*32 + '/BIMInsight-plan-2.1.json'


def test_runtime_only_dotnet_cannot_be_reported_ready(tmp_path, monkeypatch):
    install = tmp_path / 'Revit'
    install.mkdir()
    for name in ('Revit.exe', 'RevitAPI.dll', 'RevitAPIUI.dll'): (install / name).touch()
    helper = tmp_path / 'revit-addin/research/BimInsight.Revit.Corpus/CaptureUploaded.ps1'
    helper.parent.mkdir(parents=True); helper.touch(); helper.with_name('MemoryReserve.ps1').touch()
    monkeypatch.setattr(revit_native.shutil, 'which', lambda _: 'dotnet')
    monkeypatch.setattr(revit_native, '_dotnet_sdk_available', lambda: False, raising=False)
    monkeypatch.setattr(revit_native.psutil, 'process_iter', lambda _: [])
    monkeypatch.setattr(revit_native, '_memory_available', lambda: True)
    result = revit_native.native_status(platform_name='nt', workspace_root=tmp_path, revit_install_dir=install)
    assert not result['available'] and result['code'] == 'revit_native_sdk_unavailable'


def test_long_installed_job_runs_in_short_owned_workspace_then_returns_owned_results(tmp_path, monkeypatch):
    ready(monkeypatch)
    original = tmp_path / 'original.rvt'; original.write_bytes(b'original-rvt')
    work = tmp_path / ('installed-appdata-' + 'a'*80) / 'job'
    assert len(str(work / REPORT_SUFFIX)) > 239
    observed = []
    class ShortWorker(CaptureWorker):
        async def run_job(self, request, arguments, output, memory_gb, **options):
            config = json.loads(Path(arguments[1]).read_text())
            native_work = Path(config['work_dir']); observed.append(native_work)
            assert len(str(native_work / REPORT_SUFFIX)) <= 239
            assert native_work != work
            return await super().run_job(request, arguments, output, memory_gb, **options)
    receipt = asyncio.run(revit_native.capture_uploaded_rvt(ConnectedRequest(), ShortWorker(), original, work))
    assert Path(receipt['source_path']).resolve().is_relative_to(work.resolve())
    assert Path(receipt['report_path']).resolve().is_relative_to(work.resolve())
    assert Path(receipt['source_path']).read_bytes() == b'saved-native-snapshot'
    assert observed and all(not p.exists() for p in observed)
    assert original.read_bytes() == b'original-rvt'


@pytest.mark.parametrize('versions,expected', [('',False), ('8.0.400 [C:/dotnet/sdk]',False),
    ('9.0.100 [C:/dotnet/sdk]',False), ('10.0.100 [C:/dotnet/sdk]',True),
    ('9.0.100 [C:/dotnet/sdk]\n10.0.101 [C:/dotnet/sdk]',True)])
def test_sdk_probe_requires_a_compatible_sdk_not_only_a_runtime(monkeypatch, versions, expected):
    monkeypatch.setattr(revit_native.shutil, 'which', lambda _: 'dotnet')
    monkeypatch.setattr(revit_native.subprocess, 'run', lambda *a,**kw: SimpleNamespace(returncode=0,stdout=versions))
    assert revit_native._dotnet_sdk_available() is expected


def test_even_temp_directory_must_fit_before_starting_any_native_worker(tmp_path, monkeypatch):
    ready(monkeypatch)
    source = tmp_path / 'source.rvt'; source.write_bytes(b'original')
    work = tmp_path / ('installed-' + 'w'*90) / 'job'
    monkeypatch.setattr(revit_native.tempfile, 'gettempdir', lambda: str(tmp_path / ('temp-' + 't'*90)))
    class NeverWorker:
        async def run_job(self, *args, **kwargs): raise AssertionError('No native worker may start on an over-budget path')
    with pytest.raises(HTTPException) as error:
        asyncio.run(revit_native.capture_uploaded_rvt(ConnectedRequest(), NeverWorker(), source, work))
    assert error.value.detail == 'revit_native_path_unavailable'
    assert not work.exists() and source.read_bytes() == b'original'


def test_uncertain_native_ownership_keeps_short_work_for_owned_cleanup(tmp_path, monkeypatch):
    ready(monkeypatch)
    source = tmp_path / 'source.rvt'; source.write_bytes(b'original')
    work = tmp_path / ('installed-' + 'w'*90) / 'job'
    def uncertain(_): raise HTTPException(503, 'revit_native_cleanup_unverified')
    monkeypatch.setattr(revit_native, '_cleanup', uncertain)
    with pytest.raises(HTTPException) as error:
        asyncio.run(revit_native.capture_uploaded_rvt(ConnectedRequest(), CaptureWorker(), source, work))
    assert error.value.detail == 'revit_native_cleanup_unverified'
    pointer = json.loads((work / 'native-workspace.json').read_text())
    preserved = Path(pointer['private_workspace']).resolve()
    assert preserved.parent == Path(tempfile.gettempdir()).resolve() and preserved.name.startswith('b65-')
    assert preserved.is_dir() and (preserved / 'input/uploaded.rvt').read_bytes() == b'original'
    # This fixture owns the exact new directory and has verified its absolute target.
    shutil.rmtree(preserved)
