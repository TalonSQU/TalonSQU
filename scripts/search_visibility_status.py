"""Read-only sitemap and page observations, never live indexing tests.

Google reports its index snapshot; Bing reports feed and crawl metadata.
Only allowlisted fields leave the adapters; other URLs and raw payloads do not.
"""
from datetime import datetime, timedelta, timezone
import re
from urllib.parse import quote, urlencode

from search_visibility import (
    BING_SITE, GOOGLE_SITE, PAGES, MAX_COUNT, InvalidObservation,
    _timestamp, _require,
)
from search_visibility_api import (
    _GOOGLE, _BING, _enable, _read, google_property, bing_property,
)

SITEMAP = GOOGLE_SITE + "sitemap.xml"
_INSPECT = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
_RFC3339 = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,9})?(?:Z|[+-][0-9]{2}:[0-9]{2})")
_BING_TIME = re.compile(r"/Date\((-?[0-9]{1,15})([+-])([0-9]{2})([0-9]{2})\)/")


def _object(value):
    _require(type(value) is dict and "error" not in value and "ErrorCode" not in value,
             "MALFORMED_STATUS")
    return value


def _integer(value):
    if value is None:
        return None
    if type(value) is str and re.fullmatch(r"[0-9]{1,16}", value):
        value = int(value)
    _require(type(value) is int and 0 <= value <= MAX_COUNT, "INVALID_STATUS_COUNT")
    return value


def _flag(value):
    _require(value is None or type(value) is bool, "INVALID_STATUS_FLAG")
    return value


def _enum(value, allowed):
    if value is None:
        return "UNKNOWN"
    _require(type(value) is str, "INVALID_STATUS_ENUM")
    return value if value in allowed else "UNKNOWN"


def _rfc_time(value):
    if value is None:
        return None
    _require(type(value) is str and _RFC3339.fullmatch(value) is not None,
             "INVALID_STATUS_TIME")
    try:
        # Retain provider precision after calendar/time validation.
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise InvalidObservation("INVALID_STATUS_TIME") from None
    return value


def _bing_time(value):
    if value is None:
        return None
    _require(type(value) is str, "INVALID_STATUS_TIME")
    match = _BING_TIME.fullmatch(value)
    _require(match is not None, "INVALID_STATUS_TIME")
    millis, sign, hours, minutes = match.groups()
    h, m = int(hours), int(minutes)
    _require(h <= 14 and m < 60 and (h < 14 or m == 0), "INVALID_STATUS_TIME")
    offset = timedelta(hours=h, minutes=m) * (-1 if sign == "-" else 1)
    try:
        return (datetime(1970, 1, 1, tzinfo=timezone.utc) +
                timedelta(milliseconds=int(millis))).astimezone(timezone(offset)).isoformat()
    except (ValueError, OverflowError):
        raise InvalidObservation("INVALID_STATUS_TIME") from None


def google_sitemap(payload):
    row = _object(payload)
    _require(row.get("path") == SITEMAP, "WRONG_SITEMAP")
    pending = _flag(row.get("isPending"))
    contents = row.get("contents", [])
    _require(type(contents) is list and len(contents) <= 32, "MALFORMED_STATUS")
    web = []
    for item in contents:
        item = _object(item)
        if item.get("type") == "web":
            web.append(_integer(item.get("submitted")))
    _require(len(web) <= 1, "AMBIGUOUS_SITEMAP")
    return {"url": SITEMAP, "pending": pending,
            "errors": _integer(row.get("errors")), "warnings": _integer(row.get("warnings")),
            "last_downloaded": _rfc_time(row.get("lastDownloaded")),
            "web_submitted": web[0] if web else None,
            "index_membership": "NOT_DETERMINED"}


def google_page(page, payload):
    _require(page in PAGES, "WRONG_PAGE")
    result = _object(_object(payload).get("inspectionResult"))
    index = result.get("indexStatusResult")
    if index is None:
        return {"url": page, "observation": "INDEX_SNAPSHOT", "verdict": "UNKNOWN",
                "last_crawl": None, "canonical_match": None}
    index = _object(index)
    canonical = index.get("googleCanonical")
    _require(canonical is None or type(canonical) is str, "MALFORMED_STATUS")
    return {"url": page, "observation": "INDEX_SNAPSHOT",
            "verdict": _enum(index.get("verdict"), ("PASS", "PARTIAL", "FAIL", "NEUTRAL", "VERDICT_UNSPECIFIED")),
            "last_crawl": _rfc_time(index.get("lastCrawlTime")),
            "canonical_match": None if canonical is None else canonical == page}


def bing_sitemap(payload):
    rows = _object(payload).get("d")
    _require(type(rows) is list and len(rows) <= 10000, "MALFORMED_STATUS")
    matches = []
    for item in rows:
        item = _object(item)
        _require(type(item.get("Url")) is str, "MALFORMED_STATUS")
        if item["Url"] == SITEMAP:
            matches.append(item)
    _require(len(matches) <= 1, "AMBIGUOUS_SITEMAP")
    if not matches:
        return {"url": SITEMAP, "status": "NOT_RETURNED", "last_crawled": None,
                "url_count": None, "index_membership": "NOT_DETERMINED"}
    row = matches[0]
    return {"url": SITEMAP, "status": _enum(row.get("Status"), ("Success", "Pending", "Processing", "Error", "Failed")),
            "last_crawled": _bing_time(row.get("LastCrawled")),
            "url_count": _integer(row.get("UrlCount")), "index_membership": "NOT_DETERMINED"}


def bing_page(page, payload):
    _require(page in PAGES, "WRONG_PAGE")
    row = _object(_object(payload).get("d"))
    _require(row.get("Url") == page, "WRONG_PAGE")
    status = _integer(row.get("HttpStatus"))
    _require(status is None or status == 0 or 100 <= status <= 599, "INVALID_HTTP_STATUS")
    return {"url": page, "observation": "CRAWL_METADATA",
            "index_membership": "NOT_DETERMINED", "http_status": status or None,
            "is_page": _flag(row.get("IsPage")),
            "last_crawl": _bing_time(row.get("LastCrawledDate"))}


def read_google_status(token, collected_at, *, live=False):
    _enable(live, token)
    stamp = _timestamp(collected_at)
    google_property(_read("google", _GOOGLE, token))
    sitemap = google_sitemap(_read("google", _GOOGLE + "/sitemaps/" +
                                   quote(SITEMAP, safe=""), token))
    pages = [google_page(page, _read("google", _INSPECT, token,
             {"inspectionUrl": page, "siteUrl": GOOGLE_SITE, "languageCode": "en-US"}))
             for page in PAGES]
    return {"provider": "google", "site": GOOGLE_SITE, "collected_at": stamp,
            "freshness": "NOT_VERIFIED", "sitemap": sitemap, "pages": pages}


def read_bing_status(token, collected_at, *, live=False):
    _enable(live, token)
    stamp = _timestamp(collected_at)
    bing_property(_read("bing", _BING + "GetUserSites", token))
    sitemap = bing_sitemap(_read("bing", _BING + "GetFeeds?" +
                                 urlencode({"siteUrl": BING_SITE}), token))
    pages = [bing_page(page, _read("bing", _BING + "GetUrlInfo?" +
             urlencode({"siteUrl": BING_SITE, "url": page}), token)) for page in PAGES]
    return {"provider": "bing", "site": BING_SITE, "collected_at": stamp,
            "freshness": "NOT_VERIFIED", "sitemap": sitemap, "pages": pages}
