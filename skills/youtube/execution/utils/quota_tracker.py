"""
Count YouTube Data API calls for today, so that a run can stop before the limit.

Google gives a project three separate daily limits, reset at midnight Pacific Time:
100 search.list calls, 100 videos.insert calls, and 10,000 units for everything else.
Source: https://developers.google.com/youtube/v3/determine_quota_cost (read 2026-12-22)

This is a local count of what these scripts sent. Google Cloud console has the real one.
A project with other limits sets YOUTUBE_QUOTA_SEARCH, YOUTUBE_QUOTA_INSERT or YOUTUBE_QUOTA_UNITS.
"""

import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

sys.dont_write_bytecode = True  # leave nothing in the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from utils.common import (
    TMP_DIR, Parser, emit, fail, load_state, notice, positive_int, save_state, start,
)

DEFAULT_LIMITS = {"search": 100, "insert": 100, "units": 10000}
WARN_PERCENT = 80

# Operation: (which limit it counts against, cost of one request)
OPERATIONS = {
    "search.list": ("search", 1),
    "videos.insert": ("insert", 1),
    "videos.list": ("units", 1),
    "channels.list": ("units", 1),
    "playlistItems.list": ("units", 1),
    "playlists.list": ("units", 1),
    "commentThreads.list": ("units", 1),
    "captions.list": ("units", 50),
}


def read_limits():
    """Return the limits, and the variables whose value cannot be used."""
    limits, unusable = dict(DEFAULT_LIMITS), []
    for name in limits:
        variable = f"YOUTUBE_QUOTA_{name.upper()}"
        if value := os.environ.get(variable):
            if value.isascii() and value.isdigit() and int(value) > 0:
                limits[name] = int(value)
            else:
                unusable.append(variable)
    return limits, unusable


LIMITS, UNUSABLE = read_limits()


def pacific_now(utc_now=None):
    """Return (Pacific time, warning). Without time zone data it uses UTC-8 and says so."""
    utc_now = utc_now or datetime.now(timezone.utc)
    try:
        return utc_now.astimezone(ZoneInfo("America/Los_Angeles")), None
    except ZoneInfoNotFoundError:
        return utc_now.astimezone(timezone(timedelta(hours=-8))), (
            "No time zone data on this system, so the day may switch one hour late in "
            "summer. Installing the Python package tzdata fixes it.")


def _load():
    """Return (path, date, requests per operation, time zone warning) for today.

    Files of older versions hold the same "operations" list, so they still load.
    """
    now, warning = pacific_now()
    date = now.strftime("%Y-%m-%d")
    path = TMP_DIR / f"youtube_quota_{date}.json"
    saved = (load_state(path) or {}).get("operations")
    operations = {name: count for name, count in (saved if isinstance(saved, dict) else {}).items()
                  if name in OPERATIONS and type(count) is int and count > 0}
    return path, date, operations, warning


def _counters(operations):
    used = dict.fromkeys(LIMITS, 0)
    for name, count in operations.items():
        counter, cost = OPERATIONS[name]
        used[counter] += cost * count
    return {name: {"used": used[name], "limit": limit, "remaining": max(limit - used[name], 0)}
            for name, limit in LIMITS.items()}


def _save(path, date, operations):
    save_state(path, {"date": date, "consumed": _counters(operations)["units"]["used"],
                      "operations": operations})


def _warnings(counters, extra=None):
    found = [f"{name}: {c['used']} of {c['limit']} used today" for name, c in counters.items()
             if c["used"] * 100 >= c["limit"] * WARN_PERCENT]
    found += [f"{variable} is not a whole number above 0, so the default limit is used" for variable in UNUSABLE]
    if extra:
        found.append(extra)
    return {"warning": ". ".join(found)} if found else {}


def _unknown(operation):
    return {"error": f"Unknown operation '{operation}'",
            "next_step": "Use one of: " + ", ".join(sorted(OPERATIONS))}


