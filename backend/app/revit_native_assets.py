"""Trusted application assets for native Revit; no network or user-chosen code paths."""
from pathlib import Path
import hashlib
import json
import re
import shutil

MANIFEST = 'native-assets.json'
PROFILE = '81e23e778541b2f0023c1303e99e2b4cc3823c11ff2921b49d3b23fca6c8727c'
CORPUS = 'revit-addin/research/BimInsight.Revit.Corpus'
PROJECTS = ('revit-addin/BimInsight.Revit.Core', 'revit-addin/BimInsight.Revit2027', CORPUS)
SCRIPTS = ('CaptureUploaded.ps1', 'MemoryReserve.ps1', 'LaunchNative.ps1', 'NativeProcess.ps1',
           'CleanupNative.ps1', 'DriveDialogs.ps1', 'NewCorpusManifest.ps1')
JSON_FILES = ('revit-addin/rubric/bim-insight-arch-65-v1.json', 'revit-addin/template/bim-insight-two-story-v1.json')
REQUIRED = set(JSON_FILES) | {CORPUS + '/' + name for name in SCRIPTS} | {
    PROJECTS[0] + '/BimInsight.Revit.Core.csproj', PROJECTS[1] + '/BimInsight.Revit2027.csproj',
    CORPUS + '/BimInsight.Revit.Corpus.csproj', CORPUS + '/Application.cs', CORPUS + '/BatchConfig.cs'}


def _hash(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def runtime_root(module_file, frozen_base=None):
    return Path(frozen_base).resolve() / 'native-tools' if frozen_base else Path(module_file).resolve().parents[2]


def asset_files(root):
    root = Path(root).resolve()
    files = {}
    for project in PROJECTS:
        for path in (root / project).rglob('*'):
            if not path.is_file() or any(p.lower() in {'bin', 'obj', '.git', '.vs'} for p in path.relative_to(root).parts):
                continue
            if path.suffix.lower() in {'.cs', '.csproj', '.xaml', '.resx'}:
                files[path.relative_to(root).as_posix()] = path
    for name in (*JSON_FILES, *(CORPUS + '/' + name for name in SCRIPTS)):
        files[name] = root / name
    if not REQUIRED <= files.keys() or not all(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root) for p in files.values()):
        raise ValueError('Native build assets are incomplete or escape the application root')
    if _hash(files[JSON_FILES[0]]) != PROFILE:
        raise ValueError('Locked 65-criterion native profile changed')
    return dict(sorted(files.items()))


def make_manifest(files):
    values = {name: _hash(path) for name, path in sorted(files.items())}
    package_id = hashlib.sha256(json.dumps(values, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return {'schema': 'bim_insight_native_source_assets_v1', 'package_id': package_id,
            'profile_sha256': PROFILE, 'requires_dotnet_sdk': '10.0', 'files': values}


def verify_assets(root):
    root = Path(root).resolve()
    manifest = json.loads((root / MANIFEST).read_text(encoding='utf-8'))
    if not isinstance(manifest, dict):
        raise ValueError('Invalid native asset manifest')
    files = manifest.get('files')
    if (manifest.get('schema') != 'bim_insight_native_source_assets_v1' or not isinstance(files, dict)
            or not 1 <= len(files) <= 250 or not REQUIRED <= files.keys()):
        raise ValueError('Incomplete native asset manifest')
    if len({key.lower() for key in files}) != len(files):
        raise ValueError('Native paths collide on Windows')
    for name, expected in files.items():
        if (not isinstance(name, str) or '\\' in name or ':' in name or name.startswith('/')
                or any(p.lower() in {'', '.', '..', 'bin', 'obj', '.git', '.vs'} for p in name.split('/'))):
            raise ValueError('Unsafe native asset path')
        path = root / name
        allowed = name in JSON_FILES or name in {CORPUS + '/' + p for p in SCRIPTS} or (
            any(name.startswith(project + '/') for project in PROJECTS) and path.suffix.lower() in {'.cs', '.csproj', '.xaml', '.resx'})
        if (not allowed or path.is_symlink() or not path.resolve().is_relative_to(root) or not path.is_file()
                or not isinstance(expected, str) or not re.fullmatch('[0-9a-f]{64}', expected)
                or _hash(path) != expected):
            raise ValueError('Native asset identity mismatch')
    digest = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if manifest.get('package_id') != digest or manifest.get('profile_sha256') != PROFILE or files[JSON_FILES[0]] != PROFILE:
        raise ValueError('Native package identity mismatch')
    return manifest


def stage_assets(root, destination):
    root, destination = Path(root).resolve(), Path(destination)
    manifest = verify_assets(root)
    if destination.exists() or destination.is_symlink() or destination.resolve().is_relative_to(root):
        raise ValueError('Native assets require a new private task directory outside the installed bundle')
    destination.mkdir(parents=True, exist_ok=False)
    for name, expected in manifest['files'].items():
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, target)
        if _hash(target) != expected:
            raise ValueError('Staged native asset differs from its package')
    shutil.copyfile(root / MANIFEST, destination / MANIFEST)
    verify_assets(destination)
    return destination
