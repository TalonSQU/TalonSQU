import unittest
from datetime import datetime, timezone

from search_visibility import (
    BING_SITE, GOOGLE_SITE, PAGES, InvalidObservation, bing_observation,
    classify_http, google_observation, google_query,
)

START, END = "2026-12-01", "2026-12-02"
NOW = datetime(2026, 12, 10, tzinfo=timezone.utc)


def google_payload(**row):
    return {"responseAggregationType": "byProperty",
            "rows": [{"clicks": 2, "impressions": 10, "position": 3.5, **row}]}


def bing_row(day, *, offset=-8, clicks=2, impressions=10):
    # Synthetic timestamps at local midnight; no real provider data.
    stamp = datetime(2026, 12, day, -offset, tzinfo=timezone.utc)
    return {"Date": f"/Date({int(stamp.timestamp()*1000)}{offset:+03d}00)/",
            "Clicks": clicks, "Impressions": impressions}


class SearchVisibilityTests(unittest.TestCase):
    def google(self, payload, page=None, site=GOOGLE_SITE):
        return google_observation(site, START, END, NOW, payload, page)

    def bing(self, rows, site=BING_SITE):
        return bing_observation(site, START, END, NOW, {"d": rows})

    def test_google_query_exact_scope(self):
        body = google_query(GOOGLE_SITE, START, END)
        self.assertEqual(body["aggregationType"], "byProperty")
        self.assertEqual((body["type"], body["scope"], body["dataState"]),
                         ("web", "overall", "final"))
        self.assertEqual(body["dimensions"], [])
        self.assertNotIn("dimensionFilterGroups", body)

    def test_google_page_query(self):
        body = google_query(GOOGLE_SITE, START, END, PAGES[1])
        self.assertEqual(body["aggregationType"], "auto")
        self.assertEqual(body["dimensionFilterGroups"][0]["filters"],
                         [{"dimension": "page", "operator": "equals",
                           "expression": PAGES[1]}])

    def test_exact_site_and_page_rejection(self):
        for site in (GOOGLE_SITE[:-1], "https://talonsqu.github.io/",
                     GOOGLE_SITE + "?token=private"):
            with self.subTest(site=site), self.assertRaisesRegex(
                    InvalidObservation, "^WRONG_SITE$"):
                google_query(site, START, END)
        with self.assertRaisesRegex(InvalidObservation, "^WRONG_PAGE$"):
            google_query(GOOGLE_SITE, START, END, GOOGLE_SITE + "extra")
        with self.assertRaisesRegex(InvalidObservation, "^WRONG_SITE$"):
            self.bing([], BING_SITE + "/")

    def test_period_validation(self):
        for start, end in (("20261201", END), ("2026-02-30", END),
                           (END, START), (START, "2026-12-29")):
            with self.subTest(start=start, end=end), self.assertRaisesRegex(
                    InvalidObservation, "^INVALID_PERIOD$"):
                google_query(GOOGLE_SITE, start, end)

    def test_google_success(self):
        out = self.google(google_payload(ctr=0.1, secret="not reported"))
        self.assertEqual(out["status"], "OBSERVED")
        self.assertEqual(out["metrics"], {"clicks": 2, "impressions": 10,
                                          "ctr": 0.2, "position": 3.5})
        self.assertEqual(out["freshness"], "NOT_VERIFIED")
        self.assertNotIn("not reported", repr(out))

    def test_google_empty_is_not_zero(self):
        for payload in ({"responseAggregationType": "byProperty"},
                        {"responseAggregationType": "byProperty", "rows": []}):
            out = self.google(payload)
            self.assertEqual(out["status"], "EMPTY")
            self.assertIsNone(out["metrics"])

    def test_google_zero_is_observed(self):
        out = self.google(google_payload(clicks=0, impressions=0, position=0))
        self.assertEqual(out["status"], "OBSERVED")
        self.assertEqual(out["metrics"]["clicks"], 0)
        self.assertIsNone(out["metrics"]["ctr"])
        self.assertIsNone(out["metrics"]["position"])

    def test_google_page_separate(self):
        payload = google_payload()
        payload["responseAggregationType"] = "byPage"
        out = self.google(payload, PAGES[1])
        self.assertEqual(out["page"], PAGES[1])
        with self.assertRaisesRegex(InvalidObservation, "^WRONG_AGGREGATION$"):
            self.google(payload)

    def test_google_rejects_multiple_or_grouped_rows(self):
        for rows in ([google_payload()["rows"][0]] * 2,
                     [google_payload(keys=["secret query"])["rows"][0]],
                     None):
            with self.assertRaisesRegex(InvalidObservation, "^MALFORMED_GOOGLE$"):
                self.google({"responseAggregationType": "byProperty", "rows": rows})

    def test_google_rejects_unconfirmed_shape(self):
        for payload in ({}, {"error": {"message": "secret"}}, [],
                        {"responseAggregationType": "byProperty",
                         "metadata": {"first_incomplete_date": START}}):
            with self.assertRaises(InvalidObservation):
                self.google(payload)

    def test_invalid_counts(self):
        for value in (True, -1, 1.1, float("nan"), float("inf"),
                      "2", None, 2**53):
            with self.subTest(value=value), self.assertRaisesRegex(
                    InvalidObservation, "^INVALID_COUNT$"):
                self.google(google_payload(clicks=value))
        with self.assertRaisesRegex(InvalidObservation, "^INCONSISTENT_COUNTS$"):
            self.google(google_payload(clicks=11))

    def test_invalid_position(self):
        for position in (False, None, 0, float("nan"), float("inf"), "2"):
            with self.assertRaisesRegex(InvalidObservation, "^INVALID_POSITION$"):
                self.google(google_payload(position=position))

    def test_collection_time_requires_offset(self):
        with self.assertRaisesRegex(InvalidObservation, "^INVALID_COLLECTION_TIME$"):
            google_observation(GOOGLE_SITE, START, END, datetime(2026, 12, 10),
                               google_payload())

    def test_bing_daily_coverage(self):
        out = self.bing([bing_row(3), bing_row(2), bing_row(1)])
        self.assertEqual((out["observed_days"], out["requested_days"]), (2, 2))
        self.assertEqual(out["status"], "OBSERVED")
        self.assertEqual([r["date"] for r in out["daily"]], [START, END])
        self.assertEqual(out["daily"][0]["offset"], "-0800")
        self.assertEqual(out["daily"][0]["ctr"], 0.2)
        self.assertEqual(out["search_type"], "all_verticals")
        self.assertNotIn("position", out["daily"][0])
        self.assertEqual(out["freshness"], "NOT_VERIFIED")

    def test_bing_partial_and_empty(self):
        partial = self.bing([bing_row(1)])
        self.assertEqual(partial["status"], "PARTIAL")
        self.assertEqual(len(partial["daily"]), 1)
        for rows in ([], [bing_row(3)]):
            out = self.bing(rows)
            self.assertEqual(out["status"], "EMPTY")
            self.assertEqual(out["daily"], [])

    def test_bing_zero_day_preserved(self):
        out = self.bing([bing_row(1, clicks=0, impressions=0)])
        self.assertEqual(out["daily"][0]["impressions"], 0)
        self.assertIsNone(out["daily"][0]["ctr"])

    def test_bing_duplicate_day(self):
        with self.assertRaisesRegex(InvalidObservation, "^DUPLICATE_BING_DAY$"):
            self.bing([bing_row(1), bing_row(1, offset=-7)])

    def test_bing_invalid_dates(self):
        for value in ("private", "/Date(0+1500)/", "/Date(0-0860)/",
                      "/Date(0-0800)/", "/Date(0)/", None):
            with self.assertRaisesRegex(InvalidObservation, "^INVALID_BING_DATE$"):
                self.bing([{**bing_row(1), "Date": value}])

    def test_bing_invalid_envelopes(self):
        for payload in ({}, {"d": None}, {"d": [], "ErrorCode": 18},
                        {"d": [], "error": "secret"}):
            with self.assertRaisesRegex(InvalidObservation, "^MALFORMED_BING$"):
                bing_observation(BING_SITE, START, END, NOW, payload)

    def test_bing_invalid_row(self):
        for row in (None, {"__type": "other"}, {**bing_row(1), "Clicks": "2"}):
            with self.assertRaises(InvalidObservation):
                self.bing([row])

    def test_http_failure_classification(self):
        expected = {200: ("RESPONSE_UNVALIDATED", False),
                    302: ("REDIRECT_REJECTED", False),
                    400: ("HTTP_REJECTED", False),
                    401: ("AUTH_REJECTED", False), 403: ("FORBIDDEN", False),
                    429: ("RATE_LIMITED", True), 503: ("SERVER_ERROR", True)}
        for provider in ("google", "bing"):
            for status, result in expected.items():
                self.assertEqual(classify_http(provider, status), result)
        self.assertEqual(classify_http("bing", 400, bing_error_code=18),
                         ("AUTH_REJECTED", False))
        self.assertEqual(classify_http("google", 400, bing_error_code=18),
                         ("HTTP_REJECTED", False))

    def test_http_invalid_inputs(self):
        for provider, status in (("other", 200), ("bing", True), ("google", 600)):
            with self.assertRaises(InvalidObservation):
                classify_http(provider, status)


if __name__ == "__main__":
    unittest.main()
