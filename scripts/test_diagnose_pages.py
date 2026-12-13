import json
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError

import diagnose_pages as diag


EVENT = "a" * 40
SOURCE = "b" * 40


def response(payload):
    item = Mock()
    item.status = 200
    item.read.return_value = json.dumps(payload).encode()
    item.__enter__ = Mock(return_value=item)
    item.__exit__ = Mock(return_value=False)
    return item


def manifest(source=SOURCE):
    return {"source": source, "files": {name: "c" * 64 for name in diag.OUTPUTS - {"build.json"}}}


class PagesDiagnosticsTests(unittest.TestCase):
    def test_exact_distinct_shas_and_token_scope(self):
        opener = Mock()
        opener.open.side_effect = [response({"status": "deployment_failed"}), response(manifest())]
        result = diag.observe(opener, EVENT, SOURCE, "test-token")
        self.assertEqual(result["deployment_status"], "deployment_failed")
        self.assertEqual(result["manifest_status"], "SOURCE_MATCH")
        self.assertFalse(result["published_bytes_verified"])
        first, second = [call.args[0] for call in opener.open.call_args_list]
        self.assertEqual(first.full_url, diag.API + EVENT)
        self.assertEqual(second.full_url, diag.PUBLIC + "build.json")
        self.assertEqual(first.get_header("Authorization"), "Bearer test-token")
        self.assertIsNone(second.get_header("Authorization"))
        self.assertEqual([req.get_method() for req in (first, second)], ["GET", "GET"])

    def test_failed_api_does_not_hide_manifest(self):
        opener = Mock()
        opener.open.side_effect = [HTTPError(diag.API + EVENT, 404, "not found", {}, None),
                                   response(manifest(EVENT))]
        result = diag.observe(opener, EVENT, SOURCE)
        self.assertEqual(result["deployment_status"], "UNVERIFIED")
        self.assertEqual(result["deployment_http_status"], 404)
        self.assertEqual(result["manifest_status"], "SOURCE_DIFFERS")
        self.assertEqual(result["advertised_source"], EVENT)

    def test_untrusted_fields_are_not_echoed(self):
        opener = Mock()
        opener.open.side_effect = [response({"status": "secret-ish", "other": "secret-ish"}),
                                   response({"source": "secret-ish", "files": {}})]
        result = diag.observe(opener, EVENT, SOURCE)
        self.assertEqual(result["deployment_status"], "UNRECOGNIZED")
        self.assertEqual(result["manifest_status"], "UNVERIFIED")
        self.assertNotIn("secret-ish", json.dumps(result))

    def test_oversized_manifest_and_network_error(self):
        opener = Mock()
        large = response({})
        large.read.return_value = b"x" * (diag.LIMIT + 1)
        opener.open.side_effect = [URLError("untrusted detail"), large]
        result = diag.observe(opener, EVENT, SOURCE)
        self.assertEqual(result["deployment_status"], "UNVERIFIED")
        self.assertEqual(result["manifest_status"], "UNVERIFIED")

    def test_invalid_sha_and_token_destination(self):
        opener = Mock()
        with self.assertRaises(ValueError):
            diag.observe(opener, "../other", SOURCE)
        with self.assertRaises(ValueError):
            diag.get_json(opener, diag.PUBLIC + "build.json", "test-token")
        opener.open.assert_not_called()


if __name__ == "__main__":
    unittest.main()
