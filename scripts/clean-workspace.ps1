[CmdletBinding()]
param(
    [switch]$Apply,
    [string]$ReportPath
)

$ErrorActionPreference = 'Stop'
$taskWorkspace = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..')).TrimEnd('\')
$taskWorkspacePrefix = $taskWorkspace + '\'
if (-not (Test-Path -LiteralPath (Join-Path $taskWorkspace 'package.json') -PathType Leaf)) {
    throw 'The workspace root is invalid.'
}

function Get-CheckedWorkspacePath([string]$RelativePath) {
    $taskCandidate = [IO.Path]::GetFullPath((Join-Path $taskWorkspace $RelativePath))
    if (-not $taskCandidate.StartsWith($taskWorkspacePrefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Cleanup path escapes the workspace: $RelativePath"
    }
    $taskCursor = $taskCandidate
    while ($taskCursor -ne $taskWorkspace) {
        if (Test-Path -LiteralPath $taskCursor) {
            $taskItem = Get-Item -LiteralPath $taskCursor -Force
            if (($taskItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw "A cleanup path passes through a reparse point: $RelativePath"
            }
        }
        $taskCursor = [IO.Path]::GetDirectoryName($taskCursor)
        if (-not $taskCursor) { throw 'Invalid cleanup ancestor.' }
    }
    return $taskCandidate
}

function Get-TreeInfo([string]$Path) {
    $taskItems = New-Object 'System.Collections.Generic.Stack[string]'
    $taskItems.Push($Path)
    [long]$taskBytes = 0
    [long]$taskFiles = 0
    while ($taskItems.Count -gt 0) {
        $taskCurrent = Get-Item -LiteralPath ($taskItems.Pop()) -Force
        if (($taskCurrent.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
            throw "A cleanup tree contains a reparse point: $($taskCurrent.FullName)"
        }
        if ($taskCurrent.PSIsContainer) {
            foreach ($taskChild in Get-ChildItem -LiteralPath $taskCurrent.FullName -Force) {
                $taskItems.Push($taskChild.FullName)
            }
        } else {
            $taskFiles += 1
            $taskBytes += $taskCurrent.Length
        }
    }
    return [pscustomobject]@{ files = $taskFiles; bytes = $taskBytes }
}

$taskReport = $null
if ($ReportPath) {
    $taskReport = Get-CheckedWorkspacePath $ReportPath
    $taskRelativeReport = $taskReport.Substring($taskWorkspacePrefix.Length).Replace('\', '/')
    if ([IO.Path]::GetExtension($taskReport) -ne '.json' -or
        -not ($taskRelativeReport.StartsWith('.local/') -or $taskRelativeReport.StartsWith('data/artifacts/'))) {
        throw 'Use a JSON report inside .local or data/artifacts.'
    }
    if (Test-Path -LiteralPath $taskReport) { throw 'Use a fresh cleanup report path; existing evidence is preserved.' }
}

# Keep release/bundle installers, release executables/resources, the backend
# bundle, dependency environments, research evidence, datasets and credentials.
$taskRelativeTargets = @(
    'src-tauri/target/debug',
    'src-tauri/target/flycheck0',
    'src-tauri/target/release/build',
    'src-tauri/target/release/deps',
    'src-tauri/target/release/.fingerprint',
    'src-tauri/target/release/incremental',
    'src-tauri/target/release/examples',
    'data/build/pyinstaller',
    '.pytest_cache',
    'node_modules/.vite',
    'frontend/node_modules/.vite',
    'frontend/node_modules/.vite-temp'
)
$taskTargets = New-Object 'System.Collections.Generic.List[object]'
$taskSkipped = New-Object 'System.Collections.Generic.List[object]'
foreach ($taskRelative in $taskRelativeTargets) {
    $taskAbsolute = Get-CheckedWorkspacePath $taskRelative
    if (-not (Test-Path -LiteralPath $taskAbsolute)) { continue }
    try {
        $taskTree = Get-TreeInfo $taskAbsolute
        $taskTargets.Add([pscustomobject]@{ relative_path = $taskRelative; absolute_path = $taskAbsolute; files = $taskTree.files; bytes = $taskTree.bytes })
    } catch {
        $taskSkipped.Add([pscustomobject]@{ relative_path = $taskRelative; reason = $_.Exception.Message })
    }
}

$taskBuildProcesses = @([Diagnostics.Process]::GetProcessesByName('cargo')) + @([Diagnostics.Process]::GetProcessesByName('rustc'))
if ($Apply -and $taskBuildProcesses.Count -gt 0) {
    throw 'A Rust build is active. The cleanup did not delete anything.'
}

$taskDiskBefore = New-Object IO.DriveInfo([IO.Path]::GetPathRoot($taskWorkspace))
[long]$taskFreeBefore = $taskDiskBefore.AvailableFreeSpace
$taskDeleted = New-Object 'System.Collections.Generic.List[object]'
$taskFailures = New-Object 'System.Collections.Generic.List[object]'
if ($Apply) {
    foreach ($taskTarget in $taskTargets) {
        try {
            # Resolve and inspect again immediately before recursive deletion.
            $taskAbsolute = Get-CheckedWorkspacePath $taskTarget.relative_path
            $null = Get-TreeInfo $taskAbsolute
            Remove-Item -LiteralPath $taskAbsolute -Recurse -Force -ErrorAction Stop
            if (Test-Path -LiteralPath $taskAbsolute) { throw 'The target still exists after cleanup.' }
            $taskDeleted.Add($taskTarget)
        } catch {
            $taskFailures.Add([pscustomobject]@{ relative_path = $taskTarget.relative_path; reason = $_.Exception.Message })
        }
    }
}
$taskDiskAfter = New-Object IO.DriveInfo([IO.Path]::GetPathRoot($taskWorkspace))
$taskResult = [pscustomobject]@{
    schema = 'bim_insight_rebuildable_cache_cleanup_v1'
    mode = $(if ($Apply) { 'apply' } else { 'preview' })
    recorded_at_utc = [DateTime]::UtcNow.ToString('o')
    workspace = $taskWorkspace
    candidate_files = [long](($taskTargets | Measure-Object -Property files -Sum).Sum)
    candidate_bytes = [long](($taskTargets | Measure-Object -Property bytes -Sum).Sum)
    deleted_bytes = [long](($taskDeleted | Measure-Object -Property bytes -Sum).Sum)
    free_bytes_before = $taskFreeBefore
    free_bytes_after = $taskDiskAfter.AvailableFreeSpace
    targets = $taskTargets.ToArray()
    deleted = $taskDeleted.ToArray()
    skipped = $taskSkipped.ToArray()
    failures = $taskFailures.ToArray()
    kept = @('release installers and runtime', 'node_modules and Python environments', 'data/inputs, datasets, exports, models, adapters', 'research evidence', 'accounts and private configuration')
}
$taskJson = $taskResult | ConvertTo-Json -Depth 8
if ($taskReport) {
    $taskReportParent = [IO.Path]::GetDirectoryName($taskReport)
    New-Item -ItemType Directory -Path $taskReportParent -Force | Out-Null
    [IO.File]::WriteAllText($taskReport, $taskJson, (New-Object Text.UTF8Encoding($false)))
}
Write-Output $taskJson
if ($taskFailures.Count -gt 0) { exit 1 }
