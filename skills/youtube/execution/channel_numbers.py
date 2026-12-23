"""
Work out each channel's own normal from files that fetch_channel_data.py printed.

Gives the median views for each format and how far every video lies from it. Makes no
request and needs no key. Titles are left out, so the result holds no text by strangers.
"""

import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils.common import Parser, emit, load_state, start

MIN_AGE_DAYS = 30  # younger videos are still collecting views
MIN_VIDEOS = 5     # fewer give no usable median
SHORT_SECONDS = 180
DURATION = re.compile(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?")


def seconds(duration):
    """Return the length in seconds, or None when there is none (live or planned)."""
    match = DURATION.fullmatch(duration or "")
    if not match:
        return None
    parts = [int(part or 0) for part in match.groups()]
    return parts[0] * 86400 + parts[1] * 3600 + parts[2] * 60 + parts[3] or None


def format_name(length):
    if length is None:
        return "no_length"
    return "up_to_3_minutes" if length <= SHORT_SECONDS else "longer_than_3_minutes"


def describe(videos, now):
    """Return the numbers of one format of one channel."""
    rows = []
    for video in videos:
        date = video["published_at"]
        age = (now - datetime.fromisoformat(date.replace("Z", "+00:00"))).days if date else None
        rows.append({"video_id": video["video_id"], "published": date and date[:10],
                     "age_days": age, "length_seconds": seconds(video["duration"]),
                     "views": video["views"], "times_median": None})
    settled = [row for row in rows if (row["age_days"] or 0) >= MIN_AGE_DAYS and row["views"] is not None]
    middle = median(row["views"] for row in settled) if len(settled) >= MIN_VIDEOS else None
    if middle:
        for row in settled:
            row["times_median"] = round(row["views"] / middle, 1)
    rows.sort(key=lambda row: -1 if row["views"] is None else row["views"], reverse=True)
    return {"videos": len(rows), "published_in_90_days": sum(row["age_days"] is not None and row["age_days"] < 90 for row in rows),
            "median_views": middle, "median_from": len(settled), "rows": rows}


def main():
    start()
    parser = Parser("Work out median views and outliers from saved channel files.")
    parser.add_argument("files", nargs="+", metavar="FILE",
                        help="output of fetch_channel_data.py; not of a search, which holds only hits")
    args = parser.parse_args()

    now = datetime.now(timezone.utc)
    channels = []
    for name in args.files:
        data = load_state(Path(name))
        if not data or not isinstance(data.get("channel"), dict):
            parser.error(f"{name} is not a saved result of fetch_channel_data.py")
        groups = {}
        try:
            for video in data["videos"]:
                groups.setdefault(format_name(seconds(video["duration"])), []).append(video)
            formats = {key: describe(videos, now) for key, videos in groups.items()}
        except (AttributeError, KeyError, TypeError, ValueError):
            parser.error(f"{name} is damaged or was made by an older version; fetch it again")
        channels.append({"file": name, "channel_id": data["channel"].get("channel_id"),
                         "subscriber_count": data["channel"].get("subscriber_count"),
                         "returned": data.get("returned"), "more_available": data.get("more_available"),
                         "formats": formats})
    emit({"channels": channels, "notes": [
        f"The median uses videos that are at least {MIN_AGE_DAYS} days old, and needs {MIN_VIDEOS} of them.",
        "null means not available, not zero.",
        "Videos of up to 3 minutes are mostly Shorts, but the data does not show the shape.",
        "What counts as a view changed between 2026-08-24 and 2026-08-27, and on 2026-11-16."]})


if __name__ == "__main__":
    main()
