import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import public_stats as projects
import release_activity as releases
import project_status as status
import refresh_public as refresh


def sample():
    return {"projects": [{"name": n, "language": "Python", "last_push_utc": "2026-01-01"}
                         for n in projects.PROJECTS],
            "releases": [],
            "status": [{"name": n, "branch": "main", "head": "a" * 40,
                        "version": "0.1.0", "version_path": status.VERSION_FILES[n],
                        "release": None, "archived": False} for n in projects.PROJECTS]}


class RefreshTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        (self.root / "data").mkdir()
        self.data = sample()
        (self.root / projects.SNAPSHOT).write_text(
            projects.snapshot_text(self.data["projects"]), encoding="utf-8")
        (self.root / releases.SNAPSHOT).write_text("[]\n", encoding="utf-8")
        for name, ru in (("PORTFOLIO.md", True), ("PORTFOLIO.en.md", False)):
            (self.root / name).write_text(projects.render(self.data["projects"], ru) + "\n" +
                                          status.portfolio_block(self.data["status"], ru), encoding="utf-8")
        for name, ru in releases.PAGES:
            (self.root / name).write_text(releases.render([], ru), encoding="utf-8")
        (self.root / "README.md").write_text("Overview\n", encoding="utf-8")
        (self.root / status.SNAPSHOT).write_text(json.dumps(self.data["status"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for name, ru in status.PAGES:
            (self.root / name).write_text(status.render(self.data["status"], ru), encoding="utf-8")

    def snapshot(self):
        return {name: (self.root / name).read_bytes() for name in refresh.FILES}

    def test_request_scope_and_authentication(self):
        req = projects.public_request("YAPLIX", releases=True, token="test-token")
        self.assertEqual(req.full_url,
                         "https://api.github.com/repos/TalonSQU/YAPLIX/releases?per_page=10")
        self.assertEqual(req.get_method(), "GET")
        self.assertEqual(req.get_header("Authorization"), "Bearer test-token")
        self.assertIsNone(projects.public_request("YAPLIX").get_header("Authorization"))
        self.assertIsNone(projects.NoRedirect().redirect_request(None))
        with self.assertRaises(ValueError):
            projects.public_request("other/private", token="test-token")

    def test_collect_separate_public_data(self):
        with patch.object(projects, "collect", return_value=self.data["projects"]) as pc, \
             patch.object(releases, "collect", return_value=[]) as rc, \
             patch.object(status, "collect", return_value=self.data["status"]) as sc:
            self.assertEqual(refresh.decode(refresh.collect("test-token")), self.data)
            pc.assert_called_once_with(token="test-token")
            rc.assert_called_once_with(token="test-token")
            sc.assert_called_once_with(token="test-token")
        with self.assertRaises(ValueError):
            refresh.collect(None)

    def test_collect_stops_before_releases(self):
        with patch.object(projects, "collect", side_effect=ValueError("not public")), \
             patch.object(releases, "collect") as rc:
            with self.assertRaises(ValueError):
                refresh.collect("test-token")
            rc.assert_not_called()

    def test_apply_and_no_change(self):
        self.assertEqual(refresh.apply(self.root, json.dumps(self.data)), [])
        self.data["projects"][0]["last_push_utc"] = "2026-02-01"
        self.data["releases"] = [{"project": "YAPLIX", "tag": "v0.0.1",
                                  "published_at": "2026-02-01T00:00:00Z",
                                  "prerelease": False}]
        self.assertEqual(set(refresh.apply(self.root, json.dumps(self.data))), refresh.FILES - status.FILES)
        self.assertEqual(projects.check(self.root), 4)
        self.assertEqual(releases.check(self.root), 1)
        self.assertEqual((self.root / "README.md").read_text(), "Overview\n")

    def test_status_changes_are_published_with_snapshot(self):
        self.data["status"][0]["version"] = "0.2.1"
        self.assertEqual(set(refresh.apply(self.root, json.dumps(self.data))), status.FILES | {"PORTFOLIO.md", "PORTFOLIO.en.md"})
        self.assertEqual(status.check(self.root)[0]["version"], "0.2.1")

    def test_invalid_payload_preserves_all(self):
        before = self.snapshot()
        for value in ("", "x" * (refresh.LIMIT + 1), "{}", '{"projects":[],"releases":[]}'):
            with self.subTest(value=value[:20]), self.assertRaises(ValueError):
                refresh.apply(self.root, value)
            self.assertEqual(before, self.snapshot())

    def test_invalid_activity_block_preserves_projects(self):
        (self.root / "ACTIVITY.en.md").write_text("Missing markers", encoding="utf-8")
        before = self.snapshot()
        self.data["projects"][0]["last_push_utc"] = "2026-02-01"
        with self.assertRaises(ValueError):
            refresh.apply(self.root, json.dumps(self.data))
        self.assertEqual(before, self.snapshot())


if __name__ == "__main__":
    unittest.main()
