import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import search_visibility_store as s
from search_visibility import GOOGLE_SITE


def credentials():
    return {"provider": "google", "scope": s._SCOPES["google"],
            "client_id": "synthetic-client", "client_secret": "",
            "refresh_token": "synthetic-refresh"}


def report():
    return {"schema": 1, "provider": "google", "site": GOOGLE_SITE,
            "state": "UNAVAILABLE", "last_success": None}


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        for folder in ("credentials", "reports"):
            (self.root / folder).mkdir()
        self.store = s._Store(self.root)

    def test_explicit_enable(self):
        with self.assertRaisesRegex(s.StoreFailure, "^STORE_NOT_ENABLED$"):
            s.open_store()

    def test_no_plaintext_and_separate_entropy(self):
        with patch.object(s, "_dpapi", side_effect=[b"opaque-one", b"opaque-two",
                         b'{"client_id":"synthetic-client","client_secret":"","provider":"google","refresh_token":"synthetic-refresh","scope":"https://www.googleapis.com/auth/webmasters.readonly"}']) as crypto:
            self.store.save("google", "credentials", credentials())
            self.store.save("google", "report", report())
            self.assertEqual(self.store.load("google", "credentials"), credentials())
        self.assertEqual((self.root / "credentials/google.dpapi").read_bytes(), b"opaque-one")
        self.assertEqual((self.root / "reports/google.dpapi").read_bytes(), b"opaque-two")
        self.assertNotEqual(crypto.call_args_list[0].args[1], crypto.call_args_list[1].args[1])
        self.assertEqual(crypto.call_args_list[0].args[1], crypto.call_args_list[2].args[1])

    def test_missing_is_none(self):
        with patch.object(s, "_dpapi") as crypto:
            self.assertIsNone(self.store.load("bing", "report"))
            crypto.assert_not_called()

    def test_invalid_scope_and_cross_provider(self):
        with patch.object(s, "_dpapi") as crypto:
            for item in ({**credentials(), "scope": "write"}, {**credentials(), "refresh_token": ""},
                         {**credentials(), "access_token": "synthetic"}, {**credentials(), "client_id": "bad\n"}):
                with self.assertRaises(s.StoreFailure):
                    self.store.save("google", "credentials", item)
            with self.assertRaises(s.StoreFailure):
                self.store.save("bing", "report", report())
            with self.assertRaises(s.StoreFailure):
                self.store.load("../other", "report")
            crypto.assert_not_called()

    def test_git_ancestor_rejected(self):
        (self.root / ".git").mkdir()
        with self.assertRaisesRegex(s.StoreFailure, "^STORE_INSIDE_GIT$"):
            self.store.load("google", "report")

    def test_hardlink_rejected(self):
        source = self.root / "outside"
        source.write_bytes(b"synthetic")
        os.link(source, self.root / "reports/google.dpapi")
        with self.assertRaisesRegex(s.StoreFailure, "^UNSAFE_STORE_PATH$"):
            self.store.load("google", "report")

    def test_size_bound(self):
        (self.root / "reports/google.dpapi").write_bytes(b"x" * (s._MAX_CIPHER + 1))
        with patch.object(s, "_dpapi") as crypto:
            with self.assertRaisesRegex(s.StoreFailure, "^INVALID_STORE_SIZE$"):
                self.store.load("google", "report")
            crypto.assert_not_called()

    def test_replace_failure_preserves_previous(self):
        path = self.root / "reports/google.dpapi"
        path.write_bytes(b"previous")
        with patch.object(s, "_dpapi", return_value=b"replacement"), \
             patch.object(s.os, "replace", side_effect=OSError("private path")):
            with self.assertRaisesRegex(s.StoreFailure, "^STORE_IO_FAILED$"):
                self.store.save("google", "report", report())
        self.assertEqual(path.read_bytes(), b"previous")
        self.assertEqual(list(path.parent.iterdir()), [path])

    def test_invalid_decrypted_record(self):
        (self.root / "reports/google.dpapi").write_bytes(b"opaque")
        for raw in (b'{"schema":1,"schema":1}', b'{"x":NaN}', b"[]", b"{}"):
            with patch.object(s, "_dpapi", return_value=raw):
                with self.assertRaisesRegex(s.StoreFailure, "^INVALID_STORE_RECORD$"):
                    self.store.load("google", "report")

    @unittest.skipUnless(os.name == "nt", "Windows DPAPI required")
    def test_native_roundtrip_and_tamper(self):
        self.store.save("google", "credentials", credentials())
        self.store.save("google", "report", report())
        self.assertEqual(self.store.load("google", "credentials"), credentials())
        self.assertEqual(self.store.load("google", "report"), report())
        path = self.root / "reports/google.dpapi"
        data = path.read_bytes()
        self.assertNotIn(b"UNAVAILABLE", data)
        path.write_bytes((self.root / "credentials/google.dpapi").read_bytes())
        with self.assertRaisesRegex(s.StoreFailure, "^DPAPI_FAILED$"):
            self.store.load("google", "report")
        path.write_bytes(data[:len(data)//2])
        with self.assertRaisesRegex(s.StoreFailure, "^DPAPI_FAILED$"):
            self.store.load("google", "report")
