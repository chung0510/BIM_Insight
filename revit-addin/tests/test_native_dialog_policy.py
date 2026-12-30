"""Exercise the actual allowlist without opening or touching a desktop window."""
import json
import subprocess
from pathlib import Path


def run_policy(cases):
    root = Path(__file__).resolve().parents[2]
    source = (root / 'revit-addin/research/BimInsight.Revit.Corpus/DriveDialogs.ps1').read_text(encoding='utf-8-sig')
    policy = source.split('$action = $null', 1)[1].split('if (-not $action)', 1)[0]
    # Keep the case payload separate from shell syntax and run only the real policy.
    script = "$cases = '" + json.dumps(cases).replace("'", "''") + "' | ConvertFrom-Json\n"
    script += "$result = @(); foreach ($case in $cases) { $dialogName=$case[0]; $names=@($case[1]); $action=$null\n"
    script += policy + "\n$result += [pscustomobject]@{action=$action} }; ConvertTo-Json -InputObject @($result) -Compress"
    result = subprocess.run(['powershell.exe', '-NoProfile', '-Command', script], capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr
    return [item['action'] for item in json.loads(result.stdout)]


def test_warning_acknowledgement_requires_exact_title_zero_errors_and_ok():
    cases = [
        ('Autodesk Revit 2027', ['OK', 'Warning           --           0 Errors, 6 Warnings']),
        ('Autodesk Revit 2027', ['OK', 'Warning -- 1 Errors, 6 Warnings']),
        ('Other application', ['OK', 'Warning -- 0 Errors, 6 Warnings']),
        ('Autodesk Revit 2027', ['Cancel', 'Warning -- 0 Errors, 6 Warnings']),
        ('Autodesk Revit 2027', ['OK', 'Unrecognized problem']),
    ]
    assert run_policy(cases) == ['OK', None, None, None, None]


def test_known_missing_updater_continues_only_owned_original_copy_without_changing_preferences():
    updater = 'GRAITEC Advance BIM Designers : Graitec Advance BIM Designers add/delete geometry reactor'
    message = (f'The file original-copy was modified by the third-party updater {updater} which is not currently installed.\n\n'
               f'If you continue to edit the file, data maintained by {updater} will not be updated properly. '
               f'This may create problems when original-copy  is later opened when {updater} is present.')
    button = 'Continue working with the file.'
    cases = [
        ('Missing Third Party Updater', [message, button, 'Do not warn about this updater again and continue working with the file.']),
        ('Other application', [message, button]),
        ('Missing Third Party Updater', [message.replace('original-copy', 'user-project'), button]),
        ('Missing Third Party Updater', [message, 'Close without saving.']),
        ('Missing Third Party Updater', [message.replace('GRAITEC Advance BIM Designers', 'Unknown plugin'), button]),
        ('Missing Third Party Updater', [message.replace('updater GRAITEC', 'updater Other Plugin alongside GRAITEC'), button]),
        ('Missing Third Party Updater', [message + ' Another updater also failed.', button]),
        ('Missing Third Party Updater', [message.replace('\n', '\r\n'), button]),
    ]
    assert run_policy(cases) == [button, None, None, None, None, None, None, button]
