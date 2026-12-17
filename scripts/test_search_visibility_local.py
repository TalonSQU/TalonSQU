import os
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import search_visibility_local as l
from search_visibility_api import ReadFailure
from search_visibility_store import _Store, StoreFailure

NOW = datetime(2026, 12, 17, tzinfo=timezone.utc)
END = "2026-12-14"


def creds(provider="google"):
    return {"provider": provider, "scope": l._SCOPES[provider], "client_id": "synthetic",
            "client_secret": "synthetic", "refresh_token": "synthetic"}


class MemoryStore:
    def __init__(self):
        self.data = {}
        self.events = []

    def load(self, provider, kind):
        return deepcopy(self.data.get((provider, kind)))

    def save(self, provider, kind, value):
        self.data[provider, kind] = deepcopy(value)
        self.events.append((provider, kind, value.get("state")))


class LocalTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore()

    def install(self):
        l.install_credential(self.store, "google", creds())

    def collect(self):
        return l.collect_local(self.store, "google", END, NOW, live=True)

    def test_import_guard_and_no_overwrite(self):
        self.install()
        self.assertEqual(self.store.events, [("google", "guard", "PENDING"),
                         ("google", "credentials", None), ("google", "guard", "READY")])
        with self.assertRaisesRegex(StoreFailure, "^EXISTING_CREDENTIALS$"):
            self.install()
        l.install_credential(self.store, "google", creds(), replace=True)

    def test_no_live_or_no_guard(self):
        with patch.object(l, "refresh_access") as refresh:
            with self.assertRaisesRegex(ReadFailure, "^LIVE_NOT_ENABLED$"):
                l.collect_local(self.store, "google", END, NOW)
            self.assertEqual(self.collect()["error"], "REFRESH_BLOCKED")
            refresh.assert_not_called()

    def test_success_and_order(self):
        self.install()
        def refresh(*args, **kwargs):
            self.assertEqual(self.store.load("google", "guard")["state"], "PENDING")
            return "synthetic-access"
        def collect(*args, **kwargs):
            self.assertEqual(self.store.load("google", "guard")["state"], "READY")
            return {"state": "OBSERVED", "error": None}
        with patch.object(l, "refresh_access", side_effect=refresh), \
             patch.object(l, "collect_provider", side_effect=collect):
            self.assertEqual(self.collect()["state"], "OBSERVED")
        self.assertEqual(self.store.events[-1], ("google", "report", "OBSERVED"))

    def test_uncertain_refresh_blocks_next_process(self):
        self.install()
        with patch.object(l, "refresh_access", side_effect=ReadFailure("OAUTH_OUTCOME_UNKNOWN")) as refresh:
            self.assertEqual(self.collect()["error"], "OAUTH_OUTCOME_UNKNOWN")
            self.assertEqual(self.collect()["error"], "REFRESH_BLOCKED")
            refresh.assert_called_once()
        self.assertEqual(self.store.load("google", "guard")["state"], "PENDING")

    def test_crash_leaves_pending(self):
        self.install()
        with patch.object(l, "refresh_access", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.collect()
        with patch.object(l, "refresh_access") as refresh:
            self.assertEqual(self.collect()["error"], "REFRESH_BLOCKED")
            refresh.assert_not_called()

    def test_auth_failure_blocks_next_read(self):
        self.install()
        with patch.object(l, "refresh_access", return_value="synthetic") as refresh, \
             patch.object(l, "collect_provider", return_value={"error": "AUTH_REJECTED", "state": "UNAVAILABLE"}):
            self.collect()
            # Supply a valid prior fixture for the next run.
            self.store.data.pop(("google", "report"))
            self.assertEqual(self.collect()["error"], "REFRESH_BLOCKED")
            refresh.assert_called_once()
        self.assertEqual(self.store.load("google", "guard")["state"], "BLOCKED")

    def test_bing_gate_and_invalid_period(self):
        l.install_credential(self.store, "bing", creds("bing"))
        with patch.object(l, "refresh_access") as refresh:
            self.assertEqual(l.collect_local(self.store, "bing", END, NOW, live=True)["error"],
                             "BING_REFRESH_NOT_ENABLED")
            with self.assertRaises(l.InvalidObservation):
                l.collect_local(self.store, "bing", NOW.date().isoformat(), NOW, live=True)
            refresh.assert_not_called()
        self.assertEqual(self.store.load("bing", "guard")["state"], "READY")

    def test_previous_retained_on_refresh_failure(self):
        self.install()
        old = l._failure("google", END, NOW, None, "READ_FAILED")
        old["state"] = "OBSERVED"
        old["last_success"] = {"collected_at": NOW.isoformat(), "windows": old["requested_windows"]}
        self.store.save("google", "report", old)
        with patch.object(l, "refresh_access", side_effect=ReadFailure("OAUTH_REAUTH_REQUIRED")):
            out = self.collect()
        self.assertEqual(out["last_success"], old["last_success"])
        self.assertEqual(out["state"], "STALE")

    @unittest.skipUnless(os.name == "nt", "Windows lock required")
    def test_native_lock_and_encrypted_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "credentials").mkdir()
            (root / "reports").mkdir()
            store = _Store(root)
            with l._lock(store):
                l.install_credential(store, "google", creds())
                self.assertEqual(store.load("google", "guard")["state"], "READY")
                with self.assertRaisesRegex(StoreFailure, "^RUN_LOCKED$"):
                    with l._lock(store):
                        self.fail("parallel lock succeeded")
            with l._lock(store):
                self.assertEqual(store.load("google", "guard")["state"], "READY")
                self.assertNotIn(b"READY", (root / "credentials/google.refresh.dpapi").read_bytes())
