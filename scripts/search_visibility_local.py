"""Owner-run Windows collector. No network without explicit --live.

Manual import accepts an already authorized refresh credential from a local
terminal. It does not obtain consent, prove granted scope or revoke old grants.
A persistent encrypted PENDING/BLOCKED guard requires manual reauthorization;
a crash may block a safe credential, intentionally. No auto-replay.
"""
import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import getpass
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import warnings

from search_visibility import InvalidObservation, _day, _timestamp
from search_visibility_api import ReadFailure
from search_visibility_oauth import refresh_access
from search_visibility_consent import authorize_google
from search_visibility_report import PROVIDERS, _prior, _window, collect_provider, report_state
from search_visibility_store import (
    StoreFailure, _SCOPES, _entry, _identity, _set_current_owner, _tree, _validate, open_store,
)

_CODES = frozenset({
    "LIVE_NOT_ENABLED", "PUBLIC_CI_FORBIDDEN", "BING_REFRESH_NOT_ENABLED",
    "UNKNOWN_PROVIDER", "CREDENTIALS_MISSING", "CREDENTIALS_INVALID",
    "OAUTH_REAUTH_REQUIRED", "OAUTH_OUTCOME_UNKNOWN", "OAUTH_MALFORMED",
    "OAUTH_SCOPE_MISMATCH", "OAUTH_ROTATION_PERSIST_FAILED", "REFRESH_BLOCKED",
    "STORE_NOT_ENABLED", "WINDOWS_REQUIRED", "STORE_NOT_PROVISIONED",
    "STORE_ACL_FAILED", "UNSAFE_STORE_PATH", "STORE_CHANGED",
    "STORE_OWNER_FAILED", "STORE_IO_FAILED", "DPAPI_FAILED", "INVALID_STORE_SIZE",
    "INVALID_STORE_RECORD", "INVALID_STORE_SLOT", "STORE_INSIDE_GIT",
    "RUN_LOCKED", "LOCK_FAILED", "SECRET_TERMINAL_REQUIRED",
    "EXISTING_CREDENTIALS", "INVALID_PERIOD", "INVALID_PREVIOUS_REPORT",
    "TLS_KEY_LOG_FORBIDDEN", "CONSENT_LISTENER_FAILED", "CONSENT_BROWSER_FAILED",
    "CONSENT_DENIED", "CONSENT_TIMEOUT", "CONSENT_REFRESH_MISSING",
    "SCHEDULE_NOT_READY", "PROXY_CONFIG_INVALID", "PROXY_BYPASS_CONFLICT",
    "OAUTH_TRANSPORT_TIMEOUT",
})


def _runtime():
    if os.name != "nt":
        raise StoreFailure("WINDOWS_REQUIRED")
    if os.environ.get("GITHUB_ACTIONS", "").lower() == "true":
        raise StoreFailure("PUBLIC_CI_FORBIDDEN")
    if os.environ.get("SSLKEYLOGFILE"):
        raise StoreFailure("TLS_KEY_LOG_FORBIDDEN")


def _acl(apply=False):
    module = str(Path(__file__).with_name("search_visibility_acl.psm1")).replace("'", "''")
    command = ("$ErrorActionPreference='Stop'; Import-Module '" + module +
               "' -Force; Initialize-SearchVisibilityStore" + (" -Apply" if apply else ""))
    try:
        result = subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", command],
                                capture_output=True, timeout=30, check=False)
    except (OSError, subprocess.SubprocessError):
        raise StoreFailure("STORE_ACL_FAILED") from None
    if result.returncode or b"PRIVATE_STORE_ACL_PASS" not in result.stdout.splitlines():
        raise StoreFailure("STORE_ACL_FAILED")


@contextmanager
def _lock(store):
    """NTFS byte-range lock; OS releases it on process termination.

    Only cooperating callers on this single local host are protected.
    Never delete or recreate the lock file during recovery.
    """
    import msvcrt
    path = store._root / "collector.lock"
    _tree(path.parent)
    before = _entry(path, missing_ok=True)
    stream = None
    try:
        if before is None:
            try:
                stream = path.open("x+b")
                _set_current_owner(path)
            except FileExistsError:
                before = _entry(path)
        if stream is None:
            stream = path.open("r+b")
        if _identity(os.fstat(stream.fileno())) != _identity(_entry(path)):
            raise StoreFailure("STORE_CHANGED")
        if before is not None and _identity(before) != _identity(_entry(path)):
            raise StoreFailure("STORE_CHANGED")
        stream.seek(0)
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise StoreFailure("RUN_LOCKED") from None
    except OSError:
        if stream is not None:
            stream.close()
        raise StoreFailure("LOCK_FAILED") from None
    except BaseException:
        if stream is not None:
            stream.close()
        raise
    try:
        yield
    finally:
        stream.close()


