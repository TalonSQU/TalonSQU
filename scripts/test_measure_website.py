import io
import json
import unittest
from contextlib import redirect_stderr
from http.server import SimpleHTTPRequestHandler

from measure_website import (paint_coverage, rule_observed, summarize_lab,
                             validate_theme_journey, validate_csp_probe, check_csp,
                             LoopbackHandler)
from unittest.mock import Mock, patch


class LoopbackHandlerTests(unittest.TestCase):
    def handler(self, path):
        # Exercise only the copy hook, without binding a socket.
        handler = object.__new__(LoopbackHandler)
        handler.path = path
        return handler

    def test_normal_copy_is_unchanged(self):
        handler = self.handler("/index.html")
        source, target = io.BytesIO(b"payload"), io.BytesIO()
        with redirect_stderr(io.StringIO()) as log:
            handler.copyfile(source, target)
        self.assertEqual(target.getvalue(), b"payload")
        self.assertEqual(log.getvalue(), "")

    def test_broken_pipe_keeps_original_error_and_only_known_path(self):
        for path, expected in (("/index.html?private=do-not-log", "/index.html"),
                               ("/unknown/private?secret=x", "UNEXPECTED_PATH"),
                               ("/", "/")):
            error = BrokenPipeError("simulated closed connection")
            handler = self.handler(path)
            with self.subTest(path=path), redirect_stderr(io.StringIO()) as log, \
                    patch.object(SimpleHTTPRequestHandler, "copyfile", side_effect=error):
                with self.assertRaises(BrokenPipeError) as raised:
                    handler.copyfile(io.BytesIO(), io.BytesIO())
                self.assertIs(raised.exception, error)
                self.assertEqual(json.loads(log.getvalue().split(": ", 1)[1]),
                                 {"error": "BrokenPipeError", "path": expected})

    def test_unrelated_error_is_not_intercepted(self):
        error = OSError("unrelated simulated error")
        with redirect_stderr(io.StringIO()) as log, \
                patch.object(SimpleHTTPRequestHandler, "copyfile", side_effect=error):
            with self.assertRaises(OSError) as raised:
                self.handler("/index.html").copyfile(io.BytesIO(), io.BytesIO())
        self.assertIs(raised.exception, error)
        self.assertEqual(log.getvalue(), "")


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

class ThemeJourneyTests(unittest.TestCase):
    def state(self):
        return {"url": "https://example.test/en.html", "lang": "en",
                "scheme": "light", "theme": "light", "hidden": False,
                "display": "block", "projects": 4, "main_visible": True,
                "scroll": 390, "client": 390}

    def test_explicit_and_fallback_states(self):
        state = self.state()
        validate_theme_journey(state, state["url"], "en", "light", True)
        fallback = dict(state, theme=None, hidden=True, display="none")
        validate_theme_journey(fallback, state["url"], "en", "light", False)

    def test_rejects_lost_persistence_and_visible_dead_control(self):
        state = self.state()
        with self.assertRaises(ValueError):
            validate_theme_journey(dict(state, theme=None), state["url"], "en", "light", True)
        with self.assertRaises(ValueError):
            validate_theme_journey(dict(state, theme=None, hidden=True), state["url"], "en", "light", False)

    def test_rejects_wrong_page_theme_or_missing_content(self):
        state = self.state()
        for change in ({"url": "https://example.test/index.html"}, {"lang": "ru"},
                       {"scheme": "dark"}, {"projects": 5}, {"main_visible": False},
                       {"scroll": 392}, {"display": "none"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_theme_journey(dict(state, **change), state["url"], "en", "light", True)

class CSPProbeTests(unittest.TestCase):
    target = "http://127.0.0.1:1234/theme.js?csp_probe=1"

    def result(self):
        return {"script_executed": False, "style_applied": False,
                "image_loaded": False, "fetch_resolved": False,
                "events": [{"directive": directive, "blocked": blocked,
                            "disposition": "enforce", "trusted": True}
                           for directive, blocked in (
                               ("script-src-elem", "inline"), ("style-src-elem", "inline"),
                               ("img-src", "data"), ("connect-src", self.target))]}

    def test_requires_effects_and_trusted_enforcement(self):
        validate_csp_probe(self.result(), self.target)
        for key in ("script_executed", "style_applied", "image_loaded", "fetch_resolved"):
            for value in (True, None, 0):
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    validate_csp_probe(dict(self.result(), **{key: value}), self.target)

    def test_rejects_missing_or_wrong_violation_evidence(self):
        for index in range(4):
            result = self.result()
            result["events"].pop(index)
            with self.subTest(index=index), self.assertRaises(ValueError):
                validate_csp_probe(result, self.target)
        for change in ({"trusted": False}, {"disposition": "report"},
                       {"blocked": "other"}, {"directive": "other"}):
            result = self.result()
            result["events"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_csp_probe(result, self.target)

    def test_probes_are_loopback_only(self):
        call = Mock()
        with self.assertRaises(ValueError):
            check_csp(call, "https://example.test/", "index.html")
        call.assert_not_called()


if __name__ == "__main__":
    unittest.main()
