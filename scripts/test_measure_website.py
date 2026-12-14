import json
import unittest

from measure_website import paint_coverage, rule_observed, summarize_lab


class PaintCoverageTests(unittest.TestCase):
    def test_measured_zero_is_not_missing(self):
        self.assertEqual(paint_coverage({"fcp_ms": 0, "lcp_ms": 12, "cls": 0}),
                         {"fcp_ms": "MEASURED", "lcp_ms": "MEASURED", "cls": "MEASURED"})

    def test_unavailable_metrics_are_not_zero(self):
        self.assertEqual(paint_coverage({"fcp_ms": 10, "lcp_ms": None, "cls": None}),
                         {"fcp_ms": "MEASURED", "lcp_ms": "NOT_MEASURED", "cls": "NOT_MEASURED"})

    def test_slow_values_are_diagnostic(self):
        self.assertEqual(paint_coverage({"fcp_ms": 10000, "lcp_ms": 20000, "cls": 1}),
                         {"fcp_ms": "MEASURED", "lcp_ms": "MEASURED", "cls": "MEASURED"})

    def test_invalid_metric_is_rejected(self):
        for key in ("fcp_ms", "lcp_ms", "cls"):
            for value in (True, "0", -1, float("nan"), float("inf")):
                with self.subTest(key=key, value=value):
                    stats = {"fcp_ms": 10, "lcp_ms": 20, "cls": 0}
                    stats[key] = value
                    with self.assertRaises(ValueError):
                        paint_coverage(stats)

    def test_missing_metric_key_is_rejected(self):
        with self.assertRaises(KeyError):
            paint_coverage({"fcp_ms": 10, "lcp_ms": 20})

class MobileLabTests(unittest.TestCase):
    def event(self, method, params):
        return {"message": json.dumps({"message": {"method": method, "params": params}})}

    def test_rule_must_match_document_request(self):
        target = "http://127.0.0.1:1234/index.html"
        doc = self.event("Network.requestWillBeSent", {
            "requestId": "doc", "type": "Document", "request": {"url": target}})
        extra = self.event("Network.requestWillBeSentExtraInfo", {
            "requestId": "doc", "appliedNetworkConditionsId": "rule"})
        other = self.event("Network.requestWillBeSentExtraInfo", {
            "requestId": "css", "appliedNetworkConditionsId": "rule"})
        self.assertTrue(rule_observed([extra, doc], target, "rule"))
        self.assertFalse(rule_observed([other, doc], target, "rule"))
        self.assertFalse(rule_observed([doc], target, "rule"))
        self.assertFalse(rule_observed([doc, extra], target, "wrong"))

    def test_duplicate_document_requests_rejected(self):
        target = "http://127.0.0.1:1234/index.html"
        events = []
        for request_id in ("a", "b"):
            events.extend([
                self.event("Network.requestWillBeSent", {
                    "requestId": request_id, "type": "Document", "request": {"url": target}}),
                self.event("Network.requestWillBeSentExtraInfo", {
                    "requestId": request_id, "appliedNetworkConditionsId": "rule"})])
        self.assertFalse(rule_observed(events, target, "rule"))

    def test_summary_preserves_missing_and_zero(self):
        samples = [{"fcp_ms": 10, "lcp_ms": value, "cls": 0,
                    "response_start_ms": 2, "load_ms": 20} for value in (8, None, 12)]
        result = summarize_lab(samples)
        self.assertEqual(result["lcp_ms"], {"measured": 2, "samples": 3,
                                           "min": 8, "median": 10, "max": 12})
        self.assertEqual(result["cls"]["median"], 0)
        for sample in samples:
            sample["lcp_ms"] = None
        self.assertIsNone(summarize_lab(samples)["lcp_ms"]["median"])

    def test_summary_rejects_bad_sample_count_and_invalid_metrics(self):
        sample = {"fcp_ms": 10, "lcp_ms": 20, "cls": 0,
                  "response_start_ms": 2, "load_ms": 30}
        with self.assertRaises(ValueError):
            summarize_lab([sample])
        with self.assertRaises(ValueError):
            summarize_lab([dict(sample, load_ms=-1)] * 3)


if __name__ == "__main__":
    unittest.main()
