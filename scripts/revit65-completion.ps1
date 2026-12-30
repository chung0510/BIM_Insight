param([ValidateSet('Preflight','Native','Reopen','Qwen','Verify')][string]$Mode='Preflight',
      [ValidateSet('All','Design','Rooms')][string]$Group='All')
$ErrorActionPreference='Stop'
$workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$task=Join-Path $workspace '.local\revit65-work1234-20261216'
$entry=Join-Path $task 'Run-CongViec1234.ps1'
if(-not (Test-Path -LiteralPath $entry -PathType Leaf)){
 $export=Join-Path $workspace 'data\exports\revit65_work1234_2026-12-16'
 $updatedExport=Join-Path $workspace 'data\exports\revit65_work123_execution_2026-12-16'
 $recoveryExport=Join-Path $workspace 'data\exports\revit65_recovery_2026-12-17'
 $cal004Export=Join-Path $workspace 'data\exports\revit65_cal004_fix_2026-12-17'
 $finishExport=Join-Path $workspace 'data\exports\revit65_finish_2026-12-17'
 if(Test-Path -LiteralPath (Join-Path $updatedExport 'runner-bundle-manifest.json') -PathType Leaf){$export=$updatedExport}
 if(Test-Path -LiteralPath (Join-Path $recoveryExport 'runner-bundle-manifest.json') -PathType Leaf){$export=$recoveryExport}
 if(Test-Path -LiteralPath (Join-Path $cal004Export 'runner-bundle-manifest.json') -PathType Leaf){$export=$cal004Export}
 if(Test-Path -LiteralPath (Join-Path $finishExport 'runner-bundle-manifest.json') -PathType Leaf){$export=$finishExport}
 $definition=Get-Content -LiteralPath (Join-Path $export 'runner-bundle-manifest.json') -Raw -Encoding UTF8|ConvertFrom-Json
 $bundle=Join-Path $export 'BO_CHAY_1234.zip'
 if((Get-FileHash -LiteralPath $bundle -Algorithm SHA256).Hash.ToLowerInvariant() -cne $definition.bundle_sha256){throw 'Prepared runner archive fingerprint mismatch; preserve it and investigate.'}
 Add-Type -AssemblyName System.IO.Compression.FileSystem
 $archive=[IO.Compression.ZipFile]::OpenRead($bundle)
 try{
  foreach($item in $archive.Entries){
   $name=$item.FullName
   if(-not $name -or $name.EndsWith('/')){continue}
   $expected=$definition.files.PSObject.Properties[$name]
   if(-not $expected){throw 'Unexpected runner entry.'}
   $target=[IO.Path]::GetFullPath((Join-Path $task $name))
   if(-not $target.StartsWith($task.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Unsafe runner archive path.'}
   if(Test-Path -LiteralPath $target){
    if((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant() -cne $expected.Value){throw 'Existing local runner differs; no file was overwritten.'}
    continue
   }
   New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force|Out-Null
   $inputStream=$item.Open();$outputStream=[IO.File]::Open($target,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
   try{$inputStream.CopyTo($outputStream)}finally{$outputStream.Dispose();$inputStream.Dispose()}
   if((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant() -cne $expected.Value){throw 'Restored runner fingerprint mismatch.'}
  }
 }finally{$archive.Dispose()}
}
Set-Location -LiteralPath $workspace
& $entry -Mode $Mode -Group $Group
exit $LASTEXITCODE
