# Windows PowerShell 7+: protected directory provisioning, no credentials or network.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Assert-PlainDirectory([string]$Path) {
    $item = Get-Item -LiteralPath $Path -Force -ErrorAction Stop
    if (-not $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'UNSAFE_STORE_PATH'
    }
    if (Test-Path -LiteralPath (Join-Path $Path '.git')) { throw 'STORE_INSIDE_GIT' }
}

function Assert-Ancestors([string]$Path) {
    $dir = [IO.DirectoryInfo]::new($Path)
    while ($null -ne $dir) {
        Assert-PlainDirectory $dir.FullName
        $dir = $dir.Parent
    }
}

function New-PrivateAcl {
    $user = [Security.Principal.WindowsIdentity]::GetCurrent().User
    $system = [Security.Principal.SecurityIdentifier]::new('S-1-5-18')
    $acl = [Security.AccessControl.DirectorySecurity]::new()
    $acl.SetOwner($user)
    $acl.SetAccessRuleProtection($true, $false)
    foreach ($sid in @($user, $system)) {
        $rule = [Security.AccessControl.FileSystemAccessRule]::new(
            $sid, [Security.AccessControl.FileSystemRights]::FullControl,
            ([Security.AccessControl.InheritanceFlags]::ContainerInherit -bor
             [Security.AccessControl.InheritanceFlags]::ObjectInherit),
            [Security.AccessControl.PropagationFlags]::None,
            [Security.AccessControl.AccessControlType]::Allow)
        $acl.AddAccessRule($rule)
    }
    return $acl
}

function Assert-PrivateAcl([string]$Path, [bool]$Directory) {
    $user = [Security.Principal.WindowsIdentity]::GetCurrent().User
    $expected = @($user.Value, 'S-1-5-18')
    $item = Get-Item -LiteralPath $Path -Force
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
        ($item.PSIsContainer -ne $Directory)) { throw 'UNSAFE_STORE_PATH' }
    $acl = Get-Acl -LiteralPath $Path
    if ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $user.Value) {
        throw 'UNSAFE_STORE_OWNER'
    }
    if ($Directory -and -not $acl.AreAccessRulesProtected) { throw 'UNSAFE_STORE_ACL' }
    $rules = @($acl.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier]))
    if ($rules.Count -ne 2) { throw 'UNSAFE_STORE_ACL' }
    foreach ($sid in $expected) {
        $match = @($rules | Where-Object { $_.IdentityReference.Value -eq $sid })
        if ($match.Count -ne 1 -or
            $match[0].AccessControlType -ne [Security.AccessControl.AccessControlType]::Allow -or
            $match[0].FileSystemRights -ne [Security.AccessControl.FileSystemRights]::FullControl -or
            $match[0].PropagationFlags -ne [Security.AccessControl.PropagationFlags]::None) {
            throw 'UNSAFE_STORE_ACL'
        }
        if ($Directory -and ($match[0].IsInherited -or
            $match[0].InheritanceFlags -ne
              ([Security.AccessControl.InheritanceFlags]::ContainerInherit -bor
               [Security.AccessControl.InheritanceFlags]::ObjectInherit))) {
            throw 'UNSAFE_STORE_ACL'
        }
    }
}

function Initialize-PrivateTree([string]$Base, [bool]$Apply) {
    Assert-Ancestors $Base
    $parent = Join-Path $Base 'TalonSQU'
    $root = Join-Path $parent 'SearchVisibility'
    if (-not (Test-Path -LiteralPath $parent)) {
        if (-not $Apply) { throw 'STORE_NOT_PROVISIONED' }
        [void][IO.Directory]::CreateDirectory($parent)
    }
    Assert-Ancestors $parent
    foreach ($dir in @($root, (Join-Path $root 'credentials'), (Join-Path $root 'reports'))) {
        if (-not (Test-Path -LiteralPath $dir)) {
            if (-not $Apply) { throw 'STORE_NOT_PROVISIONED' }
            # Create with protected ACL, rather than briefly inheriting broad rights.
            [void][IO.FileSystemAclExtensions]::CreateDirectory((New-PrivateAcl), $dir)
            # Some Windows creation paths use the token's default owner.
            # Only assign ownership on the newly created directory.
            $createdAcl = Get-Acl -LiteralPath $dir
            $createdAcl.SetOwner([Security.Principal.WindowsIdentity]::GetCurrent().User)
            Set-Acl -LiteralPath $dir -AclObject $createdAcl
        }
        Assert-PlainDirectory $dir
        Assert-PrivateAcl $dir $true
    }
    $lock = Join-Path $root 'collector.lock'
    if (Test-Path -LiteralPath $lock) { Assert-PrivateAcl $lock $false }
    foreach ($dir in @((Join-Path $root 'credentials'), (Join-Path $root 'reports'))) {
        foreach ($entry in @(Get-ChildItem -LiteralPath $dir -Force)) {
            $allowed = @('google.dpapi', 'bing.dpapi')
            if ($dir -eq (Join-Path $root 'credentials')) {
                $allowed += @('google.refresh.dpapi', 'bing.refresh.dpapi')
            }
            if ($entry.Name -notin $allowed) { throw 'UNEXPECTED_STORE_ENTRY' }
            Assert-PrivateAcl $entry.FullName $false
        }
    }
    return 'PRIVATE_STORE_ACL_PASS'
}

function Initialize-SearchVisibilityStore {
    [CmdletBinding()]
    param([switch]$Apply)
    if (-not $IsWindows -or $PSVersionTable.PSVersion.Major -lt 7) { throw 'WINDOWS_PWSH_REQUIRED' }
    if ($env:GITHUB_ACTIONS -eq 'true') { throw 'PUBLIC_CI_FORBIDDEN' }
    $base = $env:LOCALAPPDATA
    if ([string]::IsNullOrWhiteSpace($base) -or $base -notmatch '^[A-Za-z]:\\' -or
        $base -match '(^|\\)\.\.?(\\|$)' -or $base.Substring(2).Contains(':')) { throw 'UNSAFE_STORE_PATH' }
    try { Initialize-PrivateTree $base ([bool]$Apply) }
    catch {
        # No raw OS exception or path in the public-facing result.
        if ($_.Exception.Message -in @('STORE_NOT_PROVISIONED','STORE_INSIDE_GIT',
            'UNSAFE_STORE_PATH','UNSAFE_STORE_OWNER','UNSAFE_STORE_ACL','UNEXPECTED_STORE_ENTRY')) {
            throw $_.Exception.Message
        }
        throw 'STORE_ACL_FAILED'
    }
}

Export-ModuleMember -Function Initialize-SearchVisibilityStore
