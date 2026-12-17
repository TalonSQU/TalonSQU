# Windows owner-only task registration. No credentials in task definitions.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Get-TaskPrincipalSid([string]$Identity) {
    if ($Identity -match '^S-1-') {
        return [Security.Principal.SecurityIdentifier]::new($Identity).Value
    }
    return ([Security.Principal.NTAccount]::new($Identity)).Translate([Security.Principal.SecurityIdentifier]).Value
}

function New-SearchVisibilityTaskDefinition {
    param($Service, [string]$Provider, [string]$PythonPath, [string]$ScriptPath,
          [datetime]$Start, [string]$Sid, [bool]$BingCandidate)
    if ($Provider -notin @('google','bing')) { throw 'INVALID_PROVIDER' }
    if ($Provider -eq 'bing' -and -not $BingCandidate) { throw 'BING_CANDIDATE_REQUIRED' }
    foreach ($path in @($PythonPath,$ScriptPath)) {
        if (-not [IO.Path]::IsPathFullyQualified($path) -or $path.Contains('"') -or
            $path.StartsWith('\\')) { throw 'UNSAFE_TASK_PATH' }
    }
    $def = $Service.NewTask(0)
    $def.RegistrationInfo.Description = 'Private search visibility: local encrypted reports only'
    $def.Principal.UserId = $Sid
    $def.Principal.LogonType = 3 # TASK_LOGON_INTERACTIVE_TOKEN
    $def.Principal.RunLevel = 0 # TASK_RUNLEVEL_LUA
    $settings = $def.Settings
    $settings.Enabled = $true
    $settings.AllowDemandStart = $true
    $settings.StartWhenAvailable = $true
    $settings.MultipleInstances = 2 # TASK_INSTANCES_IGNORE_NEW
    $settings.ExecutionTimeLimit = 'PT15M'
    $settings.RestartCount = 0
    $settings.WakeToRun = $false
    $settings.DisallowStartIfOnBatteries = $false
    $settings.StopIfGoingOnBatteries = $false
    $trigger = $def.Triggers.Create(2) # TASK_TRIGGER_DAILY
    $trigger.StartBoundary = $Start.ToString('yyyy-MM-ddTHH:mm:ss',[Globalization.CultureInfo]::InvariantCulture)
    $trigger.DaysInterval = 1
    $trigger.Enabled = $true
    $action = $def.Actions.Create(0) # TASK_ACTION_EXEC
    $action.Path = $PythonPath
    $action.WorkingDirectory = [IO.Path]::GetDirectoryName($ScriptPath)
    $action.Arguments = '-B -E -s "' + $ScriptPath + '" daily ' + $Provider + ' --live'
    if ($Provider -eq 'bing') { $action.Arguments += ' --bing-candidate' }
    return $def
}

function Register-SearchVisibilityDaily {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][ValidateSet('google','bing')][string]$Provider,
        [Parameter(Mandatory)][string]$PythonPath,
        [ValidatePattern('^(?:[01][0-9]|2[0-3]):[0-5][0-9]$')][string]$At = '11:30',
        [switch]$BingCandidate,
        [switch]$Apply
    )
    if (-not $IsWindows -or $PSVersionTable.PSVersion.Major -lt 7) { throw 'WINDOWS_PWSH_REQUIRED' }
    if ($env:GITHUB_ACTIONS -eq 'true') { throw 'PUBLIC_CI_FORBIDDEN' }
    if (-not $Apply) { throw 'EXPLICIT_APPLY_REQUIRED' }
    if ($Provider -eq 'bing' -and -not $BingCandidate) { throw 'BING_CANDIDATE_REQUIRED' }
    try {
        $python = Get-Item -LiteralPath $PythonPath -Force
        $script = Get-Item -LiteralPath (Join-Path $PSScriptRoot 'search_visibility_local.py') -Force
        if ($python.PSIsContainer -or $python.Extension -ne '.exe' -or
            $script.PSIsContainer -or
            ($python.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
            ($script.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'UNSAFE_TASK_PATH'
        }
        $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
        $service = New-Object -ComObject 'Schedule.Service'
        $service.Connect()
        $folder = $service.GetFolder('\')
        $name = 'TalonSQU-SearchVisibility-' + $Provider
        # Reject existing tasks; never silently replace or repair.
        foreach ($task in $folder.GetTasks(1)) {
            if ($task.Name -eq $name) { throw 'TASK_EXISTS' }
        }
        $start = [datetime]::Today.Add([timespan]::ParseExact($At,'hh\:mm',[Globalization.CultureInfo]::InvariantCulture))
        if ($start -le [datetime]::Now) { $start = $start.AddDays(1) }
        $definition = New-SearchVisibilityTaskDefinition $service $Provider $python.FullName $script.FullName $start $sid ([bool]$BingCandidate)
        $check = @('-B','-E','-s',$script.FullName,'schedule-ready',$Provider)
        if ($Provider -eq 'bing') { $check += '--bing-candidate' }
        $out = @(& $python.FullName @check 2>$null)
        if ($LASTEXITCODE -ne 0 -or $out.Count -ne 1 -or $out[0] -ne 'SCHEDULE_READY') {
            throw 'SCHEDULE_NOT_READY'
        }
        # TASK_CREATE=2, not TASK_CREATE_OR_UPDATE. No password, no elevation.
        $registered = $folder.RegisterTaskDefinition($name,$definition,2,$sid,$null,3,$null)
        $read = $folder.GetTask($name).Definition
        $expected = $definition.Actions.Item(1)
        $observed = $read.Actions.Item(1)
        $actualSid = Get-TaskPrincipalSid $read.Principal.UserId
        if ($registered.Name -ne $name -or $actualSid -ne $sid -or
            $read.Principal.LogonType -ne 3 -or $read.Principal.RunLevel -ne 0 -or
            $read.Settings.MultipleInstances -ne 2 -or -not $read.Settings.StartWhenAvailable -or
            [Xml.XmlConvert]::ToTimeSpan($read.Settings.ExecutionTimeLimit) -ne [timespan]::FromMinutes(15) -or $read.Settings.RestartCount -ne 0 -or
            $read.Actions.Count -ne 1 -or $observed.Path -ne $expected.Path -or
            $observed.Arguments -ne $expected.Arguments -or $observed.WorkingDirectory -ne $expected.WorkingDirectory -or
            $read.Triggers.Count -ne 1 -or $read.Triggers.Item(1).DaysInterval -ne 1 -or
            $read.Triggers.Item(1).StartBoundary -ne $definition.Triggers.Item(1).StartBoundary) {
            throw 'TASK_READBACK_MISMATCH'
        }
        return 'TASK_REGISTERED'
    } catch {
        if ($_.Exception.Message -in @('UNSAFE_TASK_PATH','TASK_EXISTS','SCHEDULE_NOT_READY','TASK_READBACK_MISMATCH')) {
            throw $_.Exception.Message
        }
        # Registration may have succeeded before readback failed. Do not retry.
        throw 'TASK_OUTCOME_UNKNOWN'
    }
}

Export-ModuleMember -Function Register-SearchVisibilityDaily
