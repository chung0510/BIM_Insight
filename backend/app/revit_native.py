"""Source-bound capture through a private, owned Revit 2027 process on Windows."""
import asyncio
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import re
import tempfile

from anyio import CancelScope
from fastapi import HTTPException
import psutil
from .revit_native_assets import MANIFEST as _ASSET_MANIFEST, runtime_root, stage_assets, verify_assets

_BUNDLED_RUNTIME = bool(getattr(sys, 'frozen', False))
_ROOT = runtime_root(__file__, getattr(sys, '_MEIPASS', None) if _BUNDLED_RUNTIME else None)
_SCRIPTS = _ROOT / 'revit-addin' / 'research' / 'BimInsight.Revit.Corpus'
_GIB = 1024**3
_CAPTURE_SLOT = asyncio.Lock()
_NATIVE_REPORT_SUFFIX = 'capture/uploaded-source/' + 'a'*32 + '/private/reviews/20261218-120000-' + 'b'*32 + '/BIMInsight-plan-2.1.json'
_NATIVE_PATH_BUDGET = 239


class _MemoryStatus(ctypes.Structure):
    _fields_ = [('length', ctypes.c_uint32), ('load', ctypes.c_uint32),
                ('total_phys', ctypes.c_uint64), ('available_phys', ctypes.c_uint64),
                ('total_commit', ctypes.c_uint64), ('available_commit', ctypes.c_uint64),
                ('total_virtual', ctypes.c_uint64), ('available_virtual', ctypes.c_uint64),
                ('extended_virtual', ctypes.c_uint64)]


def _available_commit_bytes():
    status = _MemoryStatus()
    status.length = ctypes.sizeof(status)
    probe = ctypes.WinDLL('kernel32', use_last_error=True).GlobalMemoryStatusEx
    probe.argtypes = [ctypes.POINTER(_MemoryStatus)]
    probe.restype = ctypes.c_int
    if not probe(ctypes.byref(status)):
        raise ctypes.WinError(ctypes.get_last_error())
    return status.available_commit


def _memory_available():
    reserve = _settings()['minimum_available_gb'] * _GIB
    try:
        return psutil.virtual_memory().available >= reserve + 2 * _GIB and _available_commit_bytes() >= reserve
    except (OSError, psutil.Error):
        return False


def _settings():
    # These are operator-side settings; no request field selects an executable or script.
    return {
        'revit_install_dir': os.environ.get('BIM_REVIT_INSTALL_DIR') or _installed_revit_directory(),
        'timeout_seconds': max(30, min(1800, float(os.environ.get('BIM_REVIT_NATIVE_TIMEOUT_SECONDS', '600')))),
        'memory_gb': max(2, min(16, float(os.environ.get('BIM_REVIT_NATIVE_MEMORY_GB', '6')))),
        'minimum_available_gb': 2,
    }


def _installed_revit_directory():
    standard = Path(os.environ.get('ProgramW6432') or os.environ.get('ProgramFiles', r'C:\Program Files')) / 'Autodesk/Revit 2027'
    for candidate in (standard, Path(r'D:\dowload\revit\Revit 2027')):
        if all((candidate / name).is_file() for name in ('Revit.exe', 'RevitAPI.dll', 'RevitAPIUI.dll')):
            return str(candidate)
    return str(standard)


