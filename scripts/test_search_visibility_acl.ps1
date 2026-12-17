# Synthetic, temporary Windows-only fixture. No real LOCALAPPDATA path is used.
$ErrorActionPreference = 'Stop'
if (-not $IsWindows) { throw 'WINDOWS_REQUIRED' }
$m = Import-Module (Join-Path $PSScriptRoot 'search_visibility_acl.psm1') -Force -PassThru
$base = Join-Path ([IO.Path]::GetTempPath()) ('sv-acl-' + [guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($base)
try {
    & $m {
        param($base, $scripts)
        $script:FixtureScripts = $scripts
        $blocked = $false
        try { Initialize-PrivateTree $base $false } catch { $blocked = $_.Exception.Message -eq 'STORE_NOT_PROVISIONED' }
        if (-not $blocked -or (Test-Path (Join-Path $base 'TalonSQU'))) { throw 'CHECK_CREATED_DIRECTORY' }
        Write-Output 'ACL_CHECK_NO_WRITE_PASS'
        if ((Initialize-PrivateTree $base $true) -ne 'PRIVATE_STORE_ACL_PASS') { throw 'PROVISION_FAILED' }
        if ((Initialize-PrivateTree $base $false) -ne 'PRIVATE_STORE_ACL_PASS') { throw 'CHECK_FAILED' }
        Write-Output 'ACL_DIRECTORY_PASS'
        $root = Join-Path $base 'TalonSQU\SearchVisibility'
        $file = Join-Path $root 'reports\google.dpapi'
        # Exercise the actual encrypted store's new-file owner, not a raw file.
        python -B -c 'import sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]); import search_visibility_store as s; from search_visibility import GOOGLE_SITE; s._Store(Path(sys.argv[2])).save("google","report",{"schema":1,"provider":"google","site":GOOGLE_SITE,"state":"UNAVAILABLE","last_success":None})' $script:FixtureScripts $root
        if ($LASTEXITCODE -ne 0) { throw 'STORE_FIXTURE_FAILED' }
        python -B -c 'import sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]); import search_visibility_local as l; from search_visibility_store import _Store; s=_Store(Path(sys.argv[2])); lock=l._lock(s); lock.__enter__(); l._mark(s,"google","PENDING"); lock.__exit__(None,None,None)' $script:FixtureScripts $root
        if ($LASTEXITCODE -ne 0) { throw 'GUARD_FIXTURE_FAILED' }
        if ((Initialize-PrivateTree $base $false) -ne 'PRIVATE_STORE_ACL_PASS') { throw 'FILE_ACL_FAILED' }
        Write-Output 'ACL_LOCK_GUARD_PASS'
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
    } $base $PSScriptRoot
    if ($env:GITHUB_ACTIONS -eq 'true') {
        $blocked = $false
        try { Initialize-SearchVisibilityStore -Apply } catch { $blocked = $_.Exception.Message -eq 'PUBLIC_CI_FORBIDDEN' }
        if (-not $blocked) { throw 'PUBLIC_CI_NOT_BLOCKED' }
    }
    Write-Output 'ACL_FIXTURES_PASS'
} finally {
    Remove-Item -LiteralPath $base -Recurse -Force
}
