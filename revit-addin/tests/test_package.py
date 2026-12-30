"""Installer isolation and integrity tests; no user-profile writes or Revit launch."""
import hashlib
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
ADDIN = ROOT / "revit-addin"


def run_installer(package, install, manifests):
    assert (ADDIN / "scripts" / "Install.ps1").is_file(), "New installer is required"
    return subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "RemoteSigned", "-File", str(ADDIN / "scripts" / "Install.ps1"),
         "-PackageDirectory", str(package), "-InstallRoot", str(install), "-AddinsDirectory", str(manifests)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
    )


def package_at(path):
    path.mkdir()
    files = {}
    for name in ("BimInsight.Revit2027.dll", "BimInsight.Revit.Core.dll", "rubric.json"):
        data = ("fixture:" + name).encode()
        (path / name).write_bytes(data)
        files[name] = hashlib.sha256(data).hexdigest()
    metadata = {"schema": "bim_insight_revit_package_v1", "package_id": "abcdef0123456789", "files": files}
    (path / "package.json").write_text(json.dumps(metadata), encoding="utf-8")
    return path


def test_installer_registers_only_its_manifest_and_can_repeat(tmp_path):
    assert (ADDIN / "scripts" / "Install.ps1").is_file(), "New installer is required"
    package = package_at(tmp_path / "package")
    install, manifests = tmp_path / "installed", tmp_path / "manifests"
    manifests.mkdir()
    legacy = manifests / "BIMGrader.addin"
    legacy.write_text("old add-in must survive", encoding="utf-8")
    result = run_installer(package, install, manifests)
    assert result.returncode == 0, result.stdout + result.stderr
    manifest = manifests / "BIMInsight.addin"
    assembly = Path(ET.parse(manifest).getroot().findtext("AddIn/Assembly"))
    assert assembly.is_file() and assembly.parent == install / "abcdef0123456789"
    assert legacy.read_text(encoding="utf-8") == "old add-in must survive"
    assert run_installer(package, install, manifests).returncode == 0


def test_modified_package_does_not_replace_registered_addin(tmp_path):
    package = package_at(tmp_path / "package")
    install, manifests = tmp_path / "installed", tmp_path / "manifests"
    assert run_installer(package, install, manifests).returncode == 0
    original = (manifests / "BIMInsight.addin").read_bytes()
    (package / "BimInsight.Revit2027.dll").write_bytes(b"tampered")
    result = run_installer(package, install, manifests)
    assert result.returncode != 0
    assert "Package integrity check failed" in result.stderr
    assert (manifests / "BIMInsight.addin").read_bytes() == original
    assert (install / "abcdef0123456789" / "BimInsight.Revit2027.dll").read_bytes() == b"fixture:BimInsight.Revit2027.dll"


def test_path_traversal_in_package_metadata_is_rejected(tmp_path):
    package = package_at(tmp_path / "package")
    metadata = json.loads((package / "package.json").read_text())
    metadata["files"]["../escape.dll"] = "a" * 64
    (package / "package.json").write_text(json.dumps(metadata))
    result = run_installer(package, tmp_path / "installed", tmp_path / "manifests")
    assert result.returncode != 0
    assert "Package file not allowed" in result.stderr
    assert not (tmp_path / "manifests" / "BIMInsight.addin").exists()


def test_unrelated_manifest_is_never_replaced(tmp_path):
    package = package_at(tmp_path / "package")
    manifests = tmp_path / "manifests"
    manifests.mkdir()
    existing = manifests / "BIMInsight.addin"
    content = b'<RevitAddIns><AddIn Type="Application"><AddInId>foreign</AddInId><FullClassName>Other.Plugin</FullClassName></AddIn></RevitAddIns>'
    existing.write_bytes(content)
    result = run_installer(package, tmp_path / "installed", manifests)
    assert result.returncode != 0
    assert existing.read_bytes() == content


def test_interrupted_copy_can_be_retried(tmp_path):
    package = package_at(tmp_path / "package")
    install, manifests = tmp_path / "installed", tmp_path / "manifests"
    def quote(path):
        return "'" + str(path).replace("'", "''") + "'"
    script = (
        "function Copy-Item { [CmdletBinding()] param([string]$LiteralPath,[string]$Destination) "
        "if ($LiteralPath.EndsWith('BimInsight.Revit.Core.dll')) { throw 'simulated transfer interruption' } "
        "Microsoft.PowerShell.Management\\Copy-Item @PSBoundParameters }; "
        "& " + quote(ADDIN / "scripts/Install.ps1") + " -PackageDirectory " + quote(package)
        + " -InstallRoot " + quote(install) + " -AddinsDirectory " + quote(manifests)
    )
    interrupted = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "RemoteSigned", "-Command", script],
                                 capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    assert interrupted.returncode != 0 and "simulated transfer interruption" in interrupted.stderr
    assert not (install / "abcdef0123456789").exists(), "Only complete verified versions may become the final payload."
    assert run_installer(package, install, manifests).returncode == 0


def test_template_is_packaged_and_integrity_checked_without_changing_old_packages(tmp_path):
    package = package_at(tmp_path / "package")
    content = b'{"template_id":"separate-template-fixture"}'
    (package / 'assignment-template.json').write_bytes(content)
    metadata = json.loads((package / 'package.json').read_text())
    metadata['files']['assignment-template.json'] = hashlib.sha256(content).hexdigest()
    (package / 'package.json').write_text(json.dumps(metadata))
    install, manifests = tmp_path / 'installed', tmp_path / 'manifests'
    result = run_installer(package, install, manifests)
    assert result.returncode == 0, result.stderr
    assert (install / 'abcdef0123456789' / 'assignment-template.json').read_bytes() == content
    (package / 'assignment-template.json').write_bytes(b'tampered-template')
    result = run_installer(package, install, manifests)
    assert result.returncode != 0 and 'Package integrity check failed' in result.stderr
