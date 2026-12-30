# A focused manual native acceptance run. Never starts Qwen or another model.
param([switch]$CheckOnly)
$ErrorActionPreference='Stop'
$workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$task=Join-Path $workspace '.local\revit65-work1234-20261216'
$manifest=Join-Path $workspace 'data\exports\revit65_cal004_fix_2026-12-17\runner-bundle-manifest.json'
$currentManifest=Join-Path $workspace 'data\exports\revit65_finish_2026-12-17\runner-bundle-manifest.json'
if(Test-Path -LiteralPath $currentManifest -PathType Leaf){$manifest=$currentManifest}
if(-not(Test-Path -LiteralPath $manifest -PathType Leaf)){throw 'Current CAL-004 native runner manifest is missing.'}
if(-not(Test-Path -LiteralPath (Join-Path $task 'Run-CongViec1234.ps1') -PathType Leaf)){
 & (Join-Path $PSScriptRoot 'revit65-completion.ps1') -Mode Preflight
 if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
}
$definition=Get-Content -LiteralPath $manifest -Raw -Encoding UTF8|ConvertFrom-Json
foreach($entry in $definition.files.PSObject.Properties){
 $target=[IO.Path]::GetFullPath((Join-Path $task $entry.Name))
 if(-not $target.StartsWith($task.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Invalid native runner manifest path.'}
 if(-not(Test-Path -LiteralPath $target -PathType Leaf) -or (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant() -cne $entry.Value){throw ('Native runner differs from its verified build: '+$entry.Name)}
}
Set-Location -LiteralPath $workspace
if($CheckOnly){Write-Output '{"status":"native_runner_hashes_verified","alias":"CAL-004","native_started":false,"runtime_accepted":false}';exit 0}
& (Join-Path $task 'RunNativeTasks.ps1') -Group Design -Aliases @('CAL-004')
exit $LASTEXITCODE
