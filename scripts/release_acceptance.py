"""Strictly admit the latest attempt of the Profile checks workflow for release packaging."""
import argparse
import json
from pathlib import Path

REQUIRED_SUCCESS = frozenset({
    "profile", "refresh-statistics", "website", "deploy-website", "verify-website",
})
EXPECTED = {**dict.fromkeys(REQUIRED_SUCCESS, "success"), "diagnose-pages": "skipped"}


def acceptance_job(payload):
    if not isinstance(payload, dict):
        raise ValueError("invalid jobs response")
    jobs = payload.get("jobs")
    if (not isinstance(jobs, list) or type(payload.get("total_count")) is not int
            or payload["total_count"] != len(EXPECTED) or len(jobs) != len(EXPECTED)):
        raise ValueError("unexpected job inventory")
    seen_names, seen_ids = set(), set()
    verify_id = None
    for job in jobs:
        if not isinstance(job, dict):
            raise ValueError("invalid job")
        name, job_id = job.get("name"), job.get("id")
        if (not isinstance(name, str) or name not in EXPECTED or name in seen_names
                or type(job_id) is not int or job_id <= 0 or job_id in seen_ids
                or job.get("status") != "completed" or job.get("conclusion") != EXPECTED[name]):
            raise ValueError("unexpected job status, identity or conclusion")
        seen_names.add(name)
        seen_ids.add(job_id)
        if name == "verify-website":
            verify_id = job_id
    if seen_names != set(EXPECTED) or verify_id is None:
        raise ValueError("missing acceptance job")
    return verify_id


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path)
    args = parser.parse_args()
    try:
        job = acceptance_job(json.loads(args.jobs.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        parser.exit(1, "Release acceptance job inventory: FAIL\n")
    print(job)


if __name__ == "__main__":
    main()
