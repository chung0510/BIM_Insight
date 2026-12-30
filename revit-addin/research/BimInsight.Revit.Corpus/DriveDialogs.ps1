param(
    [string]$RecordPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..\.local\revit65-corpus-20261123\native-process.json')),
    [ValidateRange(1,3600)][int]$MaxSeconds = 30
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'NativeProcess.ps1')
$record = Get-Content -LiteralPath $RecordPath -Raw | ConvertFrom-Json
$process = Get-OwnedNativeProcess -Record $record
if (-not $process) { return }
Add-Type -AssemblyName UIAutomationClient
if (-not ('BimCorpusUi' -as [type])) { Add-Type -TypeDefinition 'using System; using System.Text; using System.Runtime.InteropServices; public static class BimCorpusUi { [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr h,StringBuilder s,int n); [DllImport("user32.dll",SetLastError=true)] public static extern IntPtr SendMessageTimeout(IntPtr h,uint m,IntPtr w,IntPtr l,uint flags,uint timeout,out IntPtr result); }' }
$timer = [Diagnostics.Stopwatch]::StartNew()
$seen = @{}
$log = Join-Path (Split-Path -Parent $RecordPath) ('dialog-actions-' + $record.task_id + '.jsonl')
while ($timer.Elapsed.TotalSeconds -lt $MaxSeconds) {
    if (-not (Get-OwnedNativeProcess -Record $record)) { break }
    $condition = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ProcessIdProperty, ([int]$record.pid))
    $windows = [System.Windows.Automation.AutomationElement]::RootElement.FindAll([System.Windows.Automation.TreeScope]::Children, $condition)
    foreach ($window in $windows) {
        $dialogCondition = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, [System.Windows.Automation.ControlType]::Window)
        $dialogs = @($window) + @($window.FindAll([System.Windows.Automation.TreeScope]::Descendants, $dialogCondition))
        foreach ($dialog in $dialogs) {
            try {
            $dialogName = $dialog.Current.Name
            $content = @($dialog.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition))
            $names = @($content | ForEach-Object { $_.Current.Name })
            $action = $null
            if ($dialogName -eq 'Security - Unsigned Add-In' -and ($names -match 'BimInsight.Revit.Corpus.dll|BimInsight.Revit2027.dll') -and ($names -match 'BIM Insight')) { $action = 'Load Once' }
            if ($dialogName -match 'Add-in Assembly Not Found' -and ($names -match 'PyRevitLoader') -and ($names -match 'does not exist')) { $action = 'Close' }
            if (($names -match 'Missing Third-Party Updaters') -and ($names -contains 'Continue opening model')) { $action = 'Continue opening model' }
            if (($dialogName -match 'Unresolved References') -and ($names -contains 'Ignore')) { $action = 'Ignore' }
            if ($dialogName -eq 'Unresolved References' -and ($names -contains 'Ignore and continue opening the project')) { $action = 'Ignore and continue opening the project' }
            # Acknowledge upgrade/save warnings only. Errors and repair/delete actions remain blocked.
            if ($dialogName -eq 'Autodesk Revit 2027' -and ($names -contains 'OK') -and ($names -match '^Warning\s*--\s*0 Errors,\s*[1-9][0-9]* Warnings$')) { $action = 'OK' }
            $knownGraitecName = 'GRAITEC Advance BIM Designers : Graitec Advance BIM Designers add/delete geometry reactor'
            $knownGraitecWarning = "The file original-copy was modified by the third-party updater $knownGraitecName which is not currently installed.`n`n" +
                "If you continue to edit the file, data maintained by $knownGraitecName will not be updated properly. This may create problems when original-copy  is later opened when $knownGraitecName is present."
            if ($dialogName -eq 'Missing Third Party Updater' -and (@($names | ForEach-Object { ([string]$_).Replace("`r`n", "`n") }) -ccontains $knownGraitecWarning) -and ($names -contains 'Continue working with the file.')) { $action = 'Continue working with the file.' }
            if (-not $action) {
                $key = $dialogName + '|' + ($names -join '|')
                if (-not $seen.ContainsKey($key)) { $seen[$key] = $true; [IO.File]::AppendAllText($log, ((@{ utc = [DateTime]::UtcNow.ToString('o'); window = $dialogName; action = 'observed_only'; controls = $names } | ConvertTo-Json -Compress -Depth 4) + [Environment]::NewLine)) }
                continue
            }
            $buttonCondition = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::NameProperty, $action)
            $button = $dialog.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $buttonCondition)
            if (-not $button) { continue }
            $class = New-Object Text.StringBuilder(256)
            [BimCorpusUi]::GetClassName([IntPtr]$button.Current.NativeWindowHandle, $class, 256) | Out-Null
            if ($class.ToString() -notmatch 'Button') { throw 'The allowlisted action is not a verified native button.' }
            $messageResult = [IntPtr]::Zero
            $delivered = [BimCorpusUi]::SendMessageTimeout([IntPtr]$button.Current.NativeWindowHandle, 245, [IntPtr]::Zero, [IntPtr]::Zero, 2, 2000, [ref]$messageResult)
            [IO.File]::AppendAllText($log, ((@{ utc = [DateTime]::UtcNow.ToString('o'); window = $dialogName; action = $action; delivered = ($delivered -ne [IntPtr]::Zero) } | ConvertTo-Json -Compress) + [Environment]::NewLine))
            Write-Output ('Corpus dialog action: ' + $action)
            }
            catch [System.Windows.Automation.ElementNotAvailableException] { continue }
            catch [System.Runtime.InteropServices.COMException] { continue }
        }
    }
    Start-Sleep -Milliseconds 1000
}
