param([Parameter(Mandatory=$true)][string]$AssemblyPath, [Parameter(Mandatory=$true)][Guid]$TaskId)
$ErrorActionPreference = 'Stop'
# Private contexts avoid an older installed Core: Autodesk Revit 2027 API, Add-in Dependency Isolation.
$assembly = [Security.SecurityElement]::Escape([IO.Path]::GetFullPath($AssemblyPath))
$context = 'BIMInsightCorpus_' + $TaskId.ToString('N')
@"
<?xml version="1.0" encoding="utf-8"?>
<RevitAddIns>
  <AddIn Type="Application"><Name>BIM Insight Revit65 Private Corpus</Name><Assembly>$assembly</Assembly><AddInId>E12F7C65-2026-4B23-A631-231165000001</AddInId><FullClassName>BimInsight.Revit.Corpus.Application</FullClassName><VendorId>BINS</VendorId></AddIn>
  <ManifestSettings><UseRevitContext>False</UseRevitContext><ContextName>$context</ContextName><UseAllContextsForDependencyResolution>False</UseAllContextsForDependencyResolution></ManifestSettings>
</RevitAddIns>
"@
