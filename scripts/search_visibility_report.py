"""Independent private report candidates; no persistence, printing or scheduling.

The previous report must come from this module or trusted private storage.
This is not a deserializer or a security boundary for untrusted saved data.
All timestamps are caller-supplied; provider freshness remains unverified.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone

from search_visibility import (
    BING_SITE, GOOGLE_SITE, InvalidObservation, _day, _timestamp,
)
from search_visibility_api import ReadFailure, read_bing, read_google
from search_visibility_status import read_bing_status, read_google_status

PROVIDERS = {"google": GOOGLE_SITE, "bing": BING_SITE}
WINDOWS = (7, 28)
# Daily collection is proposed, not scheduled. Exceeding this age is stale.
STALE_AFTER_SECONDS = 36 * 3600
_FAILURES = frozenset({
    "INVALID_ACCESS_TOKEN", "WRONG_SITE", "WRONG_OR_AMBIGUOUS_SITE",
    "PROPERTY_NOT_VERIFIED", "MALFORMED_PROPERTY", "AUTH_REJECTED",
    "FORBIDDEN", "RATE_LIMITED", "SERVER_ERROR", "REDIRECT_REJECTED",
    "HTTP_REJECTED", "RESPONSE_UNVALIDATED", "TRANSPORT_FAILED",
    "UNEXPECTED_CONTENT_TYPE", "RESPONSE_TOO_LARGE", "MALFORMED_JSON",
})


def _window(end, days):
    try:
        start = _day(end) - timedelta(days=days - 1)
    except OverflowError:
        raise InvalidObservation("INVALID_PERIOD") from None
    return {"start": start.isoformat(), "end": end}


def _prior(previous, provider, now):
    if previous is None:
        return None, None
    if (type(previous) is not dict or previous.get("schema") != 1
            or previous.get("provider") != provider
            or previous.get("site") != PROVIDERS[provider]):
        raise InvalidObservation("INVALID_PREVIOUS_REPORT")
    data = previous.get("last_success")
    if data is None:
        return None, None
    if type(data) is not dict:
        raise InvalidObservation("INVALID_PREVIOUS_REPORT")
    try:
        stamp = datetime.fromisoformat(data["collected_at"])
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError
        age = (now - stamp).total_seconds()
    except (ValueError, TypeError, KeyError, OverflowError):
        raise InvalidObservation("INVALID_PREVIOUS_REPORT") from None
    if age < 0:
        raise InvalidObservation("INVALID_PREVIOUS_REPORT")
    # Keep the original period, data and timestamp, not today's labels.
    return deepcopy(data), int(age)


def collect_provider(provider, token, end, collected_at, *, previous=None, live=False):
    """Attempt a whole provider snapshot. Never replace a successful snapshot
    with a partial failure. Valid EMPTY/PARTIAL observations remain observations,
    not proof of final provider data. No automatic retries.
    """
    if live is not True:
        raise ReadFailure("LIVE_NOT_ENABLED")
    if provider not in PROVIDERS:
        raise InvalidObservation("UNKNOWN_PROVIDER")
    stamp = _timestamp(collected_at)
    now = collected_at.astimezone(timezone.utc)
    if _day(end) > now.date():
        raise InvalidObservation("INVALID_PERIOD")
    windows = {str(n): _window(end, n) for n in WINDOWS}
    last, age = _prior(previous, provider, now)
    traffic, status = ((read_google, read_google_status) if provider == "google"
                       else (read_bing, read_bing_status))
    record = {"schema": 1, "provider": provider, "site": PROVIDERS[provider],
              "attempted_at": stamp, "requested_windows": windows,
              "last_success": last, "age_seconds": age,
              "state": "STALE" if last is not None else "UNAVAILABLE",
              "provider_freshness": "NOT_VERIFIED", "error": None,
              "retry_eligible": False}
    try:
        observed = {key: traffic(token, dates["start"], dates["end"],
                                  collected_at, live=True)
                    for key, dates in windows.items()}
        page_status = status(token, collected_at, live=True)
    except ReadFailure as exc:
        # Keep only fixed codes; never serialize exception text or raw payloads.
        code = str(exc)
        record["error"] = code if code in _FAILURES else "READ_FAILED"
        record["retry_eligible"] = code in ("RATE_LIMITED", "SERVER_ERROR") and exc.eligible is True
        return record
    except InvalidObservation:
        record["error"] = "INVALID_OBSERVATION"
        return record
    record.update(state="OBSERVED", age_seconds=0,
                  last_success={"collected_at": stamp, "windows": deepcopy(windows),
                                "traffic": observed, "status": page_status})
    return record


def report_state(record, now):
    """Age assessment for a trusted private report, without changing its bytes."""
    _timestamp(now)
    if type(record) is not dict or record.get("provider") not in PROVIDERS:
        raise InvalidObservation("INVALID_PREVIOUS_REPORT")
    last, age = _prior(record, record["provider"], now.astimezone(timezone.utc))
    if last is None:
        return {"state": "UNAVAILABLE", "age_seconds": None}
    state = record.get("state")
    if state not in ("OBSERVED", "STALE"):
        raise InvalidObservation("INVALID_PREVIOUS_REPORT")
    return {"state": "STALE" if state == "STALE" or age >= STALE_AFTER_SECONDS else "OBSERVED",
            "age_seconds": age}


def collect_reports(tokens, end_dates, collected_at, *, previous=None, live=False):
    """Two independent reads. Caller chooses provider-specific complete periods.
    No shared totals; no network unless explicitly enabled.
    """
    if live is not True:
        raise ReadFailure("LIVE_NOT_ENABLED")
    if type(tokens) is not dict or type(end_dates) is not dict:
        raise InvalidObservation("INVALID_REPORT_INPUT")
    if previous is not None and type(previous) is not dict:
        raise InvalidObservation("INVALID_PREVIOUS_REPORT")
    # Preflight both periods and trusted prior identities before network access.
    _timestamp(collected_at)
    now = collected_at.astimezone(timezone.utc)
    for provider in PROVIDERS:
        end = end_dates.get(provider)
        if _day(end) > now.date():
            raise InvalidObservation("INVALID_PERIOD")
        _window(end, 28)
        _prior((previous or {}).get(provider), provider, now)
    return {provider: collect_provider(
                provider, tokens.get(provider), end_dates[provider], collected_at,
                previous=(previous or {}).get(provider), live=True)
            for provider in PROVIDERS}
