[CmdletBinding()]
param(
    [string]$PackageDirectory = '',
    [string]$InstallRoot = (Join-Path $env:APPDATA 'BIMInsight\Revit2027'),
    [string]$AddinsDirectory = (Join-Path $env:APPDATA 'Autodesk\Revit\Addins\2027')
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ([string]::IsNullOrWhiteSpace($PackageDirectory)) { $PackageDirectory = Join-Path $PSScriptRoot '..\dist\Revit2027' }
if (Get-Process Revit -ErrorAction SilentlyContinue) { throw 'Close Revit before installing BIM Insight.' }
$package = [IO.Path]::GetFullPath($PackageDirectory)
$metadata = Get-Content -LiteralPath (Join-Path $package 'package.json') -Raw -Encoding UTF8 | ConvertFrom-Json
if ($metadata.schema -ne 'bim_insight_revit_package_v1' -or $metadata.package_id -notmatch '^[a-f0-9]{16}$') { throw 'Invalid BIM Insight package metadata.' }
$allowed = @('BimInsight.Revit2027.dll','BimInsight.Revit.Core.dll','rubric.json','assignment-template.json','BimInsight.Revit2027.deps.json')
$required = @('BimInsight.Revit2027.dll','BimInsight.Revit.Core.dll','rubric.json')
$names = @($metadata.files.PSObject.Properties.Name)
foreach ($name in $required) { if ($name -cnotin $names) { throw "Required package file missing: $name" } }
foreach ($name in $names) {
    if ($name -cnotin $allowed -or [IO.Path]::GetFileName($name) -cne $name) { throw 'Package file not allowed.' }
    $expected = [string]$metadata.files.$name
    if ($expected -notmatch '^[a-f0-9]{64}$' -or (Get-FileHash -LiteralPath (Join-Path $package $name) -Algorithm SHA256).Hash.ToLowerInvariant() -cne $expected) {
        throw "Package integrity check failed: $name"
    }
}
$root = [IO.Path]::GetFullPath($InstallRoot)
$target = Join-Path $root $metadata.package_id
$manifests = [IO.Path]::GetFullPath($AddinsDirectory)
$manifestPath = Join-Path $manifests 'BIMInsight.addin'
if ([IO.File]::Exists($manifestPath)) {
    try { [xml]$registered = [IO.File]::ReadAllText($manifestPath) } catch { throw 'Existing manifest is not owned by this installer.' }
    $entries = @($registered.RevitAddIns.AddIn)
    if ($entries.Count -ne 1 -or $entries[0].AddInId -ne '0B22AD44-B979-4A27-A2AE-EC1BE5102027' -or $entries[0].FullClassName -cne 'BimInsight.Revit2027.AddinApplication' -or $entries[0].Type -cne 'Application') {
        throw 'Existing manifest is not owned solely by BIM Insight; it was preserved.'
    }
}
# Immutable payload versions keep an existing manifest valid if an update fails.
if (Test-Path -LiteralPath $target) {
    foreach ($name in $names) {
        if ((Get-FileHash -LiteralPath (Join-Path $target $name) -Algorithm SHA256).Hash.ToLowerInvariant() -cne [string]$metadata.files.$name) {
            throw 'An installed version differs from the verified package; no files were replaced.'
        }
    }
} else {
    $stage = Join-Path $root ('.bim-insight-stage-' + [Guid]::NewGuid().ToString('N'))
    [IO.Directory]::CreateDirectory($stage) | Out-Null
    try {
        foreach ($name in $names) { Copy-Item -LiteralPath (Join-Path $package $name) -Destination (Join-Path $stage $name) -ErrorAction Stop }
        foreach ($name in $names) {
            if ((Get-FileHash -LiteralPath (Join-Path $stage $name) -Algorithm SHA256).Hash.ToLowerInvariant() -cne [string]$metadata.files.$name) { throw 'Installed payload verification failed.' }
        }
        [IO.Directory]::Move($stage,$target)
    } finally {
        if ([IO.Directory]::Exists($stage)) {
            $checked = Get-Item -LiteralPath $stage
            if ([IO.Path]::GetFullPath($checked.Parent.FullName).TrimEnd('\') -cne $root.TrimEnd('\') -or $checked.Name -notmatch '^\.bim-insight-stage-[a-f0-9]{32}$' -or ($checked.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Unsafe staging cleanup target; preserved.' }
            Remove-Item -LiteralPath $checked.FullName -Recurse -Force
        }
    }
}
[IO.Directory]::CreateDirectory($manifests) | Out-Null
$assembly = [Security.SecurityElement]::Escape((Join-Path $target 'BimInsight.Revit2027.dll'))
$xml = @"
<?xml version="1.0" encoding="utf-8"?>
<RevitAddIns>
  <AddIn Type="Application">
    <Name>BIM Insight</Name>
    <Assembly>$assembly</Assembly>
    <AddInId>0B22AD44-B979-4A27-A2AE-EC1BE5102027</AddInId>
    <FullClassName>BimInsight.Revit2027.AddinApplication</FullClassName>
    <VendorId>BINS</VendorId>
    <VendorDescription>BIM Insight - Revit practice evidence</VendorDescription>
  </AddIn>
</RevitAddIns>
"@
$temporary = Join-Path $manifests ('.bim-insight-' + [Guid]::NewGuid().ToString('N') + '.tmp')
try {
    [IO.File]::WriteAllText($temporary,$xml,(New-Object Text.UTF8Encoding($false)))
    if ([IO.File]::Exists($manifestPath)) {
        $backup = Join-Path $manifests ('BIMInsight-' + [Guid]::NewGuid().ToString('N') + '.bak')
        [IO.File]::Replace($temporary,$manifestPath,$backup)
    } else { [IO.File]::Move($temporary,$manifestPath) }
} finally { if ([IO.File]::Exists($temporary)) { [IO.File]::Delete($temporary) } }
Write-Output ('Installed BIM Insight: ' + $manifestPath)
Write-Output ('Payload: ' + $target)
Write-Output 'Open Revit 2027, select BIM Insight, then the 65-criterion self-review command.'
