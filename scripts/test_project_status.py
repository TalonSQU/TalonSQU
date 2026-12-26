import base64
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import project_status as status


def encoded(value):
    return {"encoding": "base64", "content": base64.b64encode(value.encode()).decode()}


def sample():
    return [{"name": n, "branch": "main", "head": "a" * 40, "version": "0.1.0",
             "version_path": status.VERSION_FILES[n], "release": None, "archived": False}
            for n in status.PROJECTS]


class ProjectStatusTests(unittest.TestCase):
    def test_version_formats(self):
        for path, content in (("VERSION", "1.2.3\n"), ("package.json", '{"version":"1.2.3"}'),
                              ("pyproject.toml", '[project]\nversion = "1.2.3"\n')):
            self.assertEqual(status.version_from_file(path, encoded(content)), "1.2.3")
        with self.assertRaises(ValueError):
            status.version_from_file("VERSION", encoded("not a version"))

    def test_discovery_filters_private_forks_and_profile(self):
        rows = [{"name": n, "private": False, "visibility": "public", "fork": False,
                 "owner": {"login": status.OWNER}} for n in (*status.PROJECTS, status.OWNER, "new-project")]
        rows += [{"name": "secret", "private": True, "visibility": "private", "fork": False,
                  "owner": {"login": status.OWNER}},
                 {"name": "fork", "private": False, "visibility": "public", "fork": True,
                  "owner": {"login": status.OWNER}}]
        with patch.object(status, "request_json", return_value=rows):
            result = status.public_repositories(None, "test")
        self.assertEqual(set(result), set(status.PROJECTS) | {"new-project"})
        with patch.object(status, "request_json", return_value=rows[:1]):
            with self.assertRaises(ValueError):
                status.public_repositories(None, "test")

    def test_collect_pins_versions_and_discovers_new_public_project(self):
        names = [*status.PROJECTS, "new-project"]
        repos = {n: {"default_branch": "main", "archived": False} for n in names}

        def response(opener, path, token=None, missing=False):
            self.assertEqual(token, "test")
            if "/commits/" in path:
                return {"sha": "a" * 40}
            if "/contents/" in path:
                self.assertTrue(path.endswith("?ref=" + "a" * 40))
                if "/package.json?" in path:
                    return encoded('{"version":"1.2.3"}')
                if "/pyproject.toml?" in path:
                    return encoded('[project]\nversion="1.2.3"')
                return encoded("1.2.3")
            if path.endswith("/releases/latest"):
                self.assertTrue(missing)
                return None
            self.fail(path)

        with patch.object(status, "public_repositories", return_value=repos), \
             patch.object(status, "request_json", side_effect=response):
            result = status.collect("test")
        self.assertEqual(len(result), 5)
        self.assertTrue(all(r["version"] == "1.2.3" for r in result))
        self.assertEqual(result[-1]["version_path"], "VERSION")

    def test_invalid_snapshots_rejected(self):
        for key, value in (("head", "main"), ("branch", "../main"), ("version", "bad|link"),
                           ("archived", 1), ("version_path", "../secret")):
            rows = copy.deepcopy(sample())
            rows[0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                status.validate(rows)
        rows = sample()
        rows.append(rows[0])
        with self.assertRaises(ValueError):
            status.validate(rows)

    def test_render_and_check_are_deterministic(self):
        rows = sample()
        rows[0]["release"] = {"tag": "v0.1.0", "published_at": "2026-01-01T00:00:00Z"}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / "data").mkdir()
            (root / status.SNAPSHOT).write_text(json.dumps(rows, indent=2) + "\n")
            for name, ru in status.PAGES:
                (root / name).write_text(status.render(rows, ru), encoding="utf-8")
            for name, ru in (("PORTFOLIO.md", True), ("PORTFOLIO.en.md", False)):
                (root / name).write_text(status.portfolio_block(rows, ru), encoding="utf-8")
            self.assertEqual(status.check(root), rows)
            self.assertIn("a" * 40, status.render(rows, True))
            (root / "PROJECT-STATUS.md").write_text("stale", encoding="utf-8")
            with self.assertRaises(ValueError):
                status.check(root)


if __name__ == "__main__":
    unittest.main()
