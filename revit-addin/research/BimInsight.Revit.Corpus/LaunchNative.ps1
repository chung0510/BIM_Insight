param(
    [string[]]$ModelIds = @('0'),
    [string]$SourceRoot = 'D:\1',
    [string]$SourcePath = '',
    [string]$WorkspaceRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..')),
    [string]$TaskRoot = '',
    [string]$OutputRoot = '',
    [string]$RevitInstallDir = 'D:\dowload\revit\Revit 2027',
    [int]$MaxViewsPerKind = 3,
    [switch]$NoPdf,
    [switch]$NoRenders,
    [switch]$PrivateOriginalRenders,
    [switch]$ExportPlanExchange,
    [switch]$CaptureAuditInputs,
    [string[]]$BuildingStoryLevelIds = @(),
    [string]$RoofLevelId = '',
    [switch]$SkipBuild
)
$ErrorActionPreference = 'Stop'
if ($PrivateOriginalRenders -and $NoRenders) { throw 'Original private evidence requires render exports.' }
if (Get-Process Revit -ErrorAction SilentlyContinue) { throw 'Revit is already open; preserve user work and finish the existing process first.' }
if (-not $TaskRoot) { $TaskRoot = Join-Path $WorkspaceRoot '.local\revit65-corpus-20261123' }
if (-not $OutputRoot) { $OutputRoot = Join-Path $WorkspaceRoot 'data\exports\revit65_corpus_2026-11-23' }
$TaskRoot = [IO.Path]::GetFullPath($TaskRoot)
$SourceRoot = [IO.Path]::GetFullPath($SourceRoot)
if ($SourcePath) {
    $SourcePath = [IO.Path]::GetFullPath($SourcePath)
    if ([IO.Path]::GetExtension($SourcePath) -ine '.rvt' -or -not (Test-Path -LiteralPath $SourcePath -PathType Leaf)) { throw 'Provide one existing local RVT source.' }
    $SourceRoot = [IO.Path]::GetDirectoryName($SourcePath)
}
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$native = Join-Path $TaskRoot 'native'
if ($ModelIds.Count -lt 1 -or $MaxViewsPerKind -lt 1 -or $MaxViewsPerKind -gt 10) { throw 'Provide at least one model and a view limit from one to ten.' }
$manifest = Join-Path $env:APPDATA 'Autodesk\Revit\Addins\2027\BIMInsight.Revit65Corpus.addin'
if (Test-Path -LiteralPath $manifest) { throw 'The corpus manifest already exists; run the ownership-checked cleanup before another launch.' }
New-Item -ItemType Directory -Path $native -Force | Out-Null
if (-not $SkipBuild) {
    & dotnet build (Join-Path $PSScriptRoot 'BimInsight.Revit.Corpus.csproj') -c Release -o $native ('-p:RevitInstallDir=' + $RevitInstallDir) | Write-Verbose
    if ($LASTEXITCODE -ne 0) { throw 'Corpus build failed; Revit was not launched.' }
}
$assembly = Join-Path $native 'BimInsight.Revit.Corpus.dll'
if (-not (Test-Path -LiteralPath $assembly)) { throw 'The compiled corpus assembly is missing.' }
$taskId = [Guid]::NewGuid().ToString('D')
$models = if ($SourcePath) {
    [ordered]@{ model_id = 'uploaded-source'; source_path = $SourcePath; expected_sha256 = (Get-FileHash -LiteralPath $SourcePath -Algorithm SHA256).Hash.ToLowerInvariant() }
} else { foreach ($id in $ModelIds) {
    if ($id -notmatch '^\d{1,2}$') { throw 'For this corpus, supply numeric source stems such as 0, 7 or 30.' }
    $source = Join-Path $SourceRoot ($id + '.rvt')
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw ('Missing source: ' + $source) }
    [ordered]@{ model_id = 'model-' + ([int]$id).ToString('00'); source_path = $source; expected_sha256 = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() }
} }
if (@($models).Count -ne @($models | ForEach-Object { $_.model_id } | Select-Object -Unique).Count) { throw 'Model IDs must be unique.' }
$config = [ordered]@{
    task_id = $taskId; source_root = $SourceRoot; output_root = $OutputRoot; progress_root = (Join-Path $TaskRoot 'progress');
    rubric_path = (Join-Path $WorkspaceRoot 'revit-addin\rubric\bim-insight-arch-65-v1.json'); models = @($models);
    max_views_per_kind = $MaxViewsPerKind; image_pixel_size = 2200; export_pdf = (-not $NoPdf); export_renders = (-not $NoRenders); exit_when_done = $true;
    private_original_renders = [bool]$PrivateOriginalRenders; capture_audit_inputs = [bool]$CaptureAuditInputs;
    export_plan_exchange = [bool]$ExportPlanExchange; building_story_level_ids = @($BuildingStoryLevelIds); roof_level_id = $(if ($RoofLevelId) { $RoofLevelId } else { $null })
}
# Validate path separation and explicit role choices before registering or starting Revit.
$sourcePrefix = $SourceRoot.TrimEnd('\') + '\'
if ($OutputRoot.StartsWith($sourcePrefix, [StringComparison]::OrdinalIgnoreCase) -or $OutputRoot -ieq $SourceRoot -or $SourceRoot.StartsWith($OutputRoot.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase) -or
    $TaskRoot.StartsWith($sourcePrefix, [StringComparison]::OrdinalIgnoreCase) -or $TaskRoot -ieq $SourceRoot) { throw 'Native output/control paths must remain separate from source inputs.' }
if ($BuildingStoryLevelIds.Count -gt 0 -or $RoofLevelId) {
    if (@($models).Count -ne 1 -or $BuildingStoryLevelIds.Count -ne 2 -or @(@($BuildingStoryLevelIds) + $RoofLevelId | Select-Object -Unique).Count -ne 3 -or
        @(@($BuildingStoryLevelIds) + $RoofLevelId | Where-Object {$_ -notmatch '^[1-9][0-9]*$'}).Count) { throw 'Template preparation requires one source and three explicit distinct level IDs.' }
}
$configPath = Join-Path $native 'corpus-config.json'
[IO.File]::WriteAllText($configPath, ($config | ConvertTo-Json -Depth 8), (New-Object Text.UTF8Encoding($false)))
$xml = & (Join-Path $PSScriptRoot 'NewCorpusManifest.ps1') -AssemblyPath $assembly -TaskId $taskId
New-Item -ItemType Directory -Path (Split-Path -Parent $manifest) -Force | Out-Null
$exe = Join-Path $RevitInstallDir 'Revit.exe'
$manifestHash = [Security.Cryptography.SHA256]::Create()
try { $manifestDigest = -join ($manifestHash.ComputeHash([Text.Encoding]::UTF8.GetBytes($xml)) | ForEach-Object {$_.ToString('x2')}) } finally { $manifestHash.Dispose() }
$record = [ordered]@{
    task_id = $taskId; pid = 0; executable = $exe; started_utc = $null;
    manifest = $manifest; manifest_sha256 = $manifestDigest;
    assembly = $assembly; config = $configPath; models = @($models); progress_root = $config.progress_root; output_root = $OutputRoot
}
New-Item -ItemType Directory -Path (Join-Path $TaskRoot 'launches') -Force | Out-Null
function Save-LaunchRecord {
    $script:recordJson = $record | ConvertTo-Json -Depth 8
    foreach ($path in @((Join-Path $TaskRoot 'native-process.json'), (Join-Path $TaskRoot ('launches\' + $taskId + '.json')))) {
        $temporary = $path + '.' + [Guid]::NewGuid().ToString('N') + '.tmp'
        [IO.File]::WriteAllText($temporary, $script:recordJson, (New-Object Text.UTF8Encoding($false)))
        Move-Item -LiteralPath $temporary -Destination $path -Force
    }
}
Save-LaunchRecord
try {
    # CreateNew is also the machine-wide gate between app and corpus launchers.
    $manifestStream = [IO.File]::Open($manifest, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
    try { $bytes = [Text.Encoding]::UTF8.GetBytes($xml); $manifestStream.Write($bytes, 0, $bytes.Length); $manifestStream.Flush($true) } finally { $manifestStream.Dispose() }
    if (Get-Process Revit -ErrorAction SilentlyContinue) { throw 'Revit opened during launch preparation; user process was preserved.' }
    $process = Start-Process -FilePath $exe -ArgumentList '/nosplash', '/language', 'ENU' -WindowStyle Hidden -PassThru
    $record.pid = $process.Id; $record.started_utc = $process.StartTime.ToUniversalTime().ToString('o')
    Save-LaunchRecord
} catch {
    & (Join-Path $PSScriptRoot 'CleanupNative.ps1') -RecordPath (Join-Path $TaskRoot 'native-process.json') | Write-Verbose
    throw
}
Write-Output $recordJson
