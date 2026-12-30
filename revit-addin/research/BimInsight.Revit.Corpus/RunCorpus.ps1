param(
    [string[]]$ModelIds = @('0','1','2','3','4','5','6','7','8','9','10','11','12','13','14','15','16','17','18','19','20','21','22','23','24','25','26','27','28','29','30'),
    [string]$SourceRoot = 'D:\1',
    [ValidateRange(1,120)][int]$MaxMinutesPerModel = 20,
    [int]$MaxViewsPerKind = 3,
    [ValidateRange(1,5)][int]$BatchSize = 3,
    [double]$MaxWorkingSetGiB = 4,
    [double]$MinimumAvailableGiB = 1,
    [switch]$NoPdf,
    [switch]$NoRenders,
    [switch]$SkipBuild
)
$ErrorActionPreference = 'Stop'
$workspace = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$taskRoot = Join-Path $workspace '.local\revit65-corpus-20261123'
if (-not ('BimCorpusMemory' -as [type])) {
    Add-Type -TypeDefinition 'using System; using System.Runtime.InteropServices; public static class BimCorpusMemory { [StructLayout(LayoutKind.Sequential)] public struct State { public uint Length, Load; public ulong TotalPhysical, AvailablePhysical, TotalPageFile, AvailablePageFile, TotalVirtual, AvailableVirtual, AvailableExtendedVirtual; } [DllImport("kernel32.dll")] static extern bool GlobalMemoryStatusEx(ref State state); public static ulong AvailableBytes() { State state = new State(); state.Length = (uint)Marshal.SizeOf(typeof(State)); return GlobalMemoryStatusEx(ref state) ? state.AvailablePhysical : 0; } }'
}
$groups = New-Object 'Collections.Generic.List[object]'
$pending = New-Object 'Collections.Generic.List[string]'
foreach ($id in $ModelIds) {
    $source = Join-Path $SourceRoot ($id + '.rvt')
    $large = (Test-Path -LiteralPath $source) -and (Get-Item -LiteralPath $source).Length -gt 250MB
    if ($large -or $pending.Count -ge $BatchSize) {
        if ($pending.Count) { $groups.Add($pending.ToArray()); $pending.Clear() }
    }
    if ($large) { $groups.Add([string[]]@($id)) } else { $pending.Add($id) }
}
if ($pending.Count) { $groups.Add($pending.ToArray()) }
$summary = @()
$retried = @{}
for ($groupIndex = 0; $groupIndex -lt $groups.Count; $groupIndex++) {
    $ids = [string[]]$groups[$groupIndex]
    $parameters = @{ ModelIds = $ids; SourceRoot = $SourceRoot; MaxViewsPerKind = $MaxViewsPerKind; SkipBuild = ($SkipBuild -or $summary.Count -gt 0) }
    if ($NoPdf) { $parameters.NoPdf = $true }
    if ($NoRenders) { $parameters.NoRenders = $true }
    $record = $null
    $dialogDriver = $null
    $driverStarted = $null
    $ownedRecord = $null
    $abort = $false
    $entry = [ordered]@{ source_stems = $ids; status = 'driver_failed' }
    $nativeStates = @()
    try {
        $record = (& (Join-Path $PSScriptRoot 'LaunchNative.ps1') @parameters | Out-String | ConvertFrom-Json)
        $ownedRecord = Join-Path $taskRoot ('launches\' + $record.task_id + '.json')
        $entry.task_id = $record.task_id
        $entry.record_path = $ownedRecord
        $driverExe = Join-Path $PSHOME 'powershell.exe'
        $driverScript = Join-Path $PSScriptRoot 'DriveDialogs.ps1'
        $batchMinutes = [Math]::Min(30, $MaxMinutesPerModel * $ids.Count)
        $driverArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ('"' + $driverScript + '"'), '-RecordPath', ('"' + $ownedRecord + '"'), '-MaxSeconds', ($batchMinutes * 60 + 30).ToString())
        $dialogDriver = Start-Process -FilePath $driverExe -ArgumentList $driverArgs -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $taskRoot ('driver-' + $record.task_id + '.out.log')) -RedirectStandardError (Join-Path $taskRoot ('driver-' + $record.task_id + '.err.log'))
        $driverStarted = $dialogDriver.StartTime.ToUniversalTime()
        $timer = [Diagnostics.Stopwatch]::StartNew()
        $peakMemory = 0L
        $entry.stop_reason = 'process_exited'
        while (Get-Process -Id $record.pid -ErrorAction SilentlyContinue) {
            $process = Get-Process -Id $record.pid -ErrorAction SilentlyContinue
            if ($process) { $peakMemory = [Math]::Max($peakMemory, $process.WorkingSet64) }
            $available = [BimCorpusMemory]::AvailableBytes()
            $entry.last_available_memory_bytes = $available
            if ($MaxWorkingSetGiB -gt 0 -and $peakMemory -gt ($MaxWorkingSetGiB * 1GB)) { $entry.stop_reason = 'working_set_limit'; break }
            if ($available -gt 0 -and $MinimumAvailableGiB -gt 0 -and $available -lt ($MinimumAvailableGiB * 1GB)) { $entry.stop_reason = 'available_memory_reserve'; break }
            if ($timer.Elapsed.TotalMinutes -gt $batchMinutes) { $entry.stop_reason = 'batch_timeout'; break }
            foreach ($sourceId in $ids) {
                $path = Join-Path $record.progress_root ('model-' + ([int]$sourceId).ToString('00') + '-' + $record.task_id + '.json')
                if (Test-Path -LiteralPath $path) {
                    try {
                        $current = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
                        if ($current.stage -ne 'finished' -and ([DateTime]::UtcNow - [DateTime]::Parse($current.started_utc).ToUniversalTime()).TotalMinutes -gt $MaxMinutesPerModel) { $entry.stop_reason = 'model_timeout'; break }
                    }
                    catch { $entry.progress_read_error = $_.Exception.GetType().Name }
                }
            }
            if ($entry.stop_reason -eq 'model_timeout') { break }
            Start-Sleep -Milliseconds 500
        }
        $entry.status = 'finished'
        $entry.controller_stopped_process = [bool](Get-Process -Id $record.pid -ErrorAction SilentlyContinue)
        $entry.timed_out = $entry.stop_reason -match 'timeout'
        $entry.peak_working_set_bytes = $peakMemory
        $entry.elapsed_seconds = $timer.Elapsed.TotalSeconds
    }
    catch { $entry.error = $_.Exception.Message }
    finally {
        if ($record -and $ownedRecord) {
            try { & (Join-Path $PSScriptRoot 'CleanupNative.ps1') -RecordPath $ownedRecord | Write-Verbose }
            catch { $entry.cleanup_error = $_.Exception.Message; $abort = $true }
            foreach ($sourceId in $ids) {
                $modelId = 'model-' + ([int]$sourceId).ToString('00')
                $progress = Join-Path $record.progress_root ($modelId + '-' + $record.task_id + '.json')
                try { $native = if (Test-Path -LiteralPath $progress) { Get-Content -LiteralPath $progress -Raw | ConvertFrom-Json } else { [pscustomobject]@{ model_id = $modelId; status = 'not_started' } } }
                catch { $native = [pscustomobject]@{ model_id = $modelId; status = 'unreadable_progress' } }
                $nativeStates += $native
                if ($ids.Count -gt 1 -and $native.stage -ne 'finished' -and -not $retried.ContainsKey($sourceId)) { $groups.Add([string[]]@($sourceId)); $retried[$sourceId] = $true }
            }
            $entry.models = $nativeStates
            if ($ids.Count -eq 1) { $entry.model_id = $nativeStates[0].model_id; $entry.native = $nativeStates[0] }
        }
        if ($dialogDriver) {
            $helper = Get-Process -Id $dialogDriver.Id -ErrorAction SilentlyContinue
            if ($helper) {
                if ($helper.Path -ne $driverExe -or [Math]::Abs(($helper.StartTime.ToUniversalTime() - $driverStarted).TotalSeconds) -gt 3) { $entry.driver_cleanup_error = 'Helper ownership mismatch; preserved.'; $abort = $true }
                else { Stop-Process -Id $helper.Id -Force }
            }
            $dialogDriver.Refresh()
            if ($dialogDriver.HasExited) { $entry.dialog_driver_exit_code = $dialogDriver.ExitCode }
        }
        if (Get-Process Revit -ErrorAction SilentlyContinue) { $abort = $true; $entry.remaining_revit_preserved = $true }
        $summary += $entry
        New-Item -ItemType Directory -Path $taskRoot -Force | Out-Null
        $temporary = Join-Path $taskRoot ('serial-summary-' + [Guid]::NewGuid().ToString('N') + '.tmp')
        [IO.File]::WriteAllText($temporary, ($summary | ConvertTo-Json -Depth 12), (New-Object Text.UTF8Encoding($false)))
        Move-Item -LiteralPath $temporary -Destination (Join-Path $taskRoot 'serial-summary.json') -Force
    }
    Write-Output ('Corpus group finished: ' + ($ids -join ','))
    if ($abort) { throw 'An unverified process or cleanup condition remains; progress was saved and further launches stopped.' }
}
