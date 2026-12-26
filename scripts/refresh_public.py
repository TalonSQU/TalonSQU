"""Collect with a read-only token; apply bounded public snapshots without API credentials."""
import argparse
import json
import os
from pathlib import Path

import public_stats as projects
import release_activity as releases
import project_status as status

LIMIT = 500_000
FILES = {projects.SNAPSHOT, "PORTFOLIO.md", "PORTFOLIO.en.md",
         releases.SNAPSHOT, "ACTIVITY.md", "ACTIVITY.en.md"} | status.FILES


def decode(value):
    if not isinstance(value, str) or not value or len(value.encode("utf-8")) > LIMIT:
        raise ValueError("invalid public snapshot payload size")
    data = json.loads(value)
    if not isinstance(data, dict) or set(data) != {"projects", "releases", "status"}:
        raise ValueError("unexpected snapshot payload fields")
    projects.validate_rows(data["projects"])
    releases.validate_rows(data["releases"])
    status.validate(data["status"])
    return data


def collect(token):
    if not token:
        raise ValueError("read-only workflow token missing")
    # Verify repository identity and public visibility before collecting releases.
    rows = projects.collect(token=token)
    activity = releases.collect(token=token)
    state = status.collect(token=token)
    value = json.dumps({"projects": rows, "releases": activity, "status": state}, ensure_ascii=True,
                       separators=(",", ":"))
    decode(value)
    return value


def apply(root, value):
    root = root.resolve()
    data = decode(value)
    for name in FILES:
        releases.safe_file(root, name)
    # Prepare and validate both sets before the first write.
    updates = projects.prepare(root, data["projects"])
    updates.update(releases.prepare(root, data["releases"]))
    updates.update(status.prepare(root, data["status"]))
    for name, ru in (("PORTFOLIO.md", True), ("PORTFOLIO.en.md", False)):
        updates[name] = status.replace_portfolio(updates[name], data["status"], ru)
    if set(updates) != FILES:
        raise ValueError("unexpected output paths")
    changed = []
    for name, text in updates.items():
        path = releases.safe_file(root, name)
        if path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8", newline="\n")
            changed.append(name)
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--collect", action="store_true")
    modes.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        if args.collect:
            value = collect(os.environ.get("PUBLIC_API_TOKEN"))
            with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as out:
                out.write("snapshots=" + value + "\n")
            data = decode(value)
            print(f"Collected public snapshots: {len(data['projects'])} projects, "
                  f"{len(data['releases'])} releases; PASS")
        else:
            changed = apply(args.root, os.environ.get("PUBLIC_SNAPSHOTS"))
            print("Public snapshots updated: " + (", ".join(changed) or "no changes"))
            print(f"Public snapshot: {projects.check(args.root.resolve())} projects; PASS")
            print(f"Release activity: {releases.check(args.root)} records; PASS")
            print(f"Project status: {len(status.check(args.root))} public repositories; PASS")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        # Never print token, response body, or raw output payload.
        print(f"Public refresh: FAIL ({type(exc).__name__})")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