def _mark(store, provider, state):
    store.save(provider, "guard", {"provider": provider, "state": state})


def install_credential(store, provider, credential, *, replace=False):
    """Called under the same lock as collection. No automatic reauthorization."""
    _validate(provider, "credentials", credential)
    if provider == "bing" and not credential["client_secret"]:
        raise ReadFailure("CREDENTIALS_INVALID")
    existing = store.load(provider, "credentials")
    guard = store.load(provider, "guard")
    if (existing is not None or guard is not None) and not replace:
        raise StoreFailure("EXISTING_CREDENTIALS")
    _mark(store, provider, "PENDING")
    store.save(provider, "credentials", credential)
    _mark(store, provider, "READY")


def _failure(provider, end, now, prior, code):
    last, age = _prior(prior, provider, now)
    return {"schema": 1, "provider": provider, "site": PROVIDERS[provider],
            "attempted_at": _timestamp(now),
            "requested_windows": {str(n): _window(end, n) for n in (7, 28)},
            "last_success": last, "age_seconds": age,
            "state": "STALE" if last is not None else "UNAVAILABLE",
            "provider_freshness": "NOT_VERIFIED", "error": code, "retry_eligible": False}


def collect_local(store, provider, end, now, *, live=False, bing_candidate=False,
                  retry_transient=False):
    """Caller holds the lock. Save a pending marker BEFORE OAuth."""
    if live is not True:
        raise ReadFailure("LIVE_NOT_ENABLED")
    if provider not in PROVIDERS:
        raise ReadFailure("UNKNOWN_PROVIDER")
    _timestamp(now)
    if _day(end) >= now.date():
        raise InvalidObservation("INVALID_PERIOD")
    _window(end, 28)
    prior = store.load(provider, "report")
    _prior(prior, provider, now)
    guard = store.load(provider, "guard")
    if provider == "bing" and bing_candidate is not True:
        code = "BING_REFRESH_NOT_ENABLED"
    elif guard is None or guard.get("state") != "READY":
        code = "REFRESH_BLOCKED"
    else:
        _mark(store, provider, "PENDING")
        try:
            token = refresh_access(store, provider, live=True, bing_candidate=bing_candidate)
        except (ReadFailure, StoreFailure) as exc:
            code = str(exc) if str(exc) in _CODES else "READ_FAILED"
            # Remain PENDING even if a credential has been rotated.
        else:
            _mark(store, provider, "READY")
            record = collect_provider(provider, token, end, now, previous=prior, live=True)
            # Retry a read-only 5xx once using the same access token, never refresh.
            # Rate limits are deferred to the next run; no Retry-After guessing.
            if (retry_transient and record["error"] == "SERVER_ERROR"
                    and record.get("retry_eligible") is True):
                time.sleep(2)
                record = collect_provider(provider, token, end, now, previous=prior, live=True)
                record["read_attempts"] = 2
            else:
                record["read_attempts"] = 1
            if record["error"] in ("AUTH_REJECTED", "FORBIDDEN", "PROPERTY_NOT_VERIFIED", "WRONG_SITE",
                                   "WRONG_OR_AMBIGUOUS_SITE"):
                _mark(store, provider, "BLOCKED")
            store.save(provider, "report", record)
            return record
    record = _failure(provider, end, now, prior, code)
    store.save(provider, "report", record)
    return record


def daily_end(now):
    """Conservative candidate date: UTC date minus four calendar days.

    This is not a completeness assertion or provider timezone conversion.
    Google finalized data and Bing provider offsets still govern interpretation.
    """
    _timestamp(now)
    return (now.astimezone(timezone.utc).date() - timedelta(days=4)).isoformat()


def schedule_ready(store, provider, now, *, bing_candidate=False):
    """Require a recent observed report and a ready grant before registration.

    This does not substitute for owner reconciliation or prove provider freshness.
    """
    if provider not in PROVIDERS:
        raise ReadFailure("UNKNOWN_PROVIDER")
    if provider == "bing" and not bing_candidate:
        raise ReadFailure("BING_REFRESH_NOT_ENABLED")
    guard = store.load(provider, "guard")
    credential = store.load(provider, "credentials")
    report = store.load(provider, "report")
    if (guard is None or guard.get("state") != "READY" or credential is None
            or report is None or report.get("error") is not None
            or report.get("state") != "OBSERVED"
            or report_state(report, now)["state"] != "OBSERVED"):
        raise StoreFailure("SCHEDULE_NOT_READY")
    _validate(provider, "credentials", credential)
    return True


