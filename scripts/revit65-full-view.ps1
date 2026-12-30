param([switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
$workspace = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$taskRoot = Join-Path $workspace '.local\revit65-finish-20261217'
$prepare = Join-Path $taskRoot 'prepare_full_view.py'
if (-not (Test-Path -LiteralPath $prepare -PathType Leaf)) { throw 'Native full-view evidence tools are missing.' }
& (Join-Path $workspace '.venv\Scripts\python.exe') -X utf8 $prepare
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$entry = Join-Path $taskRoot 'RunFullView.ps1'
$parseTokens = $null; $parseErrors = $null
[Management.Automation.Language.Parser]::ParseFile($entry, [ref]$parseTokens, [ref]$parseErrors) | Out-Null
if ($parseErrors.Count) { throw 'Prepared full-view runner contains a syntax error.' }
if ($CheckOnly) {
    Write-Output '{"status":"full_view_prepared","native_started":false,"accepted_variant_changed":false}'
    exit 0
}
$acceptedPath = Join-Path $workspace 'data\exports\revit65_finish_2026-12-17\TEST-012-full-native-view.json'
if (Test-Path -LiteralPath $acceptedPath -PathType Leaf) {
    $accepted = Get-Content -LiteralPath $acceptedPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($accepted.visual_acceptance) {
        $protocol = Get-Content -LiteralPath (Join-Path $taskRoot 'full-view-protocol.json') -Raw -Encoding UTF8 | ConvertFrom-Json
        if ((Get-FileHash -LiteralPath $protocol.source_accepted_variant -Algorithm SHA256).Hash.ToLowerInvariant() -cne $accepted.accepted_variant_sha256) { throw 'Accepted full-view source changed.' }
        foreach ($image in $accepted.exports) {
            if ((Get-FileHash -LiteralPath $image.file -Algorithm SHA256).Hash.ToLowerInvariant() -cne $image.sha256) { throw 'Accepted full-view image changed.' }
        }
        Write-Output '{"status":"already_visually_verified_no_replay","native_started":false}'
        exit 0
    }
}
if (Get-Process Revit -ErrorAction SilentlyContinue) { throw 'Wait until Native batch finishes and close Revit normally.' }
$lockPath = Join-Path $workspace 'data\exports\revit65_recovery_2026-12-17\runner.lock'
if (Test-Path -LiteralPath $lockPath) {
    try { $lockCheck = [IO.File]::Open($lockPath, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::None); $lockCheck.Dispose() }
    catch { throw 'Qwen evaluation is active; do not run Revit and Qwen together.' }
}
$runName = 'fullview-' + [DateTime]::UtcNow.ToString('MMddHHmmss')
& $entry -RunName $runName -Aliases @('TEST-012')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$ledger = Get-Content -LiteralPath (Join-Path $taskRoot ($runName + '-progress.json')) -Raw -Encoding UTF8 | ConvertFrom-Json
if (-not $ledger.record_path) { throw ('Native full-view did not start: ' + $ledger.status) }
$record = Get-Content -LiteralPath $ledger.record_path -Raw -Encoding UTF8 | ConvertFrom-Json
$statePath = Join-Path $record.progress_root ('model-99-' + $record.task_id + '.json')
if (-not (Test-Path -LiteralPath $statePath -PathType Leaf)) { throw 'Native full-view state is missing; no capture accepted.' }
$state = Get-Content -LiteralPath $statePath -Raw -Encoding UTF8 | ConvertFrom-Json
if ($state.status -ne 'captured') { throw ('Native full-view failed at ' + $state.failed_stage + ': ' + $state.error) }
& (Join-Path $workspace '.venv\Scripts\python.exe') -X utf8 (Join-Path $taskRoot 'collect_full_view.py')
exit $LASTEXITCODE
