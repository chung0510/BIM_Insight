"""Reproduce the frozen-install path/resource defect without launching Revit or writing a profile."""
from pathlib import Path
import asyncio
import hashlib
import json
import shutil
import pytest

from app.revit_native_assets import CORPUS, MANIFEST, asset_files, make_manifest, runtime_root, stage_assets, verify_assets

ROOT = Path(__file__).resolve().parents[2]


def test_frozen_assets_use_pyinstaller_data_root_not_development_parent(tmp_path):
    bundle = tmp_path / 'backend/_internal'
    assert runtime_root(bundle / 'app/revit_native.py', frozen_base=bundle) == bundle / 'native-tools'


def test_source_runtime_keeps_existing_checkout_root(tmp_path):
    assert runtime_root(tmp_path / 'backend/app/revit_native.py') == tmp_path


def test_bundle_includes_buildable_native_projects_helpers_and_locked_assignment():
    files = asset_files(ROOT)
    required = {'revit-addin/research/BimInsight.Revit.Corpus/CaptureUploaded.ps1',
                'revit-addin/research/BimInsight.Revit.Corpus/MemoryReserve.ps1',
                'revit-addin/research/BimInsight.Revit.Corpus/BimInsight.Revit.Corpus.csproj',
                'revit-addin/BimInsight.Revit2027/BimInsight.Revit2027.csproj',
                'revit-addin/BimInsight.Revit.Core/BimInsight.Revit.Core.csproj',
                'revit-addin/rubric/bim-insight-arch-65-v1.json',
                'revit-addin/template/bim-insight-two-story-v1.json'}
    assert required <= files.keys()
    assert not any(set(Path(name).parts) & {'bin', 'obj', '.git'} for name in files)
    assert not any(name.endswith(('.rvt', '.ifc', '.dll', '.exe', '.env')) for name in files)


@pytest.fixture
def bundle(tmp_path):
    source = tmp_path / 'bundle/native-tools'
    source.mkdir(parents=True)
    files = asset_files(ROOT)
    for name, path in files.items():
        target = source / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    (source / MANIFEST).write_text(json.dumps(make_manifest(files)), encoding='utf-8')
    return source


def test_packaged_sources_are_built_only_in_private_task_copy(bundle, tmp_path):
    expected = verify_assets(bundle)
    destination = stage_assets(bundle, tmp_path / 'job/native-tools')
    assert verify_assets(destination) == expected
    staged = destination / CORPUS / 'CaptureUploaded.ps1'
    original = bundle / CORPUS / 'CaptureUploaded.ps1'
    staged.write_text('private-change')
    assert original.read_text() != 'private-change'
    with pytest.raises(ValueError):
        stage_assets(bundle, destination)


@pytest.mark.parametrize('name', ['../escape.cs', '/absolute.cs', 'C:/escape.cs', 'revit-addin/obj/evil.cs', 'data/settings.json'])
def test_invalid_packaged_paths_fail_before_task_writes(bundle, tmp_path, name):
    manifest = json.loads((bundle / MANIFEST).read_text())
    manifest['files'][name] = 'a' * 64
    (bundle / MANIFEST).write_text(json.dumps(manifest))
    destination = tmp_path / 'job/native-tools'
    with pytest.raises(ValueError):
        stage_assets(bundle, destination)
    assert not destination.exists()
    assert not (tmp_path / 'escape.cs').exists()


def test_corrupted_or_incomplete_native_assets_are_not_launched(bundle, tmp_path):
    (bundle / CORPUS / 'CaptureUploaded.ps1').write_text('modified')
    with pytest.raises(ValueError):
        stage_assets(bundle, tmp_path / 'job/native-tools')
    assert not (tmp_path / 'job/native-tools').exists()


def test_malformed_manifest_fails_closed(bundle):
    (bundle / MANIFEST).write_text('[]')
    with pytest.raises(ValueError):
        verify_assets(bundle)


def test_frozen_runtime_cannot_fall_back_to_unverified_helpers_when_manifest_is_missing(bundle, tmp_path, monkeypatch):
    from app import revit_native
    (bundle / MANIFEST).unlink()
    install = tmp_path / 'Revit'
    install.mkdir()
    for name in ('Revit.exe', 'RevitAPI.dll', 'RevitAPIUI.dll'):
        (install / name).touch()
    monkeypatch.setattr(revit_native, '_BUNDLED_RUNTIME', True)
    monkeypatch.setattr(revit_native.shutil, 'which', lambda _: 'dotnet')
    status = revit_native.native_status(platform_name='nt', workspace_root=bundle, revit_install_dir=install)
    assert status['code'] == 'revit_native_helper_unavailable'


def test_standard_windows_install_is_detected_without_the_developer_D_drive(tmp_path, monkeypatch):
    from app import revit_native
    install = tmp_path / 'Program Files/Autodesk/Revit 2027'
    install.mkdir(parents=True)
    for name in ('Revit.exe', 'RevitAPI.dll', 'RevitAPIUI.dll'):
        (install / name).touch()
    monkeypatch.setenv('ProgramW6432', str(tmp_path / 'Program Files'))
    monkeypatch.delenv('BIM_REVIT_INSTALL_DIR', raising=False)
    assert Path(revit_native._settings()['revit_install_dir']) == install


def test_frozen_capture_uses_private_staged_helper_and_workspace(bundle, tmp_path, monkeypatch):
    from app import revit_native
    from test_revit_native import CaptureWorker, ConnectedRequest, ready
    ready(monkeypatch)
    monkeypatch.setattr(revit_native, '_ROOT', bundle)
    original = tmp_path / 'original.rvt'
    original.write_bytes(b'uploaded-rvt')
    class PackagedWorker(CaptureWorker):
        async def run_job(self, request, arguments, output, memory_gb, **options):
            config = json.loads(Path(arguments[1]).read_text())
            private_work = Path(config['work_dir'])
            assert Path(config['workspace_root']) == private_work / 'native-tools'
            assert not Path(config['workspace_root']).resolve().is_relative_to(bundle.resolve())
            assert options['command'][-1] == str(private_work / 'native-tools' / CORPUS / 'CaptureUploaded.ps1')
            assert verify_assets(Path(config['workspace_root'])) == verify_assets(bundle)
            return await super().run_job(request, arguments, output, memory_gb, **options)
    asyncio.run(revit_native.capture_uploaded_rvt(ConnectedRequest(), PackagedWorker(), original, tmp_path / 'work'))
    assert original.read_bytes() == b'uploaded-rvt'
