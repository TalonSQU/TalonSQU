import unittest

from measure_website import paint_coverage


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


if __name__ == "__main__":
    unittest.main()