def _too_much(operation, count, counter, state):
    return {
        "error": f"{operation} x {count} needs {OPERATIONS[operation][1] * count} of the "
                 f"'{counter}' limit, but {state['remaining']} of {state['limit']} are left today",
        "next_step": "Ask for less, or wait for the reset at midnight Pacific Time.",
    }


def check_quota(operation=None, count=1):
    """Report today's counters, and whether an operation still fits."""
    if operation and operation not in OPERATIONS:
        return {**_unknown(operation), "can_execute": False}
    _, date, operations, zone_warning = _load()
    counters = _counters(operations)
    units = counters["units"]
    result = {
        "date": date,
        "resets": "midnight Pacific Time",
        "counters": counters,
        "consumed": units["used"],
        "remaining": units["remaining"],
        "daily_quota": units["limit"],
        "used_percent": round(units["used"] / units["limit"] * 100, 1),
        "note": "Local count of requests from these scripts only.",
        **_warnings(counters, zone_warning),
    }
    if operation:
        counter, cost = OPERATIONS[operation]
        result.update(operation=operation, operation_cost=cost * count, counter=counter,
                      can_execute=cost * count <= counters[counter]["remaining"])
        if not result["can_execute"]:
            result.update(_too_much(operation, count, counter, counters[counter]))
    return result


def consume_quota(operation, count=1):
    """Record requests. Refuses, without recording, when they do not fit in today's limit."""
    if operation not in OPERATIONS:
        return _unknown(operation)
    path, date, operations, zone_warning = _load()
    counter, cost = OPERATIONS[operation]
    state = _counters(operations)[counter]
    if cost * count > state["remaining"]:
        return {**_too_much(operation, count, counter, state), "remaining": state["remaining"]}
    operations[operation] = operations.get(operation, 0) + count
    _save(path, date, operations)
    counters = _counters(operations)
    return {"operation": operation, "counter": counter, "units_consumed": cost * count,
            "remaining": counters[counter]["remaining"], **_warnings(counters, zone_warning)}


class Calls:
    """Send Data API requests and count each one once, as Google does."""

    def __init__(self):
        self.used = dict.fromkeys(LIMITS, 0)

    def execute(self, request, operation):
        answered = True
        try:
            return request.execute()
        except Exception as e:
            # Google also counts refused requests. One that got no answer is not counted.
            answered = hasattr(e, "resp")
            raise
        finally:
            if answered:
                path, date, operations, _ = _load()
                operations[operation] = operations.get(operation, 0) + 1
                _save(path, date, operations)
                counter, cost = OPERATIONS[operation]
                self.used[counter] += cost

    def summary(self):
        return {"quota_consumed": self.used["units"], "search_calls_used": self.used["search"]}


def require(operation, count):
    """Stop the script when today's limit has no room for these requests."""
    state = check_quota(operation, count)
    if not state["can_execute"]:
        fail(state["error"], state["next_step"])
    if "warning" in state:
        notice(warning=state["warning"])
    return state


def reset_quota():
    """Set today's local count back to zero. Google's own count does not change."""
    path, date, _, _ = _load()
    _save(path, date, {})
    return {"status": "reset", "date": date, "consumed": 0}


def main():
    start()
    parser = Parser("Show or change today's local count of YouTube Data API use.")
    parser.add_argument("--check", action="store_true", help="show the three counters")
    parser.add_argument("--consume", metavar="OP", help="record an operation, for example search.list")
    parser.add_argument("--can-afford", metavar="OP", help="check whether an operation still fits today")
    parser.add_argument("--count", type=positive_int, default=1,
                        help="number of requests for --consume and --can-afford (default: 1)")
    parser.add_argument("--reset", action="store_true",
                        help="set the local count to zero; Google's count does not change")
    args = parser.parse_args()

    if args.reset:
        result = reset_quota()
    elif args.consume:
        result = consume_quota(args.consume, args.count)
    elif args.can_afford:
        result = check_quota(args.can_afford, args.count)
    elif args.check:
        result = check_quota()
    else:
        parser.error("choose --check, --consume, --can-afford or --reset")

    if "error" in result:
        notice(**result)
        sys.exit(1)
    emit(result)


if __name__ == "__main__":
    main()
