"""Fail-closed controller preflight tests; they cannot reach a Revit launch."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTROLLER = ROOT / 'revit-addin/research/BimInsight.Revit.Corpus/CaptureUploaded.ps1'


def run_controller(work, config, parent=2147483646):
    path = work / 'capture-config.json'
    path.write_text(json.dumps(config), encoding='utf-8')
    result = subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'RemoteSigned', '-File', str(CONTROLLER),
                             '-ConfigPath', str(path), '--parent-pid', str(parent)],
                            capture_output=True, text=True, timeout=15)
    receipt = work / 'capture-receipt.json'
    assert receipt.exists(), result.stdout + result.stderr
    return json.loads(receipt.read_text(encoding='utf-8-sig'))


def config_at(work):
    inputs = work / 'input'
    inputs.mkdir()
    source = inputs / 'uploaded.rvt'
    source.write_bytes(b'non-model-preflight-fixture')
    return {'work_dir': str(work), 'source_path': str(source), 'workspace_root': str(ROOT),
            'origin_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
            'revit_install_dir': r'D:\dowload\revit\Revit 2027',
            'timeout_seconds': 30, 'memory_gb': 2, 'minimum_available_gb': 2}


def test_parent_pid_contract_cancels_before_any_manifest_or_launch(tmp_path):
    receipt = run_controller(tmp_path, config_at(tmp_path))
    assert receipt['status'] == 'failed' and receipt['code'] == 'inspection_cancelled'
    assert not (tmp_path / 'control' / 'native-process.json').exists()


def test_controller_rejects_source_outside_its_upload_directory(tmp_path):
    config = config_at(tmp_path)
    config['source_path'] = str(tmp_path.parent / 'outside.rvt')
    receipt = run_controller(tmp_path, config)
    assert receipt['status'] == 'failed' and receipt['code'] == 'revit_native_invalid_config'
    assert not (tmp_path / 'control' / 'native-process.json').exists()
