function Get-NativeMemoryAction {
    param([long]$WorkingSetBytes, [long]$PrivateBytes, [long]$AvailableBytes, [long]$AvailableCommitBytes,
          [long]$LimitBytes, [long]$ReserveBytes, [int]$TrimCount, [long]$SinceTrimMilliseconds)
    if ($WorkingSetBytes -gt $LimitBytes -or $PrivateBytes -gt $LimitBytes) { return 'stop_process_cap' }
    if ($AvailableBytes -lt $ReserveBytes) { return 'stop_system_reserve' }
    if ($AvailableCommitBytes -lt $ReserveBytes) { return 'stop_commit_reserve' }
    if ($AvailableBytes -lt $ReserveBytes + 768MB -and $WorkingSetBytes -gt 768MB -and
        $TrimCount -lt 4 -and $SinceTrimMilliseconds -ge 10000) { return 'trim' }
    return 'continue'
}

function Invoke-OwnedRevitMemoryTrim {
    param([Parameter(Mandatory=$true)]$Record)
    $owned = Get-OwnedNativeProcess -Record $Record
    if (-not $owned) { throw 'revit_task_already_ended' }
    # Pin the kernel handle before rechecking identity so PID reuse cannot retarget the call.
    $handle = $owned.Handle
    if (-not (Get-OwnedNativeProcess -Record $Record)) { throw 'revit_task_already_ended' }
    if (-not ('BimOwnedWorkingSet' -as [type])) {
        Add-Type -TypeDefinition 'using System;using System.Runtime.InteropServices;public static class BimOwnedWorkingSet{[DllImport("psapi.dll",SetLastError=true)][return:MarshalAs(UnmanagedType.Bool)]public static extern bool EmptyWorkingSet(IntPtr process);}'
    }
    $before = $owned.WorkingSet64
    $success = [BimOwnedWorkingSet]::EmptyWorkingSet($handle)
    $errorCode = if ($success) { 0 } else { [Runtime.InteropServices.Marshal]::GetLastWin32Error() }
    $owned.Refresh()
    [pscustomobject]@{pid=$Record.pid;utc=[DateTime]::UtcNow.ToString('o');success=$success;win32_error=$errorCode;working_set_before_bytes=$before;working_set_after_bytes=$owned.WorkingSet64}
}
