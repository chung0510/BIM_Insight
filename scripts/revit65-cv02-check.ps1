[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$cvWorkspace = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$cvPython = Join-Path $cvWorkspace '.venv\Scripts\python.exe'
$cvProbe = Join-Path $cvWorkspace '.local\revit65-cv02-20261223\read_local_status.py'
if (-not (Test-Path -LiteralPath $cvPython -PathType Leaf) -or -not (Test-Path -LiteralPath $cvProbe -PathType Leaf)) {
    throw 'CV02 probe or workspace Python was not found.'
}
& $cvPython -X utf8 $cvProbe
exit $LASTEXITCODE