def _dotnet_sdk_available():
    executable = shutil.which('dotnet')
    if not executable: return False
    try:
        result = subprocess.run([executable, '--list-sdks'], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=5,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and any(int(m.group(1)) >= 10 for m in
        (re.match(r'^\s*(\d+)\.\d+\.\d+\S*\s+\[', row) for row in result.stdout.splitlines()) if m)


def native_status(*, platform_name=None, workspace_root=None, revit_install_dir=None):
    result = {'available': False, 'local_only': True, 'revit_version': '2027', 'code': 'revit_native_windows_required'}
    if (platform_name or os.name) != 'nt':
        return result
    install = Path(revit_install_dir or _settings()['revit_install_dir'])
    root = Path(workspace_root or _ROOT)
    if not all((install / name).is_file() for name in ('Revit.exe', 'RevitAPI.dll', 'RevitAPIUI.dll')):
        return {**result, 'code': 'revit_native_not_installed'}
    if not all((root / 'revit-addin' / 'research' / 'BimInsight.Revit.Corpus' / name).is_file()
               for name in ('CaptureUploaded.ps1', 'MemoryReserve.ps1')) or not shutil.which('dotnet'):
        return {**result, 'code': 'revit_native_helper_unavailable'}
    if _BUNDLED_RUNTIME or (root / _ASSET_MANIFEST).is_file():
        try:
            verify_assets(root)
        except (OSError, ValueError, TypeError, KeyError):
            return {**result, 'code': 'revit_native_helper_unavailable'}
    if not _dotnet_sdk_available():
        return {**result, 'code': 'revit_native_sdk_unavailable'}
    try:
        busy = any((process.info['name'] or '').lower() == 'revit.exe' for process in psutil.process_iter(['name']))
    except (psutil.AccessDenied, psutil.NoSuchProcess):
        return {**result, 'code': 'revit_native_process_status_unavailable'}
    if busy:
        return {**result, 'code': 'revit_native_busy'}
    if not _memory_available():
        return {**result, 'code': 'revit_native_memory_unavailable'}
    return {**result, 'available': True, 'code': 'ready'}


def _hash(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def _owned_file(value, work):
    if not isinstance(value, str):
        raise HTTPException(502, 'revit_native_invalid_receipt')
    path = Path(value).resolve()
    if not path.is_relative_to(work) or not path.is_file():
        raise HTTPException(502, 'revit_native_invalid_receipt')
    return path


def _cleanup(work):
    record = work / 'control' / 'native-process.json'
    if not record.is_file():
        return
    result = subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'RemoteSigned', '-File',
                             str(_SCRIPTS / 'CleanupNative.ps1'), '-RecordPath', str(record)],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            timeout=30, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    if result.returncode:
        raise HTTPException(503, 'revit_native_cleanup_unverified')


async def capture_uploaded_rvt(request, inspections, source_path: Path, work_dir: Path):
    work = Path(work_dir).resolve()
    if len(str(work / _NATIVE_REPORT_SUFFIX)) <= _NATIVE_PATH_BUDGET:
        return await _capture_at_work(request, inspections, source_path, work)
    # Revit and Windows PowerShell still use legacy path-limited APIs. Keep only
    # the owned execution tree short, then return source-bound files to its caller.
    temporary_base = Path(tempfile.gettempdir()).resolve()
    if len(str(temporary_base / ('b65-' + 'x'*16) / _NATIVE_REPORT_SUFFIX)) > _NATIVE_PATH_BUDGET:
        raise HTTPException(503, 'revit_native_path_unavailable')
    temporary = Path(tempfile.mkdtemp(prefix='b65-', dir=temporary_base)).resolve()
    preserve = False
    try:
        result = await _capture_at_work(request, inspections, source_path, temporary)
        def copy_results():
            destination = work / 'native-result'
            destination.mkdir(parents=True, exist_ok=False)
            inputs = work / 'input'
            inputs.mkdir(exist_ok=False)
            private_upload = _owned_file(str(temporary / 'input/uploaded.rvt'), temporary)
            shutil.copyfile(private_upload, inputs / 'uploaded.rvt')
            if _hash(inputs / 'uploaded.rvt') != result['origin_sha256']:
                raise HTTPException(502, 'revit_native_invalid_receipt')
            copied = {}
            for key, filename in (('report_path','BIMInsight-plan-2.1.json'), ('source_path','native-source-2027.rvt')):
                source = _owned_file(str(result[key]), temporary)
                target = destination / filename
                expected = _hash(source)
                shutil.copyfile(source, target)
                if _hash(target) != expected: raise HTTPException(502, 'revit_native_invalid_receipt')
                copied[key] = target
            return {**result, **copied}
        with CancelScope(shield=True):
            return await asyncio.to_thread(copy_results)
    except HTTPException as error:
        preserve = error.detail == 'revit_native_cleanup_unverified'
        raise
    finally:
        # Verify the exact, newly allocated absolute target before recursive delete.
        if preserve:
            work.mkdir(parents=True, exist_ok=True)
            (work / 'native-workspace.json').write_text(json.dumps({'private_workspace': str(temporary),
                'status': 'preserved_cleanup_unverified'}), encoding='utf-8')
        else:
            if temporary.parent != temporary_base or not temporary.name.startswith('b65-') or temporary.resolve() != temporary:
                raise HTTPException(503, 'revit_native_cleanup_unverified')
            shutil.rmtree(temporary)


async def _capture_at_work(request, inspections, source_path: Path, work_dir: Path):
    async with _CAPTURE_SLOT:
        if await request.is_disconnected():
            raise HTTPException(499, 'inspection_cancelled')
        status = native_status()
        if not status['available']:
            raise HTTPException(409 if status['code'] == 'revit_native_busy' else 503, status['code'])
        source = Path(source_path).resolve()
        work = Path(work_dir).resolve()
        if source.suffix.lower() != '.rvt' or not source.is_file() or source.stat().st_size == 0:
            raise HTTPException(422, 'invalid_revit_source')
        settings = _settings()
        if not _memory_available():
            raise HTTPException(503, 'revit_native_memory_unavailable')
        work.mkdir(parents=True, exist_ok=True)
        inputs = work / 'input'
        inputs.mkdir(exist_ok=False)
        upload = inputs / 'uploaded.rvt'
        origin = await asyncio.to_thread(_hash, source)
        await asyncio.to_thread(shutil.copyfile, source, upload)
        if await asyncio.to_thread(_hash, upload) != origin:
            raise HTTPException(422, 'revit_native_source_mismatch')
        try:
            native_root = stage_assets(_ROOT, work / 'native-tools') if _BUNDLED_RUNTIME or (_ROOT / _ASSET_MANIFEST).is_file() else _ROOT
        except (OSError, ValueError, TypeError, KeyError):
            raise HTTPException(503, 'revit_native_helper_unavailable') from None
        scripts = native_root / 'revit-addin/research/BimInsight.Revit.Corpus'
        config = {**settings, 'workspace_root': str(native_root), 'work_dir': str(work), 'source_path': str(upload), 'origin_sha256': origin}
        config_path = work / 'capture-config.json'
        with config_path.open('x', encoding='utf-8') as handle:
            json.dump(config, handle)
        output = work / 'capture-receipt.json'
        try:
            result, error = await inspections.run_job(request, ['-ConfigPath', str(config_path)], output,
                settings['memory_gb'], timeout=settings['timeout_seconds'] + 30,
                command=['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'RemoteSigned', '-File', str(scripts / 'CaptureUploaded.ps1')])
            if error:
                raise HTTPException(422, error)
            if result.get('status') != 'captured' or result.get('original_unchanged') is not True or result.get('origin_sha256') != origin:
                raise HTTPException(422, result.get('code', 'revit_native_capture_failed'))
            report = _owned_file(result.get('report_path'), work)
            snapshot = _owned_file(result.get('source_path'), work)
            if report.suffix.lower() != '.json' or snapshot.suffix.lower() != '.rvt' or report.stat().st_size > 128 * 1024**2:
                raise HTTPException(502, 'revit_native_invalid_receipt')
            try:
                raw = json.loads(report.read_text(encoding='utf-8'))
                bound_hash = raw['source']['sha256']
            except (ValueError, KeyError, TypeError):
                raise HTTPException(502, 'revit_native_invalid_receipt') from None
            if await asyncio.to_thread(_hash, snapshot) != bound_hash or await asyncio.to_thread(_hash, source) != origin:
                raise HTTPException(422, 'revit_native_source_mismatch')
            return {'report_path': report, 'source_path': snapshot, 'origin_sha256': origin}
        finally:
            # run_job owns and stops its children on cancellation; verify the private manifest too.
            with CancelScope(shield=True):
                await asyncio.to_thread(_cleanup, work)
