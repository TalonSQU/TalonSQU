# Private search visibility

[Русский](SEARCH-VISIBILITY.md) · **English**

Code and synthetic tests are public; authorization, statistics and reports stay on the owner's PC. The current candidate uses Windows 11, PowerShell 7 and trusted Python 3.10+. Use only after the owner approves local execution. Never put secrets in chat, command arguments, environment variables, logs or public issues. Do not run elevated or use terminal transcription. DPAPI does not protect against processes running as the same user.

## First Google check

1. Fast-forward a clean local main from GitHub; verify the successful final CI for the intended version.
2. In an existing Google Cloud project, enable Search Console API, configure consent and create a Desktop app OAuth client. Do not grant write access. External Testing mode limits refresh-token lifetime (typically seven days for this scope); check consent mode before scheduling. Do not automatically create additional cloud resources.
3. From the project root in an ordinary local terminal, execute separately, continuing only on exit code 0:

```powershell
python -B -E -s scripts/search_visibility_local.py setup
python -B -E -s scripts/search_visibility_local.py authorize google --live
python -B -E -s scripts/search_visibility_local.py daily google --live
python -B -E -s scripts/search_visibility_local.py show google --show-private
```

Enter the desktop client ID and secret in hidden local prompts; approve Search Console read permission only. Reconcile period, exact resource, counts and sitemap/page status with Google console. EMPTY/PARTIAL does not mean zero; OBSERVED does not establish freshness or complete coverage. Stop on mismatch. Never send the report to public GitHub.

## Daily run

Only after manual reconciliation and acceptance. In ordinary PowerShell 7 from the project root:

```powershell
Import-Module ./scripts/search_visibility_schedule.psm1 -Force
$python = python -c "import sys; print(sys.executable)"
Register-SearchVisibilityDaily -Provider google -PythonPath $python -At '11:30' -Apply
```

11:30 is a proposed local time, configurable before registration. The task uses the currently logged-on user, stores no password, runs without elevation and does not wake the PC. A missed run may start when available. The period is chosen as UTC date minus four days and interpreted according to provider rules; completeness is not guaranteed. The report includes rolling 7/28-day windows. Do not automatically update code in the local checkout. A trusted checkout and Python are required. Synthetic task-definition checks do not prove registration or actual execution on the owner's PC.

In Task Scheduler check TalonSQU-SearchVisibility-google, its principal, action, time and Last Run Result; perform a manual run in the UI and observe the next scheduled run. Exit 0 means a saved observation, 2 means refusal or no observation. Inspect private report age separately. Do not accept until two verified collections and reconciliation. On TASK_EXISTS or TASK_OUTCOME_UNKNOWN, do not repeat registration: inspect the task first. To stop, disable only this task in Task Scheduler. For PENDING/BLOCKED, do not delete guard or lock: disable the task, inspect provider grant, and if needed perform explicit new authorization with --replace. To revoke access, disable the task and revoke the grant in the provider account settings; decide separately whether to delete local encrypted records.

## Bing

Browser flow remains unverified: registered redirect, state and PKCE need confirmation. Do not use broader permissions, arbitrary callbacks or an API key in place of read-only OAuth. If the owner already obtained an authorized refresh token securely, import bing accepts it only in hidden local prompts; daily bing --live --bing-candidate requires explicit approval and reconciliation. Bing task registration additionally requires -BingCandidate. Do not enable until actual verification.

## Sources and criteria

External references: Google Search Console Search Analytics query, OAuth 2.0 for Mobile & Desktop Apps; Microsoft Learn TaskFolder.RegisterTaskDefinition, TaskSettings.MultipleInstances, Bing Webmaster OAuth2. Documentation is not live-access evidence. [Issue #67](https://github.com/TalonSQU/TalonSQU/issues/67).

## Local proxy

The owner may explicitly configure a trusted loopback HTTP CONNECT proxy without credentials. 10809 is an example; use a verified port.
```powershell
$key = 'HKCU:\Software\TalonSQU\SearchVisibility'
New-Item -Path $key -Force | Out-Null
New-ItemProperty -Path $key -Name HttpProxyPort -PropertyType DWord -Value 10809 -Force | Out-Null
```

Shared by OAuth, API and scheduled runs; system proxy unchanged. TLS and redirect rejection remain. Proxy bypass conflict fails closed. Remove with `Remove-ItemProperty -Path $key -Name HttpProxyPort`. Without the setting, previous behavior remains. OAUTH_TRANSPORT_TIMEOUT does not permit refresh replay; explicitly reauthorize if PENDING.
