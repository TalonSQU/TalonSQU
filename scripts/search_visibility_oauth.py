"""OAuth refresh candidates for the approved private Windows runtime.

No consent flow, token printing, automatic retries or endpoint fallback.
Bing documentation disagrees on the refresh grant/URL; use the documented
prose URL and sample refresh_token grant only with explicit candidate opt-in.
A missing response scope is NOT independent evidence of granted permissions.
"""
from http.client import HTTPException
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, build_opener

from search_visibility_api import NoRedirect, ReadFailure, _decode, _enable, _transport_handlers
from search_visibility_store import StoreFailure, _validate, _SCOPES

_ENDPOINTS = {"google": "https://oauth2.googleapis.com/token",
              "bing": "https://www.bing.com/webmasters/oauth/token"}


def _token_response(provider, old, payload):
    if type(payload) is not dict or "error" in payload:
        raise ReadFailure("OAUTH_MALFORMED")
    token = payload.get("access_token")
    try:
        _enable(True, token)
    except ReadFailure:
        raise ReadFailure("OAUTH_MALFORMED") from None
    kind = payload.get("token_type")
    expires = payload.get("expires_in")
    if (type(kind) is not str or kind.lower() != "bearer"
            or type(expires) is not int or not 1 <= expires <= 86400):
        raise ReadFailure("OAUTH_MALFORMED")
    if "scope" in payload:
        scope = payload["scope"]
        if type(scope) is not str or scope.split() != [_SCOPES[provider]]:
            raise ReadFailure("OAUTH_SCOPE_MISMATCH")
    updated = dict(old)
    if "refresh_token" in payload:
        updated["refresh_token"] = payload["refresh_token"]
    try:
        _validate(provider, "credentials", updated)
    except StoreFailure:
        raise ReadFailure("OAUTH_MALFORMED") from None
    return token, updated


def _exchange(provider, credentials):
    form = {"client_id": credentials["client_id"],
            "grant_type": "refresh_token",
            "refresh_token": credentials["refresh_token"]}
    if credentials["client_secret"]:
        form["client_secret"] = credentials["client_secret"]
    return _post_form(provider, form)


def _post_form(provider, form):
    """Fixed OAuth endpoint, one attempt, never log raw provider errors."""
    request = Request(_ENDPOINTS[provider], method="POST",
                      data=urlencode(form).encode("ascii"),
                      headers={"Content-Type": "application/x-www-form-urlencoded",
                               "Accept": "application/json",
                               "Accept-Encoding": "identity"})
    handlers = _transport_handlers(_ENDPOINTS[provider])
    failure = None
    try:
        with build_opener(*handlers).open(request, timeout=15) as response:
            if response.status != 200:
                failure = ReadFailure("OAUTH_OUTCOME_UNKNOWN")
            else:
                return _decode(response)
    except HTTPError as exc:
        # A failed/uncertain refresh may have rotated the credential. Never
        # replay automatically or inspect/log the provider's raw error body.
        code = exc.code
        try:
            exc.close()
        except (OSError, HTTPException):
            pass
        failure = ReadFailure("OAUTH_REAUTH_REQUIRED" if code in (400, 401, 403)
                              else "OAUTH_OUTCOME_UNKNOWN")
    except (URLError, OSError) as exc:
        reason = exc.reason if isinstance(exc, URLError) else exc
        failure = ReadFailure("OAUTH_TRANSPORT_TIMEOUT" if isinstance(reason, TimeoutError)
                              else "OAUTH_OUTCOME_UNKNOWN")
    except (ReadFailure, HTTPException, ValueError, RecursionError):
        failure = ReadFailure("OAUTH_OUTCOME_UNKNOWN")
    raise failure


def refresh_access(store, provider, *, live=False, bing_candidate=False):
    """Persist a rotated refresh credential BEFORE returning access token.

    Caller must serialize the complete operation, including the read/store/use
    sequence. No durable uncertain-outcome guard here; manual reconciliation
    required on failure before another refresh.
    """
    if live is not True:
        raise ReadFailure("LIVE_NOT_ENABLED")
    if os.environ.get("GITHUB_ACTIONS", "").lower() == "true":
        raise ReadFailure("PUBLIC_CI_FORBIDDEN")
    if provider not in _ENDPOINTS:
        raise ReadFailure("UNKNOWN_PROVIDER")
    if provider == "bing" and bing_candidate is not True:
        raise ReadFailure("BING_REFRESH_NOT_ENABLED")
    credentials = store.load(provider, "credentials")
    if credentials is None:
        raise ReadFailure("CREDENTIALS_MISSING")
    _validate(provider, "credentials", credentials)
    if provider == "bing" and not credentials["client_secret"]:
        raise ReadFailure("CREDENTIALS_INVALID")
    payload = _exchange(provider, credentials)
    access, updated = _token_response(provider, credentials, payload)
    if updated != credentials:
        try:
            store.save(provider, "credentials", updated)
        except StoreFailure:
            raise ReadFailure("OAUTH_ROTATION_PERSIST_FAILED") from None
    return access
