"""Offline search-visibility adapters. No transport, secrets, file I/O or live acceptance.

Inputs are supplied observations, not proof of authorized property or freshness.
Google: finalized web/overall query (no dimensions); Bing: documented daily
RankAndTrafficStats JSON envelope, all verticals. Never combine providers.
"""
from datetime import date, datetime, timedelta, timezone
import math
import re

GOOGLE_SITE = "https://talonsqu.github.io/TalonSQU/"
BING_SITE = "https://talonsqu.github.io/TalonSQU"
PAGES = (GOOGLE_SITE, GOOGLE_SITE + "en.html")
# Counts may be represented as doubles in Google's response.
MAX_COUNT = 2**53 - 1
_BING_DATE = re.compile(r"/Date\((-?[0-9]{1,15})([+-])([0-9]{2})([0-9]{2})\)/")


class InvalidObservation(ValueError):
    """Fixed diagnostic codes only; never include private payload fields."""


def _require(ok, code):
    if not ok:
        raise InvalidObservation(code)


def _day(value):
    _require(type(value) is str, "INVALID_PERIOD")
    try:
        result = date.fromisoformat(value)
    except ValueError:
        raise InvalidObservation("INVALID_PERIOD") from None
    _require(result.isoformat() == value, "INVALID_PERIOD")
    return result


def _period(start, end):
    first, last = _day(start), _day(end)
    _require(0 <= (last - first).days < 28, "INVALID_PERIOD")
    return first, last


def _scope(provider, site, page=None):
    if provider == "google":
        _require(site == GOOGLE_SITE, "WRONG_SITE")
        _require(page is None or page in PAGES, "WRONG_PAGE")
    elif provider == "bing":
        _require(site == BING_SITE, "WRONG_SITE")
        _require(page is None, "WRONG_PAGE")
    else:
        raise InvalidObservation("UNKNOWN_PROVIDER")


def _timestamp(value):
    _require(type(value) is datetime and value.tzinfo is not None
             and value.utcoffset() is not None, "INVALID_COLLECTION_TIME")
    return value.astimezone(timezone.utc).isoformat()


def _count(value):
    _require(type(value) in (int, float), "INVALID_COUNT")
    _require(0 <= value <= MAX_COUNT and int(value) == value, "INVALID_COUNT")
    return int(value)


def _metrics(clicks, impressions):
    clicks, impressions = _count(clicks), _count(impressions)
    _require(clicks <= impressions, "INCONSISTENT_COUNTS")
    return {"clicks": clicks, "impressions": impressions,
            "ctr": clicks / impressions if impressions else None}


def google_query(site, start, end, page=None):
    """Build the exact approved request body, without performing a request."""
    _scope("google", site, page)
    _period(start, end)
    body = {"startDate": start, "endDate": end, "type": "web",
            "scope": "overall", "dataState": "final",
            "aggregationType": "byProperty" if page is None else "auto",
            "dimensions": [], "rowLimit": 2, "startRow": 0}
    if page is not None:
        body["dimensionFilterGroups"] = [{"groupType": "and", "filters": [
            {"dimension": "page", "operator": "equals", "expression": page}]}]
    return body


def google_observation(site, start, end, collected_at, payload, page=None):
    """Normalize one aggregate response; never sum grouped rows."""
    google_query(site, start, end, page)
    collected = _timestamp(collected_at)
    _require(type(payload) is dict and "error" not in payload
             and not payload.get("metadata"), "MALFORMED_GOOGLE")
    expected = "byProperty" if page is None else "byPage"
    _require(payload.get("responseAggregationType") == expected,
             "WRONG_AGGREGATION")
    rows = payload.get("rows", [])
    _require(type(rows) is list and len(rows) <= 1, "MALFORMED_GOOGLE")
    report = {"provider": "google", "site": site, "page": page,
              "start": start, "end": end, "timezone": "America/Los_Angeles",
              "collected_at": collected, "search_type": "web", "scope": "overall",
              "requested_data_state": "final", "aggregation": expected,
              "freshness": "NOT_VERIFIED", "metrics": None,
              "status": "EMPTY" if not rows else "OBSERVED"}
    if rows:
        row = rows[0]
        _require(type(row) is dict and row.get("keys", []) == [],
                 "MALFORMED_GOOGLE")
        metrics = _metrics(row.get("clicks"), row.get("impressions"))
        position = row.get("position")
        if metrics["impressions"]:
            _require(type(position) in (int, float) and 1 <= position <= MAX_COUNT
                     and math.isfinite(position), "INVALID_POSITION")
        else:
            position = None
        metrics["position"] = position
        report["metrics"] = metrics
    return report


