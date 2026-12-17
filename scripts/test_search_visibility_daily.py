import unittest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch

import search_visibility_local as l
from test_search_visibility_local import MemoryStore, creds

NOW = datetime(2026, 12, 17, tzinfo=timezone.utc)
END = "2026-12-13"


class DailyTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore()
        l.install_credential(self.store, "google", creds())

    def test_daily_date(self):
        self.assertEqual(l.daily_end(NOW), END)
        self.assertEqual(l.daily_end(datetime(2027, 1, 2, tzinfo=timezone.utc)), "2026-12-29")
        self.assertEqual(l.daily_end(datetime(2026, 12, 17, 1, tzinfo=timezone(timedelta(hours=3)))), "2026-12-12")

    def test_registration_gate(self):
        with self.assertRaisesRegex(l.StoreFailure, "^SCHEDULE_NOT_READY$"):
            l.schedule_ready(self.store, "google", NOW)
        record = l._failure("google", END, NOW, None, "READ_FAILED")
        record.update(state="OBSERVED", error=None,
                      last_success={"collected_at": NOW.isoformat(), "windows": record["requested_windows"]})
        self.store.save("google", "report", record)
        self.assertTrue(l.schedule_ready(self.store, "google", NOW))
        with self.assertRaisesRegex(l.StoreFailure, "^SCHEDULE_NOT_READY$"):
            l.schedule_ready(self.store, "google", NOW + timedelta(hours=37))
        l._mark(self.store, "google", "PENDING")
        with self.assertRaisesRegex(l.StoreFailure, "^SCHEDULE_NOT_READY$"):
            l.schedule_ready(self.store, "google", NOW)

    def test_retry_5xx_uses_same_token(self):
        with patch.object(l, "refresh_access", return_value="synthetic") as refresh, \
             patch.object(l, "collect_provider", side_effect=[
                 {"state": "UNAVAILABLE", "error": "SERVER_ERROR", "retry_eligible": True},
                 {"state": "OBSERVED", "error": None}]) as read, \
             patch.object(l.time, "sleep") as pause:
            out = l.collect_local(self.store, "google", END, NOW, live=True, retry_transient=True)
        self.assertEqual(out["read_attempts"], 2)
        refresh.assert_called_once()
        self.assertEqual(read.call_count, 2)
        self.assertEqual(read.call_args_list[0], read.call_args_list[1])
        pause.assert_called_once_with(2)

    def test_no_retry_rate_limit_or_auth(self):
        for error in ("RATE_LIMITED", "AUTH_REJECTED", "FORBIDDEN"):
            l._mark(self.store, "google", "READY")
            self.store.data.pop(("google", "report"), None)
            with patch.object(l, "refresh_access", return_value="synthetic") as refresh, \
                 patch.object(l, "collect_provider", return_value={"state": "UNAVAILABLE", "error": error, "retry_eligible": True}) as read, \
                 patch.object(l.time, "sleep") as pause:
                out = l.collect_local(self.store, "google", END, NOW, live=True, retry_transient=True)
            self.assertEqual(out["read_attempts"], 1)
            refresh.assert_called_once()
            read.assert_called_once()
            pause.assert_not_called()

    def test_no_second_oauth_attempt(self):
        with patch.object(l, "refresh_access", side_effect=l.ReadFailure("OAUTH_OUTCOME_UNKNOWN")) as refresh, \
             patch.object(l, "collect_provider") as read:
            out = l.collect_local(self.store, "google", END, NOW, live=True, retry_transient=True)
        self.assertEqual(out["error"], "OAUTH_OUTCOME_UNKNOWN")
        refresh.assert_called_once()
        read.assert_not_called()
        self.assertEqual(self.store.load("google", "guard")["state"], "PENDING")
