"""Read-only Pages deployment and public manifest observations; never a release gate."""
import argparse
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

from build_website import OUTPUTS, PUBLIC
from public_stats import NoRedirect

API = "https://api.github.com/repos/TalonSQU/TalonSQU/pages/deployments/"
LIMIT = 16_384
STATUSES = {
    "succeed", "deployment_failed", "deployment_content_failed",
    "deployment_cancelled", "deployment_lost", "deployment_attempt_error",
    "unknown_status", "not_found", "queued", "pending", "in_progress",
}


def is_hex(value, length):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{%d}" % length, value) is not None


def get_json(opener, url, token=None):
    headers = {"User-Agent": "TalonSQU-pages-diagnostics", "Accept": "application/json",
               "Cache-Control": "no-cache"}
    if token:
        if not url.startswith(API):
            raise ValueError("unexpected token destination")
        headers["Authorization"] = "Bearer " + token
    req = Request(url, headers=headers, method="GET")
    with opener.open(req, timeout=15) as response:
        if response.status != 200:
            raise ValueError("unexpected HTTP status")
        raw = response.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("response too large")
    result = json.loads(raw)
    if not isinstance(result, dict):
        raise ValueError("unexpected response shape")
    return result


def observe(opener, deployment_sha, source, token=None):
    if not is_hex(deployment_sha, 40) or not is_hex(source, 40):
        raise ValueError("expected exact commit SHAs")
    result = {"deployment_lookup_sha": deployment_sha, "expected_artifact_source": source}
    try:
        payload = get_json(opener, API + deployment_sha, token)
        status = payload.get("status")
        result["deployment_status"] = status if isinstance(status, str) and status in STATUSES else "UNRECOGNIZED"
    except HTTPError as exc:
        result["deployment_status"] = "UNVERIFIED"
        result["deployment_http_status"] = exc.code
    except (OSError, ValueError, TypeError):
        result["deployment_status"] = "UNVERIFIED"

    try:
        manifest = get_json(opener, PUBLIC + "build.json")  # Never pass API credentials to Pages.
        files = manifest.get("files")
        published = manifest.get("source")
        if (set(manifest) != {"source", "files"} or not is_hex(published, 40)
                or not isinstance(files, dict) or set(files) != OUTPUTS - {"build.json"}
                or not all(is_hex(value, 64) for value in files.values())):
            raise ValueError("invalid manifest")
        result["advertised_source"] = published
        result["manifest_status"] = "SOURCE_MATCH" if published == source else "SOURCE_DIFFERS"
    except HTTPError as exc:
        result["manifest_status"] = "UNVERIFIED"
        result["manifest_http_status"] = exc.code
    except (OSError, ValueError, TypeError):
        result["manifest_status"] = "UNVERIFIED"
    result["published_bytes_verified"] = False
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deployment-sha", required=True)
    parser.add_argument("--source", required=True)
    args = parser.parse_args()
    opener = build_opener(ProxyHandler({}), NoRedirect())
    try:
        result = observe(opener, args.deployment_sha, args.source, os.environ.get("PAGES_READ_TOKEN"))
    except ValueError:
        print("Pages diagnostics: invalid input")
        return 2
    print(json.dumps(result, sort_keys=True))
    # This job only records observations. A failed deployment remains a failure.
    return 1 if result["deployment_status"] in {"UNVERIFIED", "UNRECOGNIZED"} or result["manifest_status"] == "UNVERIFIED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
