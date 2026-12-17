# Synthetic, temporary Windows-only fixture. No real LOCALAPPDATA path is used.
$ErrorActionPreference = 'Stop'
if (-not $IsWindows) { throw 'WINDOWS_REQUIRED' }
$m = Import-Module (Join-Path $PSScriptRoot 'search_visibility_acl.psm1') -Force -PassThru
$base = Join-Path ([IO.Path]::GetTempPath()) ('sv-acl-' + [guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($base)
try {
    & $m {
        param($base)
        $blocked = $false
        try { Initialize-PrivateTree $base $false } catch { $blocked = $_.Exception.Message -eq 'STORE_NOT_PROVISIONED' }
        if (-not $blocked -or (Test-Path (Join-Path $base 'TalonSQU'))) { throw 'CHECK_CREATED_DIRECTORY' }
        if ((Initialize-PrivateTree $base $true) -ne 'PRIVATE_STORE_ACL_PASS') { throw 'PROVISION_FAILED' }
        if ((Initialize-PrivateTree $base $false) -ne 'PRIVATE_STORE_ACL_PASS') { throw 'CHECK_FAILED' }
        $root = Join-Path $base 'TalonSQU\SearchVisibility'
        $file = Join-Path $root 'reports\google.dpapi'
        [IO.File]::WriteAllBytes($file, [byte[]](1,2,3))
        if ((Initialize-PrivateTree $base $false) -ne 'PRIVATE_STORE_ACL_PASS') { throw 'FILE_ACL_FAILED' }
        $acl = Get-Acl -LiteralPath (Join-Path $root 'reports')
        $other = [Security.Principal.SecurityIdentifier]::new('S-1-1-0')
        $rule = [Security.AccessControl.FileSystemAccessRule]::new(
            $other, [Security.AccessControl.FileSystemRights]::Read,
            [Security.AccessControl.AccessControlType]::Allow)
        $acl.AddAccessRule($rule)
        Set-Acl -LiteralPath (Join-Path $root 'reports') -AclObject $acl
        $blocked = $false
        try { Initialize-PrivateTree $base $true } catch { $blocked = $_.Exception.Message -eq 'UNSAFE_STORE_ACL' }
        if (-not $blocked) { throw 'BROAD_ACL_NOT_REJECTED' }
        if (-not (Test-Path -LiteralPath $file)) { throw 'EXISTING_FILE_CHANGED' }
    } $base
    if ($env:GITHUB_ACTIONS -eq 'true') {
        $blocked = $false
        try { Initialize-SearchVisibilityStore -Apply } catch { $blocked = $_.Exception.Message -eq 'PUBLIC_CI_FORBIDDEN' }
        if (-not $blocked) { throw 'PUBLIC_CI_NOT_BLOCKED' }
    }
    Write-Output 'ACL_FIXTURES_PASS'
} finally {
    Remove-Item -LiteralPath $base -Recurse -Force
}
