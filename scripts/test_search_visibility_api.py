from http.client import IncompleteRead
import io
import json
import unittest
from datetime import datetime, timezone
from email.message import Message
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

import search_visibility_api as api
from search_visibility import BING_SITE, GOOGLE_SITE, PAGES, InvalidObservation

START, END = "2026-12-01", "2026-12-02"
NOW = datetime(2026, 12, 10, tzinfo=timezone.utc)
TOKEN = "synthetic-token"
GOOGLE = {"siteUrl": GOOGLE_SITE, "permissionLevel": "siteFullUser"}
BING = {"d": [{"Url": BING_SITE, "IsVerified": True}]}


def response(payload=None, *, raw=None, mime="application/json", status=200):
    obj = io.BytesIO(json.dumps(payload).encode() if raw is None else raw)
    obj.headers = Message()
    obj.headers["Content-Type"] = mime
    obj.status = status
    return obj


class ApiTests(unittest.TestCase):
    def test_owner_proxy_handlers(self):
        with patch.object(api, "_local_proxy_port", return_value=12345), patch.object(api, "proxy_bypass", return_value=False):
            with patch.object(api, "build_opener") as opener:
                opener.return_value.open.return_value = response(GOOGLE)
                api._read("google", api._GOOGLE, TOKEN)
                self.assertEqual(opener.call_args.args[1].proxies, {"https": "http://127.0.0.1:12345"})
        with patch.object(api, "_local_proxy_port", return_value=12345), patch.object(api, "proxy_bypass", return_value=True):
            with patch.object(api, "build_opener") as opener:
                with self.assertRaisesRegex(api.ReadFailure, "^PROXY_BYPASS_CONFLICT$"):
                    api._read("google", api._GOOGLE, TOKEN)
                opener.assert_not_called()

    def test_explicit_live_and_token(self):
        for call in (api.read_google, api.read_bing):
            with patch.object(api, "build_opener") as opener:
                with self.assertRaisesRegex(api.ReadFailure, "^LIVE_NOT_ENABLED$"):
                    call(TOKEN, START, END, NOW)
                for token in ("", None, "secret\r\nInjected: x", "token space"):
                    with self.assertRaisesRegex(api.ReadFailure, "^INVALID_ACCESS_TOKEN$"):
                        call(token, START, END, NOW, live=True)
                opener.assert_not_called()

    def test_invalid_period_before_transport(self):
        with patch.object(api, "build_opener") as opener:
            for call in (api.read_google, api.read_bing):
                with self.assertRaises(InvalidObservation):
                    call(TOKEN, END, START, NOW, live=True)
            opener.assert_not_called()

    def test_google_exact_property(self):
        for level in ("siteOwner", "siteFullUser", "siteRestrictedUser"):
            self.assertIsNone(api.google_property({**GOOGLE, "permissionLevel": level}))
        for site in ("https://talonsqu.github.io/", GOOGLE_SITE[:-1], None):
            with self.assertRaisesRegex(api.ReadFailure, "^WRONG_SITE$"):
                api.google_property({**GOOGLE, "siteUrl": site})
        for level in ("siteUnverifiedUser", "unknown", None):
            with self.assertRaisesRegex(api.ReadFailure, "^PROPERTY_NOT_VERIFIED$"):
                api.google_property({**GOOGLE, "permissionLevel": level})

    def test_bing_exact_property_and_no_retention(self):
        self.assertIsNone(api.bing_property({"d": [
            {"Url": "https://other.invalid", "AuthenticationCode": "synthetic"},
            *BING["d"]]}))
        for rows in ([], BING["d"] * 2, [{"Url": BING_SITE + "/", "IsVerified": True}]):
            with self.assertRaisesRegex(api.ReadFailure, "^WRONG_OR_AMBIGUOUS_SITE$"):
                api.bing_property({"d": rows})
        for verified in (False, 1, "true", None):
            with self.assertRaisesRegex(api.ReadFailure, "^PROPERTY_NOT_VERIFIED$"):
                api.bing_property({"d": [{"Url": BING_SITE, "IsVerified": verified}]})

    def test_malformed_property(self):
        for payload in (None, {"error": "synthetic"}, {"ErrorCode": 18}, {"d": None}):
            with self.assertRaises(api.ReadFailure):
                api.bing_property(payload)
        with self.assertRaises(api.ReadFailure):
            api.google_property({"error": {"message": "synthetic"}})

    def test_google_property_failure_stops(self):
        with patch.object(api, "_read", return_value={"siteUrl": "wrong"}) as read:
            with self.assertRaisesRegex(api.ReadFailure, "^WRONG_SITE$"):
                api.read_google(TOKEN, START, END, NOW, live=True)
            self.assertEqual(read.call_count, 1)

    def test_bing_property_failure_stops(self):
        with patch.object(api, "_read", return_value={"d": []}) as read:
            with self.assertRaises(api.ReadFailure):
                api.read_bing(TOKEN, START, END, NOW, live=True)
            self.assertEqual(read.call_count, 1)

    def test_google_fixed_transport(self):
        with patch.object(api, "build_opener") as opener:
            send = opener.return_value.open
            send.side_effect = [response(GOOGLE),
                                response({"responseAggregationType": "byProperty"}),
                                response({"responseAggregationType": "byPage"}),
                                response({"responseAggregationType": "byPage"})]
            out = api.read_google(TOKEN, START, END, NOW, live=True)
            self.assertEqual([x["page"] for x in out], [None, *PAGES])
            calls = send.call_args_list
            self.assertEqual(len(calls), 4)
            for n, call in enumerate(calls):
                req = call.args[0]
                self.assertEqual(call.kwargs, {"timeout": 15})
                self.assertEqual(req.get_header("Authorization"), "Bearer " + TOKEN)
                self.assertEqual(urlsplit(req.full_url).netloc, "www.googleapis.com")
                self.assertNotIn(TOKEN, req.full_url)
                self.assertEqual(req.get_method(), "GET" if n == 0 else "POST")
                if n:
                    self.assertTrue(req.full_url.endswith("/searchAnalytics/query"))
                    self.assertEqual(json.loads(req.data)["dataState"], "final")
            self.assertEqual(calls[0].args[0].full_url, api._GOOGLE)
            self.assertIsInstance(opener.call_args.args[0], api.NoRedirect)

    def test_bing_fixed_transport(self):
        with patch.object(api, "build_opener") as opener:
            send = opener.return_value.open
            send.side_effect = [response(BING), response({"d": []})]
            self.assertEqual(api.read_bing(TOKEN, START, END, NOW, live=True)["status"], "EMPTY")
            requests = [c.args[0] for c in send.call_args_list]
            self.assertEqual(len(requests), 2)
            for req in requests:
                self.assertEqual(req.get_method(), "GET")
                self.assertEqual(urlsplit(req.full_url).netloc, "www.bing.com")
                self.assertEqual(req.get_header("Authorization"), "Bearer " + TOKEN)
                self.assertNotIn(TOKEN, req.full_url)
            self.assertTrue(requests[0].full_url.endswith("GetUserSites"))
            self.assertEqual(parse_qs(urlsplit(requests[1].full_url).query),
                             {"siteUrl": [BING_SITE]})

    def test_redirect_handler_refuses(self):
        self.assertIsNone(api.NoRedirect().redirect_request(
            None, None, 302, "", {}, "https://other.invalid"))

    def test_http_errors_no_retry_or_secret(self):
        for status, expected, eligible in (
            (302, "REDIRECT_REJECTED", False), (401, "AUTH_REJECTED", False),
            (403, "FORBIDDEN", False), (429, "RATE_LIMITED", True),
            (503, "SERVER_ERROR", True),
        ):
            with self.subTest(status=status), patch.object(api, "build_opener") as opener:
                stream = response({"message": "synthetic-secret"})
                opener.return_value.open.side_effect = HTTPError(
                    "https://example.invalid", status, "synthetic-secret", stream.headers, stream)
                with self.assertRaisesRegex(api.ReadFailure, "^" + expected + "$") as caught:
                    api.read_google(TOKEN, START, END, NOW, live=True)
                self.assertIsNone(caught.exception.__context__)
                self.assertEqual(caught.exception.eligible, eligible)
                self.assertTrue(stream.closed)
                self.assertEqual(opener.return_value.open.call_count, 1)

    def test_bing_invalid_token_fault(self):
        with patch.object(api, "build_opener") as opener:
            stream = response({"ErrorCode": 18, "Message": "synthetic-secret"})
            opener.return_value.open.side_effect = HTTPError(
                "https://example.invalid", 400, "", stream.headers, stream)
            with self.assertRaisesRegex(api.ReadFailure, "^AUTH_REJECTED$"):
                api.read_bing(TOKEN, START, END, NOW, live=True)
            self.assertTrue(stream.closed)

    def test_invalid_json_and_size(self):
        for raw, mime, code in (
            (b"{}", "text/html", "UNEXPECTED_CONTENT_TYPE"),
            (b"{}", "application/xml", "UNEXPECTED_CONTENT_TYPE"),
            (b"x" * (api._MAX_BYTES + 1), "application/json", "RESPONSE_TOO_LARGE"),
            (b'{"x":1,"x":2}', "application/json", "MALFORMED_JSON"),
            (b'{"x":NaN}', "application/json", "MALFORMED_JSON"),
            (b"\xff", "application/json", "MALFORMED_JSON"),
            (b"[]", "application/json", "MALFORMED_JSON"),
        ):
            with self.subTest(code=code), patch.object(api, "build_opener") as opener:
                stream = response(raw=raw, mime=mime)
                opener.return_value.open.return_value = stream
                with self.assertRaisesRegex(api.ReadFailure, "^" + code + "$"):
                    api.read_google(TOKEN, START, END, NOW, live=True)
                self.assertTrue(stream.closed)

    def test_network_failure_does_not_expose_raw_exception(self):
        with patch.object(api, "build_opener") as opener:
            opener.return_value.open.side_effect = URLError("synthetic-secret")
            with self.assertRaisesRegex(api.ReadFailure, "^TRANSPORT_FAILED$") as caught:
                api.read_bing(TOKEN, START, END, NOW, live=True)
            self.assertIsNone(caught.exception.__context__)
            self.assertEqual(opener.return_value.open.call_count, 1)

    def test_incomplete_response_sanitized(self):
        with patch.object(api, "build_opener") as opener:
            stream = response(GOOGLE)
            with patch.object(stream, "read", side_effect=IncompleteRead(b"synthetic-secret", 99)):
                opener.return_value.open.return_value = stream
                with self.assertRaisesRegex(api.ReadFailure, "^TRANSPORT_FAILED$") as caught:
                    api.read_google(TOKEN, START, END, NOW, live=True)
                self.assertIsNone(caught.exception.__context__)
            self.assertTrue(stream.closed)
