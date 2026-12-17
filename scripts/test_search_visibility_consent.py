import threading
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit, urlencode
from urllib.request import build_opener, ProxyHandler

import search_visibility_consent as c
from search_visibility_api import ReadFailure
from search_visibility import GOOGLE_SITE
from search_visibility_store import _SCOPES
import search_visibility_local as l
from test_search_visibility_local import MemoryStore, creds


class ConsentTests(unittest.TestCase):
    def test_pkce_vector_and_url(self):
        verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
        self.assertEqual(c._challenge(verifier), "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM")
        url = urlsplit(c._authorization_url("synthetic", "http://127.0.0.1:1234/", "state", verifier))
        q = parse_qs(url.query)
        self.assertEqual((url.scheme, url.netloc, url.path), ("https", "accounts.google.com", "/o/oauth2/v2/auth"))
        self.assertEqual(q["scope"], [_SCOPES["google"]])
        self.assertEqual(q["code_challenge_method"], ["S256"])
        self.assertEqual(q["access_type"], ["offline"])
        self.assertNotIn(verifier, url.query)

    def test_callback_rejections(self):
        for target in ("/?code=x", "/?code=x&state=no", "/?code=x&state=s&state=s",
                       "/wrong?code=x&state=s", "http://other/?code=x&state=s",
                       "/?code=x&error=denied&state=s", "/?code=%0A&state=s"):
            self.assertIsNone(c._callback(target, "h", "h", "s"))
        self.assertIsNone(c._callback("/?code=x&state=s", "other", "h", "s"))
        self.assertEqual(c._callback("/?code=x&state=s", "h", "h", "s"), ("CODE", "x"))
        self.assertEqual(c._callback("/?error=denied&state=s", "h", "h", "s"), ("DENIED", None))

    def test_loopback_real_socket_no_external_network(self):
        # Actual callback over localhost; simulated browser sends no real credential.
        workers = []
        observed = []
        def browser(url):
            q = parse_qs(urlsplit(url).query)
            def callback():
                opener = build_opener(ProxyHandler({}))
                with opener.open(q["redirect_uri"][0] + "?" + urlencode({
                        "state": q["state"][0], "code": "synthetic-code"}), timeout=3) as response:
                    observed.append((response.read(), response.headers["Cache-Control"]))
            t = threading.Thread(target=callback)
            workers.append(t)
            t.start()
            return True
        with patch.object(c.webbrowser, "open", side_effect=browser):
            code, uri = c._browser_code("client", "state", "verifier")
        for t in workers:
            t.join(4)
        self.assertEqual(code, "synthetic-code")
        self.assertEqual(urlsplit(uri).hostname, "127.0.0.1")
        self.assertEqual(observed, [(b"Authorization response received. Return to the application.", "no-store")])

    def test_browser_refusal(self):
        with patch.object(c.webbrowser, "open", return_value=False):
            with self.assertRaisesRegex(ReadFailure, "^CONSENT_BROWSER_FAILED$"):
                c._browser_code("client", "state", "verifier")

    def test_single_exchange_and_property(self):
        payload = {"access_token": "synthetic", "refresh_token": "new-refresh",
                   "token_type": "Bearer", "expires_in": 3600, "scope": _SCOPES["google"]}
        with patch.object(c, "_browser_code", return_value=("code", "http://127.0.0.1:1234/")), \
             patch.object(c, "_post_form", return_value=payload) as post, \
             patch.object(c, "_read", return_value={"siteUrl": GOOGLE_SITE, "permissionLevel": "siteOwner"}) as read:
            result = c.authorize_google("client", "secret")
        self.assertEqual(result["refresh_token"], "new-refresh")
        self.assertNotIn("access_token", result)
        self.assertEqual(post.call_count, 1)
        self.assertEqual(post.call_args.args[1]["grant_type"], "authorization_code")
        self.assertIn("code_verifier", post.call_args.args[1])
        read.assert_called_once()

    def test_missing_refresh_or_scope_rejected_before_property(self):
        with patch.object(c, "_browser_code", return_value=("code", "redirect")), \
             patch.object(c, "_read") as read:
            for payload, expected in (({}, "CONSENT_REFRESH_MISSING"),
                                      ({"refresh_token": "r"}, "OAUTH_SCOPE_MISMATCH"),
                                      ({"refresh_token": "r", "scope": "write"}, "OAUTH_SCOPE_MISMATCH")):
                with patch.object(c, "_post_form", return_value=payload):
                    with self.assertRaisesRegex(ReadFailure, "^" + expected + "$"):
                        c.authorize_google("client", "secret")
            read.assert_not_called()

    def test_replacement_guard_and_failed_consent(self):
        store = MemoryStore()
        l.install_credential(store, "google", creds())
        with patch.object(l, "authorize_google", side_effect=ReadFailure("CONSENT_DENIED")) as auth:
            with self.assertRaisesRegex(l.StoreFailure, "^EXISTING_CREDENTIALS$"):
                l.authorize_local_google(store, "client", "secret")
            auth.assert_not_called()
            with self.assertRaisesRegex(ReadFailure, "^CONSENT_DENIED$"):
                l.authorize_local_google(store, "client", "secret", replace=True)
        self.assertEqual(store.load("google", "guard")["state"], "PENDING")
        self.assertEqual(store.load("google", "credentials"), creds())

    def test_success_installs_only_after_consent(self):
        store = MemoryStore()
        def authorize(*args):
            self.assertEqual(store.load("google", "guard")["state"], "PENDING")
            return creds()
        with patch.object(l, "authorize_google", side_effect=authorize):
            l.authorize_local_google(store, "client", "secret")
        self.assertEqual(store.load("google", "guard")["state"], "READY")
        self.assertEqual(store.load("google", "credentials"), creds())
