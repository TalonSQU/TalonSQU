import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import public_stats as stats


def sample():
    return [{"name": n, "language": "Python", "last_push_utc": "2026-01-01"}
            for n in stats.PROJECTS]


class PublicStatsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.rows = sample()
        (self.root / "data").mkdir()
        (self.root / stats.SNAPSHOT).write_text(stats.snapshot_text(self.rows), encoding="utf-8")
        for path, ru in (("PORTFOLIO.md", True), ("PORTFOLIO.en.md", False)):
            (self.root / path).write_text("Before\n" + stats.render(self.rows, ru) + "\nAfter\n",
                                          encoding="utf-8")

    def test_check(self):
        self.assertEqual(stats.check(self.root), 4)

    def test_no_change(self):
        with patch.object(stats, "collect", return_value=self.rows):
            self.assertEqual(stats.refresh(self.root), [])

    def test_update(self):
        self.rows[0]["last_push_utc"] = "2026-02-01"
        with patch.object(stats, "collect", return_value=self.rows):
            self.assertEqual(set(stats.refresh(self.root)), {stats.SNAPSHOT, "PORTFOLIO.md", "PORTFOLIO.en.md"})
        self.assertEqual(stats.check(self.root), 4)
        for name in ("PORTFOLIO.md", "PORTFOLIO.en.md"):
            self.assertTrue((self.root / name).read_text(encoding="utf-8").endswith("\nAfter\n"))

    def test_failure_preserves(self):
        before = (self.root / stats.SNAPSHOT).read_bytes()
        with patch.object(stats, "collect", side_effect=OSError("network")):
            with self.assertRaises(OSError):
                stats.refresh(self.root)
        self.assertEqual((self.root / stats.SNAPSHOT).read_bytes(), before)
        self.assertEqual(stats.check(self.root), 4)

    def test_private_rejected(self):
        with self.assertRaises(ValueError):
            stats.normalize("TESSERA", {"full_name": "TalonSQU/TESSERA", "private": True,
                                       "visibility": "private", "pushed_at": "2026-01-01T00:00:00Z"})

    def test_identity_rejected(self):
        with self.assertRaises(ValueError):
            stats.normalize("TESSERA", {"full_name": "other/TESSERA", "private": False,
                                       "visibility": "public", "pushed_at": "2026-01-01T00:00:00Z"})

    def test_language_injection(self):
        self.rows[0]["language"] = "Python | invalid"
        with self.assertRaises(ValueError):
            stats.render(self.rows, True)

    def test_bad_date(self):
        self.rows[0]["last_push_utc"] = "2026-02-30"
        with self.assertRaises(ValueError):
            stats.validate_rows(self.rows)

    def test_missing_project(self):
        with self.assertRaises(ValueError):
            stats.validate_rows(self.rows[:-1])

    def test_stale_block(self):
        path = self.root / "PORTFOLIO.md"
        path.write_text(path.read_text(encoding="utf-8").replace("2026-01-01", "2026-02-01"),
                        encoding="utf-8")
        with self.assertRaises(ValueError):
            stats.check(self.root)

    def test_duplicate_markers(self):
        with self.assertRaises(ValueError):
            stats.replace_block(stats.START + stats.START + stats.END, "new")

    def test_unknown_language(self):
        self.rows[0]["language"] = None
        self.assertIn("Unclassified: 1", stats.render(self.rows, False))
        self.assertIn("Не определён: 1", stats.render(self.rows, True))

    def test_overview_untouched(self):
        for name in ("README.md", "README.en.md"):
            (self.root / name).write_text("Overview only\n", encoding="utf-8")
        self.rows[0]["last_push_utc"] = "2026-02-01"
        with patch.object(stats, "collect", return_value=self.rows):
            self.assertEqual(set(stats.refresh(self.root)), {stats.SNAPSHOT, "PORTFOLIO.md", "PORTFOLIO.en.md"})
        for name in ("README.md", "README.en.md"):
            self.assertEqual((self.root / name).read_text(encoding="utf-8"), "Overview only\n")


if __name__ == "__main__":
    unittest.main()
