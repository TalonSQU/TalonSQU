import unittest
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import search_visibility_report as report
from search_visibility import GOOGLE_SITE, BING_SITE, InvalidObservation
from search_visibility_api import ReadFailure

NOW = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)
END = "2026-12-14"
TOKENS = {"google": "synthetic-google", "bing": "synthetic-bing"}
ENDS = {"google": END, "bing": "2026-12-13"}


def prior(provider="google"):
    site = GOOGLE_SITE if provider == "google" else BING_SITE
    return {"schema": 1, "provider": provider, "site": site,
            "state": "OBSERVED", "last_success": {
                "collected_at": (NOW - timedelta(days=1)).isoformat(),
                "windows": {"7": {"start": "2026-12-07", "end": "2026-12-13"}},
                "traffic": {"7": {"status": "OBSERVED"}},
                "status": {"provider": provider}}}


class ReportTests(unittest.TestCase):
    def test_explicit_live(self):
        with patch.object(report, "read_google") as read:
            with self.assertRaisesRegex(ReadFailure, "^LIVE_NOT_ENABLED$"):
                report.collect_provider("google", TOKENS["google"], END, NOW)
            with self.assertRaisesRegex(ReadFailure, "^LIVE_NOT_ENABLED$"):
                report.collect_reports(TOKENS, ENDS, NOW)
            read.assert_not_called()

    def test_two_windows_and_status(self):
        with patch.object(report, "read_google", side_effect=[[], [{"status": "EMPTY"}]]) as read, \
             patch.object(report, "read_google_status", return_value={"provider": "google"}) as status:
            out = report.collect_provider("google", TOKENS["google"], END, NOW, live=True)
            self.assertEqual(out["state"], "OBSERVED")
            self.assertEqual(out["provider_freshness"], "NOT_VERIFIED")
            self.assertEqual(out["age_seconds"], 0)
            self.assertEqual(out["requested_windows"], {
                "7": {"start": "2026-12-08", "end": END},
                "28": {"start": "2026-11-17", "end": END}})
            self.assertEqual(read.call_args_list[0].args, (TOKENS["google"], "2026-12-08", END, NOW))
            self.assertEqual(read.call_args_list[1].args, (TOKENS["google"], "2026-11-17", END, NOW))
            status.assert_called_once_with(TOKENS["google"], NOW, live=True)
            self.assertNotIn(TOKENS["google"], repr(out))

    def test_failure_retains_original_period_and_time(self):
        old = prior()
        before = deepcopy(old)
        with patch.object(report, "read_google", side_effect=ReadFailure("AUTH_REJECTED")) as read, \
             patch.object(report, "read_google_status") as status:
            out = report.collect_provider("google", TOKENS["google"], END, NOW, previous=old, live=True)
        self.assertEqual(out["state"], "STALE")
        self.assertEqual(out["error"], "AUTH_REJECTED")
        self.assertEqual(out["age_seconds"], 86400)
        self.assertEqual(out["last_success"], old["last_success"])
        self.assertNotEqual(out["requested_windows"], out["last_success"]["windows"])
        self.assertEqual(old, before)
        self.assertIsNot(out["last_success"], old["last_success"])
        read.assert_called_once()
        status.assert_not_called()

    def test_late_failure_keeps_whole_previous(self):
        old = prior()
        with patch.object(report, "read_google", return_value=[{"status": "EMPTY"}]), \
             patch.object(report, "read_google_status", side_effect=ReadFailure("SERVER_ERROR", True)):
            out = report.collect_provider("google", TOKENS["google"], END, NOW, previous=old, live=True)
        self.assertEqual(out["last_success"], old["last_success"])
        self.assertTrue(out["retry_eligible"])

    def test_no_previous_unavailable_and_sanitized(self):
        with patch.object(report, "read_bing", side_effect=ReadFailure("synthetic-secret", True)):
            out = report.collect_provider("bing", TOKENS["bing"], END, NOW, live=True)
        self.assertEqual(out["state"], "UNAVAILABLE")
        self.assertIsNone(out["last_success"])
        self.assertIsNone(out["age_seconds"])
        self.assertEqual(out["error"], "READ_FAILED")
        self.assertFalse(out["retry_eligible"])
        self.assertNotIn("synthetic-secret", repr(out))

    def test_invalid_observation_sanitized(self):
        with patch.object(report, "read_google", side_effect=InvalidObservation("synthetic-secret")):
            out = report.collect_provider("google", TOKENS["google"], END, NOW, live=True)
        self.assertEqual(out["error"], "INVALID_OBSERVATION")
        self.assertNotIn("synthetic-secret", repr(out))

    def test_independent_providers_and_end_dates(self):
        with patch.object(report, "read_google", side_effect=ReadFailure("FORBIDDEN")), \
             patch.object(report, "read_bing", return_value={"status": "PARTIAL"}) as bing, \
             patch.object(report, "read_bing_status", return_value={"provider": "bing"}):
            out = report.collect_reports(TOKENS, ENDS, NOW, previous={"google": prior()}, live=True)
        self.assertEqual(set(out), {"google", "bing"})
        self.assertEqual(out["google"]["state"], "STALE")
        self.assertEqual(out["bing"]["state"], "OBSERVED")
        self.assertEqual(out["bing"]["last_success"]["traffic"]["7"]["status"], "PARTIAL")
        self.assertEqual(bing.call_args_list[0].args[2], ENDS["bing"])

    def test_success_replaces_stale(self):
        old = prior()
        old["state"] = "STALE"
        with patch.object(report, "read_google", return_value=[]), \
             patch.object(report, "read_google_status", return_value={}):
            out = report.collect_provider("google", TOKENS["google"], END, NOW, previous=old, live=True)
        self.assertEqual(out["state"], "OBSERVED")
        self.assertEqual(out["last_success"]["collected_at"], NOW.isoformat())
        self.assertIsNone(out["error"])

    def test_age_threshold_and_failure(self):
        old = prior()
        self.assertEqual(report.report_state(old, NOW), {"state": "OBSERVED", "age_seconds": 86400})
        self.assertEqual(report.report_state(old, NOW + timedelta(hours=12)),
                         {"state": "STALE", "age_seconds": 129600})
        old["state"] = "STALE"
        self.assertEqual(report.report_state(old, NOW)["state"], "STALE")
        old["last_success"] = None
        self.assertEqual(report.report_state(old, NOW), {"state": "UNAVAILABLE", "age_seconds": None})

    def test_reject_wrong_prior_future_and_invalid_period_before_network(self):
        bad = prior()
        bad["last_success"]["collected_at"] = (NOW + timedelta(seconds=1)).isoformat()
        with patch.object(report, "read_google") as read:
            for old in (prior("bing"), bad):
                with self.assertRaisesRegex(InvalidObservation, "^INVALID_PREVIOUS_REPORT$"):
                    report.collect_provider("google", TOKENS["google"], END, NOW, previous=old, live=True)
            for end in ("2026-12-18", "invalid", "0001-01-01"):
                with self.assertRaises(InvalidObservation):
                    report.collect_provider("google", TOKENS["google"], end, NOW, live=True)
            with self.assertRaises(InvalidObservation):
                report.collect_reports(TOKENS, {"google": END, "bing": "invalid"}, NOW, live=True)
            read.assert_not_called()

    def test_missing_token_independent(self):
        with patch.object(report, "read_bing", return_value={"status": "EMPTY"}), \
             patch.object(report, "read_bing_status", return_value={}):
            out = report.collect_reports({"bing": TOKENS["bing"]}, ENDS, NOW, live=True)
        self.assertEqual(out["google"]["error"], "INVALID_ACCESS_TOKEN")
        self.assertEqual(out["bing"]["state"], "OBSERVED")
