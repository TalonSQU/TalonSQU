"""Generate and validate the public project snapshot and bilingual full portfolio blocks."""
import argparse
import json
import re
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

OWNER = "TalonSQU"
PROJECTS = ("TESSERA", "YAPLIX", "tinvest-devkit", "ScopeAnchor", "21percent")
START = "<!-- public-stats:start -->"
END = "<!-- public-stats:end -->"
SNAPSHOT = "data/public-projects.json"
LANGUAGE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 +#._-]{0,39}")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def normalize(name, payload):
    if (payload.get("full_name") != f"{OWNER}/{name}"
            or payload.get("private") is not False
            or payload.get("visibility") != "public"):
        raise ValueError(f"{name}: repository identity or public visibility not verified")
    timestamp = payload.get("pushed_at")
    if not isinstance(timestamp, str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", timestamp):
        raise ValueError(f"{name}: invalid push timestamp")
    pushed = datetime.fromisoformat(timestamp.replace("Z", "+00:00")).date().isoformat()
    return {"name": name, "language": payload.get("language"), "last_push_utc": pushed}


def validate_rows(rows):
    if not isinstance(rows, list) or len(rows) != len(PROJECTS):
        raise ValueError("unexpected project count")
    for name, row in zip(PROJECTS, rows):
        if not isinstance(row, dict) or set(row) != {"name", "language", "last_push_utc"} or row["name"] != name:
            raise ValueError("unexpected project identity or fields")
        language = row["language"]
        if language is not None and (not isinstance(language, str) or not LANGUAGE.fullmatch(language)):
            raise ValueError(f"{name}: invalid language")
        pushed = row["last_push_utc"]
        if not isinstance(pushed, str) or date.fromisoformat(pushed).isoformat() != pushed:
            raise ValueError(f"{name}: invalid date")
    return rows


def public_request(project, *, releases=False, token=None):
    """Only GET fixed public showcase endpoints; credentials never follow redirects."""
    if project not in PROJECTS:
        raise ValueError("unexpected project")
    suffix = "/releases?per_page=10" if releases else ""
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "TalonSQU-public-portfolio"}
    if token:
        headers["Authorization"] = "Bearer " + token
    return Request(f"https://api.github.com/repos/{OWNER}/{project}{suffix}",
                   headers=headers, method="GET")


def collect(token=None):
    opener = build_opener(ProxyHandler({}), NoRedirect())
    rows = []
    for name in PROJECTS:
        request = public_request(name, token=token)
        with opener.open(request, timeout=10) as response:
            if response.status != 200:
                raise ValueError(f"{name}: unexpected HTTP status")
            content = response.read(1_000_001)
            if len(content) > 1_000_000:
                raise ValueError(f"{name}: oversized response")
            payload = json.loads(content)
        if not isinstance(payload, dict) or "language" not in payload:
            raise ValueError(f"{name}: invalid metadata")
        rows.append(normalize(name, payload))
    return validate_rows(rows)


def render(rows, ru):
    validate_rows(rows)
    unknown = "Не определён" if ru else "Unclassified"
    counts = Counter(row["language"] or unknown for row in rows)
    langs = " · ".join(f"{name}: {n}" for name, n in sorted(counts.items(), key=lambda p: (-p[1], p[0])))
    lines = [
        START,
        "## 05 / Публичное портфолио в цифрах" if ru else "## 05 / Public portfolio in numbers",
        "",
        (f"**Проектов: {len(rows)}** · Основной язык репозитория (GitHub): {langs}."
         if ru else f"**Projects: {len(rows)}** · Primary repository language (GitHub): {langs}."),
        "",
        "| Проект | Основной язык | Последний push (UTC) |" if ru else "| Project | Primary language | Last push (UTC) |",
        "| --- | --- | --- |"
    ]
    for row in rows:
        name = row["name"]
        label = "21%" if name == "21percent" else name
        lines.append(f"| [{label}](https://github.com/{OWNER}/{name}) | {row['language'] or unknown} | {row['last_push_utc']} |")
    lines.extend(["",
                  "Источник: публичный GitHub REST API, только проекты витрины. Обновление проверяется еженедельно. Дата push относится к репозиторию, а не к личному вкладу; язык не является оценкой навыка или долей кода."
                  if ru else "Source: public GitHub REST API, featured projects only. Refresh checked weekly. Push dates refer to repositories, not personal contributions; language is not a skill rating or share of code.",
                  END])
    return "\n".join(lines)


def replace_block(text, block):
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError("expected exactly one statistics block")
    before, remainder = text.split(START)
    if END not in remainder:
        raise ValueError("statistics markers out of order")
    _, after = remainder.split(END)
    return before + block + after


def snapshot_text(rows):
    return json.dumps(validate_rows(rows), ensure_ascii=False, indent=2) + "\n"


def prepare(root, rows):
    updates = {SNAPSHOT: snapshot_text(rows)}
    for path, ru in (("PORTFOLIO.md", True), ("PORTFOLIO.en.md", False)):
        text = (root / path).read_text(encoding="utf-8")
        updates[path] = replace_block(text, render(rows, ru))
    for name in updates:
        p = root / name
        if p.is_symlink() or not p.resolve().is_relative_to(root) or not p.is_file():
            raise ValueError(f"{name}: unsafe output path")
    return updates


def check(root):
    rows = json.loads((root / SNAPSHOT).read_text(encoding="utf-8"))
    updates = prepare(root, rows)
    for name, text in updates.items():
        if (root / name).read_text(encoding="utf-8") != text:
            raise ValueError(f"{name}: stale or inconsistent snapshot")
    return len(rows)


def refresh(root):
    updates = prepare(root, collect())  # Fetch and validate all metadata before writing.
    changed = []
    for name, text in updates.items():
        path = root / name
        if path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8", newline="\n")
            changed.append(name)
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        if args.refresh:
            changed = refresh(root)
            print("Updated: " + (", ".join(changed) if changed else "no changes"))
        print(f"Public snapshot: {check(root)} projects; PASS")
    except (OSError, ValueError, TypeError) as exc:
        print(f"Public snapshot: FAIL ({type(exc).__name__}: {exc})")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
