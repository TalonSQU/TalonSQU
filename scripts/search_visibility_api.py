"""Explicitly enabled, read-only Search Console/Bing candidate transport.

No CLI, credentials acquisition, persistence, refresh, automatic retry or logging.
Use only owner-approved read scopes and a trusted private execution environment.
The Bing OAuth host is a documented candidate; live compatibility is unverified.
"""
from http.client import HTTPException
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, ProxyHandler, proxy_bypass

from search_visibility import (
    BING_SITE, GOOGLE_SITE, PAGES, InvalidObservation, _period, _timestamp,
    bing_observation, classify_http, google_observation, google_query,
)

_GOOGLE = "https://www.googleapis.com/webmasters/v3/sites/" + quote(GOOGLE_SITE, safe="")
_BING = "https://www.bing.com/webmaster/api.svc/json/"
_TOKEN = re.compile(r"[A-Za-z0-9._~+/-]+=*")
_MAX_BYTES = 1024 * 1024
_TIMEOUT = 15


class ReadFailure(RuntimeError):
    """Fixed diagnostic only; eligible is advice, not a performed retry."""

    def __init__(self, code, eligible=False):
        super().__init__(code)
        self.eligible = eligible


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _local_proxy_port():
    if os.name != "nt":
        return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\TalonSQU\SearchVisibility") as key:
            port, kind = winreg.QueryValueEx(key, "HttpProxyPort")
    except FileNotFoundError:
        return None
    except OSError:
        raise ReadFailure("PROXY_CONFIG_INVALID") from None
    if kind != winreg.REG_DWORD or type(port) is not int or not 1 <= port <= 65535:
        raise ReadFailure("PROXY_CONFIG_INVALID")
    return port


def _transport_handlers(url):
    port = _local_proxy_port()
    if port is None:
        return (NoRedirect(),)
    if proxy_bypass(urlsplit(url).hostname):
        raise ReadFailure("PROXY_BYPASS_CONFLICT")
    return (NoRedirect(), ProxyHandler({"https": "http://127.0.0.1:" + str(port)}))


def _enable(live, token):
    if live is not True:
        raise ReadFailure("LIVE_NOT_ENABLED")
    if type(token) is not str or not 1 <= len(token) <= 16384 or not _TOKEN.fullmatch(token):
        raise ReadFailure("INVALID_ACCESS_TOKEN")


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("DUPLICATE_KEY")
        result[key] = value
    return result


def _bad_constant(value):
    raise ValueError("INVALID_CONSTANT")


def _decode(response):
    if response.headers.get_content_type() != "application/json":
        raise ReadFailure("UNEXPECTED_CONTENT_TYPE")
    data = response.read(_MAX_BYTES + 1)
    if len(data) > _MAX_BYTES:
        raise ReadFailure("RESPONSE_TOO_LARGE")
    try:
        result = json.loads(data.decode("utf-8"), object_pairs_hook=_pairs,
                            parse_constant=_bad_constant)
    except (ValueError, RecursionError):
        result = None
    if type(result) is not dict:
        raise ReadFailure("MALFORMED_JSON")
    return result


def _http_failure(provider, response):
    error_code = None
    # Only the known Bing error classification is retained, never its body.
    if provider == "bing" and response.code == 400:
        try:
            error_code = _decode(response).get("ErrorCode")
        except (ReadFailure, OSError, ValueError, HTTPException):
            pass
    code, eligible = classify_http(provider, response.code,
                                   bing_error_code=error_code)
    return ReadFailure(code, eligible)


def _read(provider, url, token, body=None):
    """Internal, fixed call sites only. No user-supplied destination or method."""
    request = Request(url, method="GET" if body is None else "POST",
                      headers={"Authorization": "Bearer " + token,
                               "Accept": "application/json",
                               "Accept-Encoding": "identity"},
                      data=None if body is None else json.dumps(
                          body, allow_nan=False, separators=(",", ":")).encode("utf-8"))
    if body is not None:
        request.add_header("Content-Type", "application/json")
    failure = None
    try:
        # Default certificate validation and existing system proxy settings.
        with build_opener(*_transport_handlers(url)).open(request, timeout=_TIMEOUT) as response:
            if response.status != 200:
                code, eligible = classify_http(provider, response.status)
                failure = ReadFailure(code, eligible)
            else:
                return _decode(response)
    except HTTPError as exc:
        try:
            failure = _http_failure(provider, exc)
        finally:
            try:
                exc.close()
            except (OSError, HTTPException):
                pass
    except ReadFailure as exc:
        failure = ReadFailure(str(exc), exc.eligible)
    except (URLError, OSError, ValueError, RecursionError, HTTPException):
        failure = ReadFailure("TRANSPORT_FAILED")
    # Raise outside the exception handler to avoid attaching raw exceptions.
    raise failure


def google_property(payload):
    """Validate an exact Sites.get response, not the token's OAuth scopes."""
    if type(payload) is not dict or "error" in payload:
        raise ReadFailure("MALFORMED_PROPERTY")
    if payload.get("siteUrl") != GOOGLE_SITE:
        raise ReadFailure("WRONG_SITE")
    if payload.get("permissionLevel") not in (
            "siteOwner", "siteFullUser", "siteRestrictedUser"):
        raise ReadFailure("PROPERTY_NOT_VERIFIED")


def bing_property(payload):
    """GetUserSites is account-wide metadata; retain no other site details."""
    if type(payload) is not dict or "ErrorCode" in payload or "error" in payload:
        raise ReadFailure("MALFORMED_PROPERTY")
    rows = payload.get("d")
    if type(rows) is not list or len(rows) > 10000:
        raise ReadFailure("MALFORMED_PROPERTY")
    matches = []
    for row in rows:
        if type(row) is not dict or type(row.get("Url")) is not str:
            raise ReadFailure("MALFORMED_PROPERTY")
        if row["Url"] == BING_SITE:
            matches.append(row)
    if len(matches) != 1:
        raise ReadFailure("WRONG_OR_AMBIGUOUS_SITE")
    if matches[0].get("IsVerified") is not True:
        raise ReadFailure("PROPERTY_NOT_VERIFIED")


def read_google(token, start, end, collected_at, *, live=False):
    """Return three independent observations; no partial success on failure."""
    _enable(live, token)
    _period(start, end)
    _timestamp(collected_at)
    bodies = [(page, google_query(GOOGLE_SITE, start, end, page))
              for page in (None, *PAGES)]
    google_property(_read("google", _GOOGLE, token))
    return [google_observation(GOOGLE_SITE, start, end, collected_at,
                              _read("google", _GOOGLE + "/searchAnalytics/query",
                                    token, body), page)
            for page, body in bodies]


def read_bing(token, start, end, collected_at, *, live=False):
    """Read only the exact site's traffic after the exact-property check."""
    _enable(live, token)
    _period(start, end)
    _timestamp(collected_at)
    bing_property(_read("bing", _BING + "GetUserSites", token))
    payload = _read("bing", _BING + "GetRankAndTrafficStats?" +
                    urlencode({"siteUrl": BING_SITE}), token)
    return bing_observation(BING_SITE, start, end, collected_at, payload)
