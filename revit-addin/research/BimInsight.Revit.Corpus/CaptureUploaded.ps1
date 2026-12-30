param([Parameter(Mandatory=$true)][string]$ConfigPath, [Alias('-parent-pid','parent-pid')][int]$ParentPid)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'NativeProcess.ps1')
. (Join-Path $PSScriptRoot 'MemoryReserve.ps1')
$record = $null; $driver = $null; $driverStarted = $null; $driverExe = $null
$work = [IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($ConfigPath))
$receipt = [ordered]@{ status = 'failed'; code = 'revit_native_invalid_config'; original_unchanged = $false }
try {
    if ((Get-Item -LiteralPath $ConfigPath).Length -gt 16384) { throw 'Invalid capture config.' }
    $config = Get-Content -LiteralPath $ConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
    $workspace = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
    $source = [IO.Path]::GetFullPath([string]$config.source_path)
    if ([IO.Path]::GetFullPath([string]$config.work_dir) -ine $work -or [IO.Path]::GetFullPath([string]$config.workspace_root) -ine $workspace -or
        $source -ine (Join-Path $work 'input\uploaded.rvt') -or [string]$config.origin_sha256 -notmatch '^[a-f0-9]{64}$' -or
        $config.timeout_seconds -lt 30 -or $config.timeout_seconds -gt 1800 -or $config.memory_gb -lt 2 -or $config.memory_gb -gt 16 -or
        $config.minimum_available_gb -lt 1 -or $config.minimum_available_gb -gt 8 -or -not (Test-Path -LiteralPath $source -PathType Leaf)) { throw 'Invalid capture config.' }
    $receipt.code = 'inspection_cancelled'
    if ($ParentPid -le 0 -or -not (Get-Process -Id $ParentPid -ErrorAction SilentlyContinue)) { throw 'Parent process is no longer running.' }
    $parentStarted = (Get-Process -Id $ParentPid).StartTime.ToUniversalTime()
    $receipt.code = 'revit_native_source_mismatch'
    if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -cne $config.origin_sha256) { throw 'Upload hash mismatch.' }
    $receipt.code = 'revit_native_capture_failed'
    if (-not ('BimUploadedMemory' -as [type])) {
        Add-Type -TypeDefinition 'using System; using System.Runtime.InteropServices; public static class BimUploadedMemory { [StructLayout(LayoutKind.Sequential)] public struct State { public uint Length, Load; public ulong TotalPhysical, AvailablePhysical, TotalPageFile, AvailablePageFile, TotalVirtual, AvailableVirtual, AvailableExtendedVirtual; } [DllImport("kernel32.dll")] static extern bool GlobalMemoryStatusEx(ref State state); public static ulong AvailableBytes() { State state = new State(); state.Length = (uint)Marshal.SizeOf(typeof(State)); return GlobalMemoryStatusEx(ref state) ? state.AvailablePhysical : 0; } public static ulong AvailableCommitBytes() { State state = new State(); state.Length = (uint)Marshal.SizeOf(typeof(State)); return GlobalMemoryStatusEx(ref state) ? state.AvailablePageFile : 0; } }'
    }
    $control = Join-Path $work 'control'
    $parameters = @{ SourcePath=$source; SourceRoot=(Split-Path -Parent $source); WorkspaceRoot=$workspace; TaskRoot=$control; OutputRoot=(Join-Path $work 'capture'); RevitInstallDir=[string]$config.revit_install_dir; NoRenders=$true; NoPdf=$true; ExportPlanExchange=$true }
    $record = (& (Join-Path $PSScriptRoot 'LaunchNative.ps1') @parameters | Out-String | ConvertFrom-Json)
    $recordPath = Join-Path $control 'native-process.json'
    $driverExe = Join-Path $PSHOME 'powershell.exe'
    $driverArguments = @('-NoProfile','-ExecutionPolicy','RemoteSigned','-File',('"' + (Join-Path $PSScriptRoot 'DriveDialogs.ps1') + '"'),'-RecordPath',('"' + $recordPath + '"'),'-MaxSeconds',([int]$config.timeout_seconds + 15).ToString())
    $driver = Start-Process -FilePath $driverExe -ArgumentList $driverArguments -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $control 'dialog-driver.out.log') -RedirectStandardError (Join-Path $control 'dialog-driver.err.log')
    $driverStarted = $driver.StartTime.ToUniversalTime()
    $timer = [Diagnostics.Stopwatch]::StartNew()
    $progressPath = Join-Path $record.progress_root ('uploaded-source-' + $record.task_id + '.json')
    $trimCount = 0; $lastTrimMs = -20000; $trimEvents = @()
    while ($process = Get-OwnedNativeProcess -Record $record) {
        $parent = Get-Process -Id $ParentPid -ErrorAction SilentlyContinue
        if (-not $parent -or $parent.StartTime.ToUniversalTime() -ne $parentStarted) { $receipt.code = 'inspection_cancelled'; throw 'Parent process ended.' }
        if ($timer.Elapsed.TotalSeconds -ge $config.timeout_seconds) { $receipt.code = 'processing_timeout'; throw 'Capture timed out.' }
        $memory = @{WorkingSetBytes=$process.WorkingSet64;PrivateBytes=$process.PrivateMemorySize64;AvailableBytes=[BimUploadedMemory]::AvailableBytes();AvailableCommitBytes=[BimUploadedMemory]::AvailableCommitBytes();LimitBytes=([double]$config.memory_gb * 1GB);ReserveBytes=([double]$config.minimum_available_gb * 1GB);TrimCount=$trimCount;SinceTrimMilliseconds=($timer.ElapsedMilliseconds-$lastTrimMs)}
        $action = Get-NativeMemoryAction @memory
        if ($action -eq 'trim') {
            try { $trimEvents += Invoke-OwnedRevitMemoryTrim -Record $record }
            catch { if ($_.Exception.Message -eq 'revit_task_already_ended') { break }; throw }
            $trimCount++; $lastTrimMs=$timer.ElapsedMilliseconds
            $process.Refresh()
            $memory.WorkingSetBytes=$process.WorkingSet64; $memory.PrivateBytes=$process.PrivateMemorySize64
            $memory.AvailableBytes=[BimUploadedMemory]::AvailableBytes(); $memory.AvailableCommitBytes=[BimUploadedMemory]::AvailableCommitBytes()
            $memory.TrimCount=$trimCount; $memory.SinceTrimMilliseconds=0
            $action = Get-NativeMemoryAction @memory
        }
        if ($action.StartsWith('stop_')) { $receipt.code = 'processing_memory_limit'; $receipt.memory_stop_reason=$action; throw 'Capture reached the RAM budget or reserve.' }
        $phase = 'starting_revit'
        if (Test-Path -LiteralPath $progressPath) { try { $phase = (Get-Content -LiteralPath $progressPath -Raw | ConvertFrom-Json).stage } catch { } }
        $progress = Join-Path $work 'progress.json'
        $temporary = $progress + '.tmp'
        [IO.File]::WriteAllText($temporary, (@{phase=$phase;memory=$memory;trim_events=$trimEvents} | ConvertTo-Json -Depth 5), (New-Object Text.UTF8Encoding($false)))
        Move-Item -LiteralPath $temporary -Destination $progress -Force
        Start-Sleep -Milliseconds 250
    }
    $state = Get-Content -LiteralPath $progressPath -Raw | ConvertFrom-Json
    if ($state.status -ne 'captured' -or $state.stage -ne 'finished' -or $state.original_unchanged -ne $true -or $state.snapshot_unchanged_after_close -ne $true) { throw 'Native capture did not finish with a stable source.' }
    $prefix = $work.TrimEnd('\') + '\'
    foreach ($path in @($state.plan_report_path, $state.snapshot_path)) {
        if (-not $path -or -not [IO.Path]::GetFullPath($path).StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase) -or -not (Test-Path -LiteralPath $path -PathType Leaf)) { throw 'Native output escaped its work directory.' }
    }
    $receipt = [ordered]@{status='captured'; report_path=$state.plan_report_path; source_path=$state.snapshot_path; origin_sha256=$config.origin_sha256; original_unchanged=$true}
} catch {
    if ($_.Exception.Message -eq 'revit_native_ownership_mismatch') { $receipt.code = 'revit_native_ownership_mismatch' }
    $receipt.error_type = $_.Exception.GetType().Name
} finally {
    if ($driver) {
        $helper = Get-Process -Id $driver.Id -ErrorAction SilentlyContinue
        if ($helper) {
            if ($helper.Path -ine $driverExe -or [Math]::Abs(($helper.StartTime.ToUniversalTime() - $driverStarted).TotalSeconds) -gt 3) { $receipt.status='failed'; $receipt.code='revit_native_cleanup_unverified' }
            else { Stop-Process -Id $helper.Id -Force; $helper.WaitForExit(5000) | Out-Null }
        }
    }
    $recordPath = Join-Path $work 'control\native-process.json'
    if (Test-Path -LiteralPath $recordPath) {
        try { & (Join-Path $PSScriptRoot 'CleanupNative.ps1') -RecordPath $recordPath | Write-Verbose }
        catch { $receipt.status='failed'; $receipt.code='revit_native_cleanup_unverified' }
    }
    $output = Join-Path $work 'capture-receipt.json'
    $temporary = $output + '.tmp'
    [IO.File]::WriteAllText($temporary, ($receipt | ConvertTo-Json -Depth 6), (New-Object Text.UTF8Encoding($false)))
    Move-Item -LiteralPath $temporary -Destination $output -Force
}
