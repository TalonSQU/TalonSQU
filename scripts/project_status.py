"""Public repository state, pinned to source commits. No private repository data is retained."""
import argparse
import base64
import json
import os
import re
import tomllib
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import ProxyHandler, Request, build_opener

from public_stats import OWNER, PROJECTS, NoRedirect
from release_activity import TAG, STAMP, release_url, safe_file

SNAPSHOT = "data/project-status.json"
PAGES = (("PROJECT-STATUS.md", True), ("PROJECT-STATUS.en.md", False))
FILES = {SNAPSHOT, *(name for name, _ in PAGES)}
VERSION_FILES = {"TESSERA": "VERSION", "21percent": "VERSION",
                 "YAPLIX": "package.json", "tinvest-devkit": "pyproject.toml"}
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")
BRANCH = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,199}")
SHA = re.compile(r"[a-f0-9]{40}")
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9.-]+)?")
API = "https://api.github.com"


def request_json(opener, path, token=None, *, missing=False):
    if not path.startswith(("/repos/", "/users/")) or "\n" in path:
        raise ValueError("invalid API path")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "TalonSQU-project-status"}
    if token:
        headers["Authorization"] = "Bearer " + token
    try:
        with opener.open(Request(API + path, headers=headers, method="GET"), timeout=15) as response:
            if response.status != 200:
                raise ValueError("unexpected GitHub status")
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("oversized GitHub response")
            return json.loads(body)
    except HTTPError as exc:
        if missing and exc.code == 404:
            return None
        raise


def public_repositories(opener, token):
    """Discover public owned repositories. Never retain private, fork or profile entries."""
    found = {}
    for page in range(1, 11):
        rows = request_json(opener, f"/users/{OWNER}/repos?type=owner&per_page=100&page={page}", token)
        if not isinstance(rows, list) or len(rows) > 100:
            raise ValueError("invalid repository listing")
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("invalid repository entry")
            if row.get("private") is not False or row.get("visibility") != "public":
                continue
            if row.get("fork") is not False or row.get("owner", {}).get("login") != OWNER:
                continue
            name = row.get("name")
            if not isinstance(name, str) or not NAME.fullmatch(name) or name == OWNER:
                continue
            if name in found:
                raise ValueError("duplicate public repository")
            found[name] = row
        if len(rows) < 100:
            break
    else:
        raise ValueError("repository listing exceeds pagination limit")
    if not set(PROJECTS) <= found.keys():
        raise ValueError("featured public repository missing")
    return found


def version_from_file(path, encoded):
    if not isinstance(encoded, dict) or encoded.get("encoding") != "base64":
        raise ValueError("invalid version source")
    raw = base64.b64decode(encoded["content"], validate=False).decode("utf-8")
    if path == "VERSION":
        version = raw.strip()
    elif path == "package.json":
        version = json.loads(raw)["version"]
    elif path == "pyproject.toml":
        version = tomllib.loads(raw)["project"]["version"]
    else:
        raise ValueError("unknown version source")
    if not isinstance(version, str) or len(version) > 64 or not VERSION.fullmatch(version):
        raise ValueError("invalid source version")
    return version


def collect(token=None):
    opener = build_opener(ProxyHandler({}), NoRedirect())
    repos = public_repositories(opener, token)
    names = list(PROJECTS) + sorted(set(repos) - set(PROJECTS), key=str.casefold)
    result = []
    for name in names:
        repo = repos[name]
        branch = repo.get("default_branch")
        if not isinstance(branch, str) or not BRANCH.fullmatch(branch) or ".." in branch:
            raise ValueError("invalid default branch")
        prefix = f"/repos/{OWNER}/{name}"
        commit = request_json(opener, prefix + "/commits/" + quote(branch, safe=""), token)
        head = commit.get("sha")
        if not isinstance(head, str) or not SHA.fullmatch(head):
            raise ValueError("invalid source commit")
        path = VERSION_FILES.get(name)
        version = None
        if path:
            version = version_from_file(path, request_json(
                opener, prefix + "/contents/" + path + "?ref=" + head, token))
        else:
            # Discover common version files for newly public repositories.
            for candidate in ("VERSION", "package.json", "pyproject.toml"):
                payload = request_json(opener, prefix + "/contents/" + candidate + "?ref=" + head,
                                       token, missing=True)
                if payload is None:
                    continue
                try:
                    version = version_from_file(candidate, payload)
                except (ValueError, KeyError, TypeError):
                    continue
                path = candidate
                break
        release = request_json(opener, prefix + "/releases/latest", token, missing=True)
        if release is not None:
            tag, stamp = release.get("tag_name"), release.get("published_at")
            if (release.get("draft") is not False or release.get("prerelease") is not False
                    or not isinstance(tag, str) or not TAG.fullmatch(tag)
                    or not isinstance(stamp, str) or not STAMP.fullmatch(stamp)
                    or release.get("html_url") != release_url(name, tag)):
                raise ValueError("invalid stable release")
            release = {"tag": tag, "published_at": stamp}
        result.append({"name": name, "branch": branch, "head": head, "version": version,
                       "version_path": path, "release": release, "archived": repo.get("archived")})
    return validate(result)


