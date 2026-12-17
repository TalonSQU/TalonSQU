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
    if ($d.Principal.UserId -ne $sid -or $d.Principal.LogonType -ne 3 -or
        $d.Principal.RunLevel -ne 0 -or $d.Settings.MultipleInstances -ne 2 -or
        $d.Settings.RestartCount -ne 0 -or $d.Settings.ExecutionTimeLimit -ne 'PT15M' -or
        -not $d.Settings.StartWhenAvailable -or $d.Triggers.Count -ne 1 -or
        $d.Triggers.Item(1).DaysInterval -ne 1 -or $d.Actions.Count -ne 1 -or
        $d.Actions.Item(1).Path -ne $python -or
        $d.Actions.Item(1).Arguments -ne ('-B -E -s "' + $script + '" daily google --live')) {
        throw 'TASK_DEFINITION_MISMATCH'
    }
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
