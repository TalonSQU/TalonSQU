"""Google desktop OAuth consent: loopback only, PKCE S256 and one code exchange.

Bing Webmaster's published contract does not establish local redirect/state/PKCE
compatibility; no browser implementation or weaker fallback is provided for Bing.
Real consent requires an owner-created desktop OAuth client and enabled API.
"""
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import secrets
import time
from urllib.parse import parse_qs, urlencode, urlsplit
import webbrowser

from search_visibility_api import ReadFailure, _GOOGLE, _read, google_property
from search_visibility_oauth import _post_form, _token_response
from search_visibility_store import _SCOPES, _validate

_AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
_CALLBACK = "/"
_WAIT_SECONDS = 180
_MAX_REQUESTS = 24


def _challenge(verifier):
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")


def _authorization_url(client_id, redirect, state, verifier):
    return _AUTH + "?" + urlencode({
        "client_id": client_id, "redirect_uri": redirect, "response_type": "code",
        "scope": _SCOPES["google"], "state": state,
        "code_challenge": _challenge(verifier), "code_challenge_method": "S256",
        "access_type": "offline", "prompt": "consent",
    })


def _callback(target, host, expected_host, state):
    if host != expected_host or len(target) > 16384:
        return None
    try:
        parts = urlsplit(target)
        if parts.scheme or parts.netloc or parts.path != _CALLBACK or parts.fragment:
            return None
        query = parse_qs(parts.query, keep_blank_values=True, strict_parsing=True,
                         max_num_fields=16, encoding="utf-8", errors="strict")
        if any(len(values) != 1 for values in query.values()):
            return None
        received = query.get("state", [""])[0]
        if not secrets.compare_digest(received.encode("utf-8"), state.encode("ascii")):
            return None
    except (ValueError, UnicodeError):
        return None
    if "error" in query:
        return ("DENIED", None) if "code" not in query else None
    code = query.get("code", [""])[0]
    if not 1 <= len(code) <= 8192 or any(ord(c) < 33 or ord(c) > 126 for c in code):
        return None
    return ("CODE", code)


class _Loopback(HTTPServer):
    allow_reuse_address = False

    def get_request(self):
        sock, addr = super().get_request()
        sock.settimeout(2)
        self.requests += 1
        return sock, addr

    def handle_error(self, request, client_address):
        # BaseServer normally logs tracebacks; never emit callback data.
        pass


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        server = self.server
        result = _callback(self.path, self.headers.get("Host"),
                           server.expected_host, server.state)
        if result is not None and server.result is None:
            server.result = result
        body = (b"Authorization response received. Return to the application."
                if result is not None else b"Invalid callback.")
        self.send_response(200 if result is not None else 400)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _browser_code(client_id, state, verifier):
    # Bind before opening the browser; never expose a listener on other NICs.
    try:
        server = _Loopback(("127.0.0.1", 0), _Handler)
    except OSError:
        raise ReadFailure("CONSENT_LISTENER_FAILED") from None
    with server:
        server.expected_host = "127.0.0.1:" + str(server.server_port)
        server.state = state
        server.result = None
        server.requests = 0
        redirect = "http://" + server.expected_host + _CALLBACK
        deadline = time.monotonic() + _WAIT_SECONDS
        try:
            if not webbrowser.open(_authorization_url(client_id, redirect, state, verifier)):
                raise ReadFailure("CONSENT_BROWSER_FAILED")
        except (OSError, webbrowser.Error):
            raise ReadFailure("CONSENT_BROWSER_FAILED") from None
        while server.requests < _MAX_REQUESTS:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            server.timeout = min(remaining, 1)
            server.handle_request()
            if server.result is not None:
                kind, code = server.result
                if kind != "CODE":
                    raise ReadFailure("CONSENT_DENIED")
                return code, redirect
        raise ReadFailure("CONSENT_TIMEOUT")


def authorize_google(client_id, client_secret):
    """Return only the validated refresh credential after exact property read."""
    # Placeholder is never sent or persisted: validates client fields before I/O.
    candidate = {"provider": "google", "scope": _SCOPES["google"],
                 "client_id": client_id, "client_secret": client_secret,
                 "refresh_token": "not-issued"}
    _validate("google", "credentials", candidate)
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    code, redirect = _browser_code(client_id, state, verifier)
    form = {"client_id": client_id, "code": code, "code_verifier": verifier,
            "redirect_uri": redirect, "grant_type": "authorization_code"}
    if client_secret:
        form["client_secret"] = client_secret
    payload = _post_form("google", form)
    if type(payload) is not dict or "refresh_token" not in payload:
        raise ReadFailure("CONSENT_REFRESH_MISSING")
    if type(payload.get("scope")) is not str or payload["scope"].split() != [_SCOPES["google"]]:
        raise ReadFailure("OAUTH_SCOPE_MISMATCH")
    access, credential = _token_response("google", candidate, payload)
    google_property(_read("google", _GOOGLE, access))
    return credential