def authorize_local_google(store, client_id, client_secret, *, replace=False):
    """Caller holds the lock; a new explicit consent may change an old grant."""
    _validate("google", "credentials", {"provider": "google", "scope": _SCOPES["google"],
              "client_id": client_id, "client_secret": client_secret, "refresh_token": "not-issued"})
    if (store.load("google", "credentials") is not None or
            store.load("google", "guard") is not None) and not replace:
        raise StoreFailure("EXISTING_CREDENTIALS")
    _mark(store, "google", "PENDING")
    credential = authorize_google(client_id, client_secret)
    _validate("google", "credentials", credential)
    store.save("google", "credentials", credential)
    _mark(store, "google", "READY")


def _client_fields():
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise StoreFailure("SECRET_TERMINAL_REQUIRED")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            return getpass.getpass("Desktop client ID: "), getpass.getpass("Desktop client secret: ")
        except (getpass.GetPassWarning, EOFError):
            raise StoreFailure("SECRET_TERMINAL_REQUIRED") from None


def _credential(provider):
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise StoreFailure("SECRET_TERMINAL_REQUIRED")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            return {"provider": provider, "scope": _SCOPES[provider],
                    "client_id": getpass.getpass("Client ID: "),
                    "client_secret": getpass.getpass("Client secret (if applicable): "),
                    "refresh_token": getpass.getpass("Authorized refresh token: ")}
        except (getpass.GetPassWarning, EOFError):
            raise StoreFailure("SECRET_TERMINAL_REQUIRED") from None


def main():
    parser = argparse.ArgumentParser(description="Private search visibility collector")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("setup", help="explicitly provision local encrypted store")
    imp = commands.add_parser("import", help="locally import an authorized credential")
    imp.add_argument("provider", choices=PROVIDERS)
    imp.add_argument("--replace", action="store_true", help="explicit reauthorization replacement")
    auth = commands.add_parser("authorize", help="Google desktop browser consent")
    auth.add_argument("provider", choices=("google",))
    auth.add_argument("--live", action="store_true")
    auth.add_argument("--replace", action="store_true")
    run = commands.add_parser("collect")
    run.add_argument("provider", choices=PROVIDERS)
    run.add_argument("--end", required=True, help="provider's complete date, YYYY-MM-DD")
    run.add_argument("--live", action="store_true")
    run.add_argument("--bing-candidate", action="store_true")
    daily = commands.add_parser("daily", help="scheduled daily read, conservative date")
    daily.add_argument("provider", choices=PROVIDERS)
    daily.add_argument("--live", action="store_true")
    daily.add_argument("--bing-candidate", action="store_true")
    ready = commands.add_parser("schedule-ready", help="local registration preflight")
    ready.add_argument("provider", choices=PROVIDERS)
    ready.add_argument("--bing-candidate", action="store_true")
    view = commands.add_parser("show")
    view.add_argument("provider", choices=PROVIDERS)
    view.add_argument("--show-private", action="store_true")
    args = parser.parse_args()
    try:
        _runtime()
        if args.action in ("collect", "authorize", "daily") and not args.live:
            raise ReadFailure("LIVE_NOT_ENABLED")
        if args.action == "show" and (not args.show_private or not sys.stdout.isatty()):
            raise StoreFailure("SECRET_TERMINAL_REQUIRED")
        _acl(apply=args.action == "setup")
        if args.action == "setup":
            print("PRIVATE_STORE_ACL_PASS")
            return 0
        store = open_store(enabled=True)
        with _lock(store):
            _acl()
            if args.action == "authorize":
                authorize_local_google(store, *_client_fields(), replace=args.replace)
                print("CREDENTIAL_STORED")
                return 0
            if args.action == "import":
                install_credential(store, args.provider, _credential(args.provider), replace=args.replace)
                print("CREDENTIAL_STORED")
                return 0
            if args.action == "schedule-ready":
                schedule_ready(store, args.provider, datetime.now(timezone.utc),
                               bing_candidate=args.bing_candidate)
                print("SCHEDULE_READY")
                return 0
            if args.action == "show":
                record = store.load(args.provider, "report")
                if record is None:
                    print("REPORT_MISSING")
                    return 2
                print(json.dumps({"age": report_state(record, datetime.now(timezone.utc)),
                                  "report": record}, indent=2, ensure_ascii=True))
                return 0
            now = datetime.now(timezone.utc)
            end = daily_end(now) if args.action == "daily" else args.end
            record = collect_local(store, args.provider, end, now,
                                   live=args.live, bing_candidate=args.bing_candidate,
                                   retry_transient=True)
            print(record["state"] + (":" + record["error"] if record["error"] else ""))
            return 0 if record["state"] == "OBSERVED" else 2
    except (ReadFailure, StoreFailure, InvalidObservation) as exc:
        print(str(exc) if str(exc) in _CODES else "OPERATION_FAILED", file=sys.stderr)
        return 2
    except (Exception, KeyboardInterrupt):
        print("OPERATION_FAILED", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
