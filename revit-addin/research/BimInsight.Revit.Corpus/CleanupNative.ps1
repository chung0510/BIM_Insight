param([string]$RecordPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..\.local\revit65-corpus-20261123\native-process.json')))
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'NativeProcess.ps1')
$record = Get-Content -LiteralPath $RecordPath -Raw | ConvertFrom-Json
$expectedManifest = Join-Path $env:APPDATA 'Autodesk\Revit\Addins\2027\BIMInsight.Revit65Corpus.addin'
if ($record.manifest -ne $expectedManifest -or [IO.Path]::GetFileName($record.assembly) -ne 'BimInsight.Revit.Corpus.dll' -or -not [Guid]::TryParse($record.task_id, [ref]([Guid]::Empty))) { throw 'Task ownership record mismatch; preserved.' }
if (Test-Path -LiteralPath $expectedManifest) {
    [xml]$manifest = Get-Content -LiteralPath $expectedManifest -Raw
    if ($manifest.RevitAddIns.AddIn.AddInId -ne 'E12F7C65-2026-4B23-A631-231165000001' -or $manifest.RevitAddIns.AddIn.FullClassName -ne 'BimInsight.Revit.Corpus.Application' -or $manifest.RevitAddIns.AddIn.Assembly -ne $record.assembly -or (Get-FileHash -LiteralPath $expectedManifest -Algorithm SHA256).Hash.ToLowerInvariant() -ne $record.manifest_sha256) { throw 'Manifest ownership mismatch; preserved.' }
}
$process = Get-OwnedNativeProcess -Record $record
# A force-stopped Revit can leave its own graphics worker alive briefly. Do not carry that RAM into the next model.
$expectedWorker = Join-Path (Split-Path -Parent $record.executable) 'RevitWorker.exe'
$workerRows = if ([int]$record.pid -gt 0) { @(Get-CimInstance Win32_Process -Filter ('ParentProcessId=' + [int]$record.pid) -ErrorAction SilentlyContinue | Where-Object {$_.Name -eq 'RevitWorker.exe'}) } else { @() }
foreach ($row in $workerRows) {
    $worker=Get-Process -Id $row.ProcessId -ErrorAction SilentlyContinue
    if (-not $worker -or $worker.Path -ne $expectedWorker) { continue }
    $age=($worker.StartTime.ToUniversalTime()-[DateTime]::Parse($record.started_utc).ToUniversalTime()).TotalSeconds
    if ($age -lt 0 -or (-not $process -and $age -gt 120)) { continue }
    Stop-Process -Id $worker.Id -Force
    $worker.WaitForExit(5000) | Out-Null
}
if ($process) {
    Stop-Process -Id $process.Id -Force
    $process.WaitForExit(10000) | Out-Null
}
if (Test-Path -LiteralPath $expectedManifest) { Remove-Item -LiteralPath $expectedManifest -Force }
Write-Output 'Only the task-owned corpus process and corpus manifest were cleaned.'
