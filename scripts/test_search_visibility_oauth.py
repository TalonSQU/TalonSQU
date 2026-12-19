import io
import json
from email.message import Message
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs
import unittest
from unittest.mock import Mock, patch

import search_visibility_oauth as o
from search_visibility_api import ReadFailure
from search_visibility_store import StoreFailure, _SCOPES


def creds(provider="google"):
    return {"provider": provider, "scope": _SCOPES[provider],
            "client_id": "synthetic-client", "client_secret": "synthetic-secret",
            "refresh_token": "synthetic-old"}


def reply(**extra):
    return {"access_token": "synthetic-access", "expires_in": 3600,
            "token_type": "Bearer", **extra}


def response(payload):
    obj = io.BytesIO(json.dumps(payload).encode())
    obj.headers = Message()
    obj.headers["Content-Type"] = "application/json"
    obj.status = 200
    return obj


class OAuthTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(o.os.environ, {"GITHUB_ACTIONS": "false"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.store = Mock()
        self.store.load.return_value = creds()

    def test_proxy_and_timeout(self):
        import search_visibility_api as api
        with patch.object(api, "_local_proxy_port", return_value=12345), patch.object(api, "proxy_bypass", return_value=False):
            with patch.object(o, "build_opener") as opener:
                opener.return_value.open.side_effect = URLError(TimeoutError("synthetic-secret"))
                with self.assertRaisesRegex(ReadFailure, "^OAUTH_TRANSPORT_TIMEOUT$") as caught:
                    o.refresh_access(self.store, "google", live=True)
                self.assertIsNone(caught.exception.__context__)
                self.assertEqual(opener.call_args.args[1].proxies, {"https": "http://127.0.0.1:12345"})
                self.assertEqual(opener.return_value.open.call_count, 1)
                self.store.save.assert_not_called()

    def test_explicit_and_ci_gate(self):
        with patch.object(o, "_exchange") as send:
            with self.assertRaisesRegex(ReadFailure, "^LIVE_NOT_ENABLED$"):
                o.refresh_access(self.store, "google")
            with patch.dict(o.os.environ, {"GITHUB_ACTIONS": "true"}):
                with self.assertRaisesRegex(ReadFailure, "^PUBLIC_CI_FORBIDDEN$"):
                    o.refresh_access(self.store, "google", live=True)
            with self.assertRaisesRegex(ReadFailure, "^BING_REFRESH_NOT_ENABLED$"):
                o.refresh_access(self.store, "bing", live=True)
            self.store.load.assert_not_called()
            send.assert_not_called()

    def test_google_fixed_form(self):
        with patch.object(o, "build_opener") as opener:
            opener.return_value.open.return_value = response(reply(scope=_SCOPES["google"]))
            access = o.refresh_access(self.store, "google", live=True)
            self.assertEqual(access, "synthetic-access")
            req = opener.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url, "https://oauth2.googleapis.com/token")
            self.assertEqual(req.get_method(), "POST")
            self.assertIsNone(req.get_header("Authorization"))
            self.assertEqual(parse_qs(req.data.decode()), {
                "grant_type": ["refresh_token"], "client_id": ["synthetic-client"],
                "client_secret": ["synthetic-secret"], "refresh_token": ["synthetic-old"]})
            self.assertIsInstance(opener.call_args.args[0], o.NoRedirect)
            self.store.save.assert_not_called()

    def test_bing_candidate_fixed_form(self):
        self.store.load.return_value = creds("bing")
        with patch.object(o, "build_opener") as opener:
            opener.return_value.open.return_value = response(reply())
            self.assertEqual(o.refresh_access(self.store, "bing", live=True,
                                             bing_candidate=True), "synthetic-access")
            req = opener.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url, "https://www.bing.com/webmasters/oauth/token")
            self.assertEqual(parse_qs(req.data.decode())["grant_type"], ["refresh_token"])
            self.store.save.assert_not_called()

    def test_missing_and_wrong_scope_before_request(self):
        with patch.object(o, "_exchange") as send:
            self.store.load.return_value = None
            with self.assertRaisesRegex(ReadFailure, "^CREDENTIALS_MISSING$"):
                o.refresh_access(self.store, "google", live=True)
            self.store.load.return_value = {**creds(), "scope": "write"}
            with self.assertRaises(StoreFailure):
                o.refresh_access(self.store, "google", live=True)
            send.assert_not_called()

    def test_rotation_persisted_before_return(self):
        old = creds()
        self.store.load.return_value = old
        with patch.object(o, "_exchange", return_value=reply(refresh_token="synthetic-new")):
            self.assertEqual(o.refresh_access(self.store, "google", live=True),
                             "synthetic-access")
        self.store.save.assert_called_once_with("google", "credentials",
                                                {**old, "refresh_token": "synthetic-new"})
        self.assertEqual(old["refresh_token"], "synthetic-old")

    def test_rotation_write_failure_no_access(self):
        self.store.save.side_effect = StoreFailure("STORE_IO_FAILED")
        with patch.object(o, "_exchange", return_value=reply(refresh_token="synthetic-new")):
            with self.assertRaisesRegex(ReadFailure, "^OAUTH_ROTATION_PERSIST_FAILED$"):
                o.refresh_access(self.store, "google", live=True)

    def test_bad_scope_rejected(self):
        for scope in ("", "write", _SCOPES["google"] + " write", None):
            with patch.object(o, "_exchange", return_value=reply(scope=scope)):
                with self.assertRaisesRegex(ReadFailure, "^OAUTH_SCOPE_MISMATCH$"):
                    o.refresh_access(self.store, "google", live=True)
        self.store.save.assert_not_called()

    def test_malformed_token_response(self):
        for payload in (None, {}, reply(access_token="bad token"), reply(expires_in=True),
                        reply(expires_in=0), reply(token_type="Basic"),
                        reply(refresh_token=""), reply(error="synthetic")):
            with patch.object(o, "_exchange", return_value=payload):
                with self.assertRaisesRegex(ReadFailure, "^OAUTH_MALFORMED$"):
                    o.refresh_access(self.store, "google", live=True)
        self.store.save.assert_not_called()

    def test_http_and_network_failures_no_retry_or_fallback(self):
        for status in (302, 400, 401, 403, 429, 503):
            with self.subTest(status=status), patch.object(o, "build_opener") as opener:
                stream = response({"error": "synthetic-secret"})
                opener.return_value.open.side_effect = HTTPError(
                    "https://synthetic.invalid", status, "synthetic-secret", stream.headers, stream)
                code = "OAUTH_REAUTH_REQUIRED" if status in (400, 401, 403) else "OAUTH_OUTCOME_UNKNOWN"
                with self.assertRaisesRegex(ReadFailure, "^" + code + "$") as caught:
                    o.refresh_access(self.store, "google", live=True)
                self.assertIsNone(caught.exception.__context__)
                self.assertTrue(stream.closed)
                self.assertEqual(opener.return_value.open.call_count, 1)
        with patch.object(o, "build_opener") as opener:
            opener.return_value.open.side_effect = URLError("synthetic-secret")
            with self.assertRaisesRegex(ReadFailure, "^OAUTH_OUTCOME_UNKNOWN$"):
                o.refresh_access(self.store, "google", live=True)
            self.assertEqual(opener.return_value.open.call_count, 1)
        self.store.save.assert_not_called()
