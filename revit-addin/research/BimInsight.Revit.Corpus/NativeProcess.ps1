# Keep the original process handle: an exiting process can lose Path before Get-Process stops finding its PID.
function Test-NativeProcessEnded {
    param($Process, $Record)
    try { $Process.Refresh(); if ($Process.HasExited) { return $true } } catch { }
    return -not (Get-Process -Id ([int]$Record.pid) -ErrorAction SilentlyContinue)
}

function Get-OwnedNativeProcess {
    param([Parameter(Mandatory=$true)]$Record)
    if ([int]$Record.pid -le 0) { return $null }
    $process = Get-Process -Id ([int]$Record.pid) -ErrorAction SilentlyContinue
    if (-not $process) { return $null }
    # Path can disappear before HasExited updates, or before startup metadata is ready.
    for ($attempt = 0; $attempt -lt 8; $attempt++) {
        try {
            $process.Refresh()
            if ($process.HasExited) { return $null }
            if ($process.ProcessName -eq 'Revit' -and $process.Path -ieq $Record.executable -and
                $process.StartTime.ToUniversalTime() -eq [DateTime]::Parse($Record.started_utc).ToUniversalTime()) {
                return $process
            }
        } catch { }
        if (Test-NativeProcessEnded -Process $process -Record $Record) { return $null }
        if ($attempt -lt 7) {
            Start-Sleep -Milliseconds 125
            $process = Get-Process -Id ([int]$Record.pid) -ErrorAction SilentlyContinue
            if (-not $process) { return $null }
        }
    }
    # A live mismatched, reused or unreadable PID is never accepted or terminated.
    throw 'revit_native_ownership_mismatch'
}
