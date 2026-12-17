import unittest
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlsplit, unquote
from unittest.mock import patch

import search_visibility_status as s
from search_visibility import BING_SITE, GOOGLE_SITE, PAGES, InvalidObservation
from search_visibility_api import ReadFailure

NOW = datetime(2026, 12, 17, tzinfo=timezone.utc)
TOKEN = "synthetic-token"
STAMP = "2026-12-01T12:34:56.123456789Z"
BING_TIME = "/Date(1316213995266-0700)/"


class StatusTests(unittest.TestCase):
    def test_google_pending_and_deprecated_indexed(self):
        out = s.google_sitemap({"path": s.SITEMAP, "isPending": True,
                                "errors": "0", "warnings": "2",
                                "contents": [{"type": "web", "submitted": "2", "indexed": "999"}]})
        self.assertEqual((out["pending"], out["errors"], out["warnings"], out["web_submitted"]),
                         (True, 0, 2, 2))
        self.assertEqual(out["index_membership"], "NOT_DETERMINED")
        self.assertNotIn("999", repr(out))

    def test_google_missing_not_zero(self):
        out = s.google_sitemap({"path": s.SITEMAP})
        for key in ("errors", "warnings", "pending", "web_submitted", "last_downloaded"):
            self.assertIsNone(out[key])

    def test_google_wrong_and_duplicate(self):
        for payload in ({"path": "https://other.invalid/sitemap.xml"},
                        {"path": s.SITEMAP, "contents": [{"type": "web"}] * 2},
                        {"path": s.SITEMAP, "isPending": 1},
                        {"path": s.SITEMAP, "errors": True}):
            with self.assertRaises(InvalidObservation):
                s.google_sitemap(payload)

    def test_google_index_snapshot(self):
        out = s.google_page(PAGES[0], {"inspectionResult": {
            "indexStatusResult": {"verdict": "PASS", "lastCrawlTime": STAMP,
                                  "googleCanonical": PAGES[0],
                                  "referringUrls": ["https://private.invalid"]}}})
        self.assertEqual(out, {"url": PAGES[0], "observation": "INDEX_SNAPSHOT",
                               "verdict": "PASS", "last_crawl": STAMP,
                               "canonical_match": True})

    def test_google_unknown_and_canonical(self):
        self.assertEqual(s.google_page(PAGES[0], {"inspectionResult": {}})["verdict"], "UNKNOWN")
        out = s.google_page(PAGES[1], {"inspectionResult": {"indexStatusResult": {
            "verdict": "synthetic-secret", "googleCanonical": "https://private.invalid"}}})
        self.assertEqual(out["verdict"], "UNKNOWN")
        self.assertFalse(out["canonical_match"])
        self.assertNotIn("private.invalid", repr(out))

    def test_google_wrong_page_and_time(self):
        with self.assertRaisesRegex(InvalidObservation, "^WRONG_PAGE$"):
            s.google_page("https://other.invalid", {})
        for stamp in ("private", "2026-02-30T00:00:00Z", "2026-12-01T00:00:00"):
            with self.assertRaisesRegex(InvalidObservation, "^INVALID_STATUS_TIME$"):
                s.google_page(PAGES[0], {"inspectionResult": {"indexStatusResult": {
                    "lastCrawlTime": stamp}}})

    def test_bing_feed_exact_and_private(self):
        out = s.bing_sitemap({"d": [{"Url": "https://other.invalid"},
            {"Url": s.SITEMAP, "Status": "Success", "UrlCount": 2, "LastCrawled": BING_TIME}]})
        self.assertEqual(out["status"], "Success")
        self.assertEqual(out["url_count"], 2)
        self.assertTrue(out["last_crawled"].endswith("-07:00"))
        self.assertEqual(out["index_membership"], "NOT_DETERMINED")
        self.assertNotIn("other.invalid", repr(out))

    def test_bing_absent_and_ambiguous(self):
        out = s.bing_sitemap({"d": []})
        self.assertEqual(out["status"], "NOT_RETURNED")
        self.assertIsNone(out["url_count"])
        with self.assertRaisesRegex(InvalidObservation, "^AMBIGUOUS_SITEMAP$"):
            s.bing_sitemap({"d": [{"Url": s.SITEMAP}] * 2})

    def test_bing_crawl_not_index(self):
        out = s.bing_page(PAGES[0], {"d": {"Url": PAGES[0], "HttpStatus": 200,
                         "IsPage": True, "LastCrawledDate": BING_TIME}})
        self.assertEqual(out["observation"], "CRAWL_METADATA")
        self.assertEqual(out["index_membership"], "NOT_DETERMINED")
        self.assertEqual(out["http_status"], 200)
        self.assertIsNone(s.bing_page(PAGES[0], {"d": {"Url": PAGES[0],
                                                       "HttpStatus": 0}})["http_status"])

    def test_bing_wrong_page_and_invalid_fields(self):
        for row in ({"Url": PAGES[1]}, {"Url": PAGES[0], "HttpStatus": 99},
                    {"Url": PAGES[0], "IsPage": 1},
                    {"Url": PAGES[0], "LastCrawledDate": "/Date(0+1500)/"}):
            with self.assertRaises(InvalidObservation):
                s.bing_page(PAGES[0], {"d": row})

    def test_fault_envelopes(self):
        for payload in (None, {}, {"ErrorCode": 18}, {"error": "secret"}):
            for fn in (s.google_sitemap, s.bing_sitemap,
                       lambda p: s.google_page(PAGES[0], p),
                       lambda p: s.bing_page(PAGES[0], p)):
                with self.assertRaises(InvalidObservation):
                    fn(payload)

    def test_live_disabled_and_property_failure(self):
        with patch.object(s, "_read") as read:
            for fn in (s.read_google_status, s.read_bing_status):
                with self.assertRaisesRegex(ReadFailure, "^LIVE_NOT_ENABLED$"):
                    fn(TOKEN, NOW)
            read.assert_not_called()
            read.return_value = {"d": []}
            with self.assertRaises(ReadFailure):
                s.read_bing_status(TOKEN, NOW, live=True)
            self.assertEqual(read.call_count, 1)

    def test_google_fixed_calls(self):
        with patch.object(s, "_read", side_effect=[
            {"siteUrl": GOOGLE_SITE, "permissionLevel": "siteFullUser"},
            {"path": s.SITEMAP},
            {"inspectionResult": {}}, {"inspectionResult": {}},
        ]) as read:
            out = s.read_google_status(TOKEN, NOW, live=True)
            self.assertEqual(out["freshness"], "NOT_VERIFIED")
            self.assertEqual(read.call_count, 4)
            self.assertEqual(unquote(read.call_args_list[1].args[1].split("/sitemaps/")[1]), s.SITEMAP)
            for i, page in enumerate(PAGES, 2):
                self.assertEqual(read.call_args_list[i].args,
                                 ("google", s._INSPECT, TOKEN,
                                  {"inspectionUrl": page, "siteUrl": GOOGLE_SITE, "languageCode": "en-US"}))

    def test_bing_fixed_calls(self):
        with patch.object(s, "_read", side_effect=[
            {"d": [{"Url": BING_SITE, "IsVerified": True}]}, {"d": []},
            *[{"d": {"Url": page}} for page in PAGES],
        ]) as read:
            out = s.read_bing_status(TOKEN, NOW, live=True)
            self.assertEqual(out["sitemap"]["status"], "NOT_RETURNED")
            self.assertEqual(read.call_count, 4)
            for i, page in enumerate(PAGES, 2):
                args = read.call_args_list[i].args
                self.assertEqual(urlsplit(args[1]).path, "/webmaster/api.svc/json/GetUrlInfo")
                self.assertEqual(parse_qs(urlsplit(args[1]).query),
                                 {"siteUrl": [BING_SITE], "url": [page]})
                self.assertEqual(len(args), 3)