def _bing_day(value):
    _require(type(value) is str, "INVALID_BING_DATE")
    match = _BING_DATE.fullmatch(value)
    _require(match is not None, "INVALID_BING_DATE")
    millis, sign, hours, minutes = match.groups()
    h, m = int(hours), int(minutes)
    _require(h <= 14 and m < 60 and (h < 14 or m == 0),
             "INVALID_BING_DATE")
    offset = timedelta(hours=h, minutes=m)
    if sign == "-":
        offset = -offset
    try:
        observed = (datetime(1970, 1, 1, tzinfo=timezone.utc)
                    + timedelta(milliseconds=int(millis))).astimezone(timezone(offset))
    except (ValueError, OverflowError):
        raise InvalidObservation("INVALID_BING_DATE") from None
    _require(observed.time().isoformat() == "00:00:00", "INVALID_BING_DATE")
    return observed.date(), observed.strftime("%z")


def bing_observation(site, start, end, collected_at, payload):
    """Keep dated observations and offsets; missing days are not zero.

    Full date coverage is not proof of finalized data. The provider's date
    semantics must be reconciled in a live read before production use.
    """
    _scope("bing", site)
    first, last = _period(start, end)
    collected = _timestamp(collected_at)
    _require(type(payload) is dict and "ErrorCode" not in payload
             and "error" not in payload, "MALFORMED_BING")
    rows = payload.get("d")
    _require(type(rows) is list and len(rows) <= 3660, "MALFORMED_BING")
    seen, selected = set(), []
    for row in rows:
        _require(type(row) is dict and row.get("__type") in
                 (None, "RankAndTrafficStats:#Microsoft.Bing.Webmaster.Api"),
                 "MALFORMED_BING")
        day, offset = _bing_day(row.get("Date"))
        _require(day not in seen, "DUPLICATE_BING_DAY")
        seen.add(day)
        metrics = _metrics(row.get("Clicks"), row.get("Impressions"))
        if first <= day <= last:
            selected.append({"date": day.isoformat(), "offset": offset, **metrics})
    selected.sort(key=lambda row: row["date"])
    expected = (last - first).days + 1
    coverage = len(selected)
    return {"provider": "bing", "site": site, "start": start, "end": end,
            "timezone": "provider_offsets", "collected_at": collected,
            "search_type": "all_verticals", "freshness": "NOT_VERIFIED",
            "status": "EMPTY" if not selected else
                      "OBSERVED" if coverage == expected else "PARTIAL",
            "observed_days": coverage, "requested_days": expected,
            "daily": selected}


def classify_http(provider, status, *, bing_error_code=None):
    """Classify a supplied HTTP observation. No retry or response logging."""
    _require(provider in ("google", "bing"), "UNKNOWN_PROVIDER")
    _require(type(status) is int and 100 <= status <= 599, "INVALID_HTTP_STATUS")
    if status == 401 or (provider == "bing" and status == 400
                         and type(bing_error_code) is int and bing_error_code == 18):
        return "AUTH_REJECTED", False
    if status == 403:
        return "FORBIDDEN", False
    if status == 429:
        return "RATE_LIMITED", True
    if 500 <= status <= 599:
        return "SERVER_ERROR", True
    if 300 <= status <= 399:
        return "REDIRECT_REJECTED", False
    if status == 200:
        return "RESPONSE_UNVALIDATED", False
    return "HTTP_REJECTED", False
