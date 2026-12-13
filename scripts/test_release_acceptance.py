import copy
import unittest

from release_acceptance import acceptance_job


def accepted():
    names = ("profile", "refresh-statistics", "website", "deploy-website",
             "verify-website", "diagnose-pages")
    return {"total_count": 6, "jobs": [
        {"name": name, "id": index, "status": "completed",
         "conclusion": "skipped" if name == "diagnose-pages" else "success"}
        for index, name in enumerate(names, 1)
    ]}


class ReleaseAcceptanceTests(unittest.TestCase):
    def test_exact_inventory_any_order(self):
        data = accepted()
        self.assertEqual(acceptance_job(data), 5)
        data["jobs"].reverse()
        self.assertEqual(acceptance_job(data), 5)

    def test_every_required_job_must_succeed(self):
        for index in range(5):
            for conclusion in ("failure", "skipped", "cancelled", None):
                data = accepted()
                data["jobs"][index]["conclusion"] = conclusion
                with self.subTest(index=index, conclusion=conclusion), self.assertRaises(ValueError):
                    acceptance_job(data)

    def test_failure_diagnostic_must_be_skipped(self):
        for conclusion in ("success", "failure", "cancelled", None):
            data = accepted()
            data["jobs"][-1]["conclusion"] = conclusion
            with self.subTest(conclusion=conclusion), self.assertRaises(ValueError):
                acceptance_job(data)

    def test_missing_extra_and_duplicate_inventory(self):
        data = accepted()
        variants = [dict(data, jobs=data["jobs"][:-1]), dict(data, total_count=7),
                    dict(data, jobs=data["jobs"] + [data["jobs"][0]])]
        duplicate = copy.deepcopy(data)
        duplicate["jobs"][-1] = dict(duplicate["jobs"][0], id=6)
        variants.append(duplicate)
        unknown = copy.deepcopy(data)
        unknown["jobs"][-1]["name"] = "unexpected"
        variants.append(unknown)
        for payload in variants:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                acceptance_job(payload)

    def test_invalid_identity_and_incomplete_jobs(self):
        for change in ({"id": 0}, {"id": True}, {"id": "5"}, {"id": 1},
                       {"status": "in_progress"}, {"name": []}):
            data = accepted()
            data["jobs"][4].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                acceptance_job(data)

    def test_invalid_payload(self):
        for payload in (None, [], {}, {"total_count": 6, "jobs": {}},
                        {"total_count": 6, "jobs": [None] * 6}):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                acceptance_job(payload)


if __name__ == "__main__":
    unittest.main()
