[CmdletBinding()]
param([string]$RevitInstallDir = 'D:\dowload\revit\Revit 2027')
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$addinRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$workspace = [IO.Path]::GetFullPath((Join-Path $addinRoot '..'))
$api = Join-Path $RevitInstallDir 'RevitAPI.dll'
if (-not (Test-Path -LiteralPath $api) -or [Reflection.AssemblyName]::GetAssemblyName($api).Version.Major -ne 27) { throw 'Revit 2027 API assemblies are required.' }
$previousHome = $env:DOTNET_CLI_HOME
$previousTelemetry = $env:DOTNET_CLI_TELEMETRY_OPTOUT
Push-Location $workspace
try {
    $env:DOTNET_CLI_HOME = Join-Path $workspace '.local\dotnet'
    $env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    & dotnet run --project (Join-Path $addinRoot 'BimInsight.Revit.Core.Tests') -c Release
    if ($LASTEXITCODE -ne 0) { throw 'Core self-checks failed.' }
    & dotnet run --project (Join-Path $addinRoot 'BimInsight.Revit.Source.Tests') -c Release
    if ($LASTEXITCODE -ne 0) { throw 'Original-source self-checks failed.' }
    & dotnet build (Join-Path $addinRoot 'BimInsight.Revit2027') -c Release --nologo "-p:RevitInstallDir=$RevitInstallDir"
    if ($LASTEXITCODE -ne 0) { throw 'Revit add-in build failed.' }
    $output = Join-Path $addinRoot 'BimInsight.Revit2027\bin\Release\net10.0-windows'
    $package = Join-Path $addinRoot 'dist\Revit2027'
    [IO.Directory]::CreateDirectory($package) | Out-Null
    $files = [ordered]@{}
    foreach ($name in @('BimInsight.Revit2027.dll','BimInsight.Revit.Core.dll','rubric.json','assignment-template.json','BimInsight.Revit2027.deps.json')) {
        $file = Join-Path $output $name
        if (-not (Test-Path -LiteralPath $file)) { throw "Build output missing: $name" }
        Copy-Item -LiteralPath $file -Destination (Join-Path $package $name) -Force
        $files[$name] = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    $sha = [Security.Cryptography.SHA256]::Create()
    try { $id = -join ($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes(($files.Values -join ''))) | ForEach-Object { $_.ToString('x2') }) }
    finally { $sha.Dispose() }
    $rubric = Get-Content -LiteralPath (Join-Path $package 'rubric.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    $metadata = [ordered]@{schema='bim_insight_revit_package_v1';package_id=$id.Substring(0,16);rubric_id=$rubric.id;rubric_version=$rubric.version;rubric_status=$rubric.status;files=$files}
    $json = $metadata | ConvertTo-Json -Depth 4
    [IO.File]::WriteAllText((Join-Path $package 'package.json'),$json,(New-Object Text.UTF8Encoding($false)))
    Write-Output ('Verified package: ' + $package)
    Write-Output 'Install after closing Revit: powershell -NoProfile -ExecutionPolicy RemoteSigned -File revit-addin\scripts\Install.ps1'
} finally {
    Pop-Location
    $env:DOTNET_CLI_HOME = $previousHome
    $env:DOTNET_CLI_TELEMETRY_OPTOUT = $previousTelemetry
}