def validate(rows):
    if not isinstance(rows, list) or not len(PROJECTS) <= len(rows) <= 1000:
        raise ValueError("invalid project status count")
    names = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {
                "name", "branch", "head", "version", "version_path", "release", "archived"}:
            raise ValueError("invalid project status fields")
        name, branch, head = row["name"], row["branch"], row["head"]
        if (not isinstance(name, str) or not NAME.fullmatch(name) or name == OWNER
                or not isinstance(branch, str) or not BRANCH.fullmatch(branch) or ".." in branch
                or not isinstance(head, str) or not SHA.fullmatch(head)
                or type(row["archived"]) is not bool):
            raise ValueError("invalid repository identity")
        path, version = row["version_path"], row["version"]
        if (name in VERSION_FILES and path != VERSION_FILES[name]
                or name not in VERSION_FILES and path not in (None, "VERSION", "package.json", "pyproject.toml")):
            raise ValueError("unexpected version source")
        if path is None:
            if version is not None:
                raise ValueError("unexpected version")
        elif not isinstance(version, str) or len(version) > 64 or not VERSION.fullmatch(version):
            raise ValueError("invalid version")
        release = row["release"]
        if release is not None:
            if not isinstance(release, dict) or set(release) != {"tag", "published_at"}:
                raise ValueError("invalid release fields")
            tag, stamp = release["tag"], release["published_at"]
            if not isinstance(tag, str) or not TAG.fullmatch(tag) or not isinstance(stamp, str) or not STAMP.fullmatch(stamp):
                raise ValueError("invalid release")
            datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        names.append(name)
    if (len({n.casefold() for n in names}) != len(names) or names[:len(PROJECTS)] != list(PROJECTS)
            or names[len(PROJECTS):] != sorted(names[len(PROJECTS):], key=str.casefold)):
        raise ValueError("duplicate or unordered repositories")
    return rows


def source_url(row):
    base = f"https://github.com/{OWNER}/{row['name']}"
    return (base + f"/blob/{row['head']}/{row['version_path']}" if row["version_path"]
            else base + f"/tree/{row['head']}")


def render(rows, ru):
    validate(rows)
    title = "# Актуальное состояние проектов" if ru else "# Current project state"
    switch = "**Русский** · [English](PROJECT-STATUS.en.md)" if ru else "[Русский](PROJECT-STATUS.md) · **English**"
    intro = ("Автоматический снимок публичных репозиториев. Версия исходников и последний стабильный GitHub Release могут различаться. Коммит фиксирует проверенный источник, дата обновления не доказывает личный вклад."
             if ru else "Automatically generated public repository snapshot. Source versions and the latest stable GitHub Release may differ. The commit pins the source; repository activity does not establish personal contribution.")
    lines = [title, "", switch, "", intro, "", "| Проект | Версия исходников | Последний стабильный релиз | Источник |" if ru else
             "| Project | Source version | Latest stable release | Source |", "| --- | --- | --- | --- |"]
    for row in rows:
        name, release = row["name"], row["release"]
        label = "21%" if name == "21percent" else name
        url = f"https://github.com/{OWNER}/{name}"
        version = row["version"] or ("Не указан" if ru else "Unspecified")
        rel = (f"[{release['tag']}]({release_url(name, release['tag'])}) · {release['published_at'][:10]}"
               if release else ("Нет" if ru else "None"))
        archived = (" · архив" if ru else " · archived") if row["archived"] else ""
        lines.append(f"| [{label}]({url}){archived} | {version} | {rel} | [{row['head'][:12]}]({source_url(row)}) |")
    lines.extend(["", "[Полное портфолио](PORTFOLIO.md)" if ru else "[Full portfolio](PORTFOLIO.en.md)", ""])
    return "\n".join(lines)


START = "<!-- project-status:start -->"
END = "<!-- project-status:end -->"


def portfolio_block(rows, ru):
    validate(rows)
    # The full page also lists newly discovered repositories.
    featured = rows[:len(PROJECTS)]
    table = [line for line in render(featured, ru).splitlines() if line.startswith("|")]
    label = "**Текущее состояние витрины**" if ru else "**Current showcase state**"
    return "\n".join([START, label, "", *table, "", END])


def replace_portfolio(text, rows, ru):
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError("invalid project status markers")
    before, tail = text.split(START)
    if END not in tail:
        raise ValueError("invalid project status marker order")
    _, after = tail.split(END)
    return before + portfolio_block(rows, ru) + after


def prepare(root, rows):
    root = root.resolve()
    updates = {SNAPSHOT: json.dumps(validate(rows), ensure_ascii=False, indent=2) + "\n"}
    updates.update({name: render(rows, ru) for name, ru in PAGES})
    for name in updates:
        safe_file(root, name)
    return updates


def check(root):
    root = root.resolve()
    rows = json.loads(safe_file(root, SNAPSHOT).read_text(encoding="utf-8"))
    for name, value in prepare(root, rows).items():
        if safe_file(root, name).read_text(encoding="utf-8") != value:
            raise ValueError("stale project status")
    for name, ru in (("PORTFOLIO.md", True), ("PORTFOLIO.en.md", False)):
        text = safe_file(root, name).read_text(encoding="utf-8")
        if replace_portfolio(text, rows, ru) != text:
            raise ValueError("stale portfolio project status")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--observe", action="store_true", help="Read current public GitHub data without writing")
    args = parser.parse_args()
    try:
        if args.observe:
            rows = collect(token=os.environ.get("PUBLIC_API_TOKEN"))
            print(f"Live public project status: {len(rows)} repositories; PASS")
        else:
            print(f"Project status: {len(check(args.root))} public repositories; PASS")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Project status: FAIL ({type(exc).__name__})")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
