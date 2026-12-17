# Native COM definition fixture only; no task registration and no network.
$ErrorActionPreference = 'Stop'
if (-not $IsWindows) { throw 'WINDOWS_REQUIRED' }
$m = Import-Module (Join-Path $PSScriptRoot 'search_visibility_schedule.psm1') -Force -PassThru
& $m {
    $svc = New-Object -ComObject 'Schedule.Service'
    $svc.Connect()
    $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    $python = (Get-Command python -CommandType Application | Select-Object -First 1).Source
    $script = Join-Path $PSScriptRoot 'search_visibility_local.py'
    $start = [datetime]::Today.AddDays(1).AddHours(11).AddMinutes(30)
    $d = New-SearchVisibilityTaskDefinition $svc 'google' $python $script $start $sid $false
    # Normalize COM's account-name/SID and ISO-8601 duration representations.
    # Record only failing field names, never the principal value or private paths.
    $checks = [ordered]@{
        PrincipalSid = ((Get-TaskPrincipalSid $d.Principal.UserId) -eq $sid)
        LogonType = ($d.Principal.LogonType -eq 3)
        RunLevel = ($d.Principal.RunLevel -eq 0)
        MultipleInstances = ($d.Settings.MultipleInstances -eq 2)
        RestartCount = ($d.Settings.RestartCount -eq 0)
        ExecutionTimeLimit = ([Xml.XmlConvert]::ToTimeSpan($d.Settings.ExecutionTimeLimit) -eq [timespan]::FromMinutes(15))
        StartWhenAvailable = [bool]$d.Settings.StartWhenAvailable
        TriggerCount = ($d.Triggers.Count -eq 1)
        DaysInterval = ($d.Triggers.Item(1).DaysInterval -eq 1)
        ActionCount = ($d.Actions.Count -eq 1)
        ActionPath = ($d.Actions.Item(1).Path -eq $python)
        ActionArguments = ($d.Actions.Item(1).Arguments -eq ('-B -E -s "' + $script + '" daily google --live'))
    }
    $failed = @($checks.Keys | Where-Object { -not $checks[$_] })
    if ($failed.Count -gt 0) { throw ('TASK_DEFINITION_MISMATCH:' + ($failed -join ',')) }
    $blocked = $false
    try { [void](New-SearchVisibilityTaskDefinition $svc 'bing' $python $script $start $sid $false) }
    catch { $blocked = $_.Exception.Message -eq 'BING_CANDIDATE_REQUIRED' }
    if (-not $blocked) { throw 'BING_GATE_FAILED' }
    $b = New-SearchVisibilityTaskDefinition $svc 'bing' $python $script $start $sid $true
    if (-not $b.Actions.Item(1).Arguments.EndsWith('daily bing --live --bing-candidate')) { throw 'BING_ARGUMENTS_FAILED' }
    if ($env:GITHUB_ACTIONS -eq 'true') {
        $blocked = $false
        try { Register-SearchVisibilityDaily -Provider google -PythonPath $python -Apply }
        catch { $blocked = $_.Exception.Message -eq 'PUBLIC_CI_FORBIDDEN' }
        if (-not $blocked) { throw 'PUBLIC_CI_NOT_BLOCKED' }
    }
    Write-Output 'TASK_DEFINITION_FIXTURES_PASS'
}
