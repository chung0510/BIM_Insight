"""Exit races must not become PID ownership bypasses or hide live mismatches."""
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / 'revit-addin/research/BimInsight.Revit.Corpus'


def test_corpus_manifest_uses_private_task_context_instead_of_installed_old_core(tmp_path):
    result = subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','RemoteSigned','-File',str(SCRIPTS / 'NewCorpusManifest.ps1'),
                             '-AssemblyPath',str(tmp_path / 'folder & native' / 'BimInsight.Revit.Corpus.dll'),
                             '-TaskId','ec55f111-1111-4444-8888-123456789012'],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=15)
    assert result.returncode == 0, result.stderr
    manifest = ET.fromstring(result.stdout)
    settings = manifest.find('ManifestSettings')
    assert settings is not None
    assert settings.findtext('UseRevitContext') == 'False'
    assert settings.findtext('UseAllContextsForDependencyResolution') == 'False'
    assert settings.findtext('ContextName') == 'BIMInsightCorpus_ec55f111111144448888123456789012'
    assert manifest.findtext('AddIn/Assembly') == str(tmp_path / 'folder & native' / 'BimInsight.Revit.Corpus.dll')


def test_process_identity_guard_allows_exit_but_rejects_live_reused_or_unreadable_pid(tmp_path):
    helper = str(SCRIPTS / 'NativeProcess.ps1').replace("'", "''")
    program = r'''
$ErrorActionPreference='Stop'
. '__HELPER__'
$record=[pscustomobject]@{pid=1234;executable='D:\Revit\Revit.exe';started_utc='2026-11-24T10:00:00.0000000Z'}
function Get-Process {param($Id,$ErrorAction) return $script:current}
function Fake($name='Revit',$path='D:\Revit\Revit.exe',$seconds=0,$exited=$false) {
 $item=[pscustomobject]@{Id=1234;ProcessName=$name;Path=$path;StartTime=([datetime]'2026-11-24T10:00:00Z').AddSeconds($seconds);HasExited=$exited}
 $item|Add-Member -MemberType ScriptMethod -Name Refresh -Value {}
 return $item
}
$results=@{}
$script:current=Fake
$results.owned=(Get-OwnedNativeProcess -Record $record).Id -eq 1234
$script:current=$null
$results.missing=$null -eq (Get-OwnedNativeProcess -Record $record)
$script:current=Fake -exited $true
$results.exited=$null -eq (Get-OwnedNativeProcess -Record $record)
$script:current=Fake
$script:current|Add-Member -MemberType ScriptProperty -Name Path -Value {$this.HasExited=$true;return $null} -Force
$results.exit_during_identity=$null -eq (Get-OwnedNativeProcess -Record $record)
$script:refreshes=0
$script:current=Fake -path $null
$script:current|Add-Member -MemberType ScriptMethod -Name Refresh -Value {
 $script:refreshes++
 if($script:refreshes -ge 3){$this.HasExited=$true}
} -Force
try {$results.delayed_exit=$null -eq (Get-OwnedNativeProcess -Record $record)} catch {$results.delayed_exit=$false}
$script:refreshes=0
$script:current=Fake -path $null
$script:current|Add-Member -MemberType ScriptMethod -Name Refresh -Value {
 $script:refreshes++
 if($script:refreshes -ge 3){$this.Path='D:\Revit\Revit.exe'}
} -Force
try {$results.delayed_identity=(Get-OwnedNativeProcess -Record $record).Id -eq 1234} catch {$results.delayed_identity=$false}
$script:refreshes=0
$script:current=Fake -path $null
$script:current|Add-Member -MemberType ScriptMethod -Name Refresh -Value {
 $script:refreshes++
 if($script:refreshes -ge 3){$this.Path='D:\Revit\Revit.exe';$this.StartTime=$this.StartTime.AddSeconds(30)}
} -Force
try {Get-OwnedNativeProcess -Record $record|Out-Null;$results.reused_after_wait=$false} catch {$results.reused_after_wait=$true}
foreach($scenario in @('wrong_path','wrong_name','reused_pid','reused_pid_subsecond','unreadable_live')) {
 $script:current=switch($scenario) {
 'wrong_path' {Fake -path 'D:\Other\Revit.exe'}
 'wrong_name' {Fake -name 'Other'}
 'reused_pid' {Fake -seconds 30}
 'reused_pid_subsecond' {Fake -seconds 0.1}
 default { $item=Fake; $item|Add-Member -MemberType ScriptProperty -Name Path -Value {throw 'denied'} -Force; $item }
 }
 try {Get-OwnedNativeProcess -Record $record|Out-Null;$results[$scenario]=$false}
 catch {$results[$scenario]=$true}
}
$results|ConvertTo-Json -Compress
'''.replace('__HELPER__',helper)
    script = tmp_path / 'identity-test.ps1'
    script.write_text(program,encoding='utf-8-sig')
    result = subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','RemoteSigned','-File',str(script)],
                            capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=15)
    assert result.returncode == 0,result.stderr
    results = json.loads(result.stdout)
    assert len(results) == 12 and all(results.values()), results
