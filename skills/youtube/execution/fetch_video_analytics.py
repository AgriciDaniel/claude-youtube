"""
Fetch private numbers for videos on the signed-in user's own channel (YouTube Analytics API).

Needs a Google sign-in, done once by the user with utils/youtube_auth.py --login. Numbers of
other channels are not available through any official API.
Sources, read 2026-12-22: https://developers.google.com/youtube/analytics/channel_reports
and https://developers.google.com/youtube/analytics/data_model
and https://developers.google.com/youtube/analytics/revision_history
"""

import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True  # leave nothing in the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils.common import Parser, emit, fail, notice, parse_video_id, positive_int, start
from utils.quota_tracker import Calls, pacific_now
from utils.youtube_auth import describe_api_error, get_oauth_credentials

DEFAULT_METRICS = [
    "engagedViews", "views", "estimatedMinutesWatched", "averageViewDuration",
    "averageViewPercentage", "subscribersGained", "subscribersLost", "likes", "shares", "comments",
]
TRAFFIC_METRICS = ["engagedViews", "views", "estimatedMinutesWatched"]
DAILY_METRICS = ["engagedViews", "views", "estimatedMinutesWatched", "likes", "subscribersGained"]

# The report per video must be sorted by one of these.
SORT_METRICS = ["views", "redViews", "estimatedMinutesWatched", "estimatedRedMinutesWatched",
                "subscribersGained", "subscribersLost"]
CLICK_METRICS = {"impressions", "impressionclickthroughrate"}
MONEY_METRICS = {"estimatedrevenue", "estimatedadrevenue", "grossrevenue", "cpm", "adimpressions",
                 "estimatedredpartnerrevenue", "monetizedplaybacks", "playbackbasedcpm"}
DELAY_DAYS = 3
MAX_VIDEOS = 200

NOTES = [
    f"The range ends {DELAY_DAYS} days ago, because YouTube needs 48 to 72 hours to process the data.",
    "Thumbnail impressions and click rate are not available here. Ask the user for them from "
    "YouTube Studio.",
    "Compare periods with engagedViews. What counts in views changed between 2026-08-24 and 2026-08-27, and on 2026-11-16.",
]


def query(service, channel_id, video_ids, dates, metrics, dimension, **options):
    """Run one report. Returns {"ok": True, "rows": [...]} or the error with "ok": False."""
    try:
        response = service.reports().query(
            ids=f"channel=={channel_id}",
            startDate=dates["start"],
            endDate=dates["end"],
            metrics=",".join(metrics),
            dimensions=dimension,
            filters=f"video=={','.join(video_ids)}",
            **options,
        ).execute()
    except Exception as e:
        return {"ok": False, **describe_api_error(e, "This report failed")}
    headers = [header["name"] for header in response.get("columnHeaders", [])]
    return {"ok": True, "rows": [dict(zip(headers, row)) for row in response.get("rows", [])]}


def parse_metrics(parser, text):
    """Return the metric names, or stop with the reason why one cannot be used."""
    if text is None:
        return DEFAULT_METRICS
    metrics = [name.strip() for name in text.split(",") if name.strip()]
    if not metrics or not all(re.fullmatch(r"[A-Za-z]+", name) for name in metrics):
        parser.error("--metrics needs names separated by commas, for example views,likes")
    names = {name.lower() for name in metrics}
    if names & CLICK_METRICS:
        parser.error("thumbnail impressions and click rate are not in this API; "
                     "ask the user for them from YouTube Studio")
    if names & MONEY_METRICS:
        parser.error("revenue metrics need a permission that this sign-in does not ask for; "
                     "ask the user for them from YouTube Studio")
    if not set(metrics) & set(SORT_METRICS):
        metrics.append("views")  # needed to sort the report
    return list(dict.fromkeys(metrics))


def main():
    start()
    parser = Parser("Fetch private numbers for videos on your own channel.")
    parser.add_argument("video_ids", nargs="+", metavar="video", help="video ID or address")
    parser.add_argument("--days", type=positive_int, default=28,
                        help="length of the range in days (default: 28)")
    parser.add_argument("--metrics", help="metric names separated by commas (default: standard set)")
    parser.add_argument("--traffic-sources", action="store_true",
                        help="add views by traffic source, all videos together")
    parser.add_argument("--daily", action="store_true",
                        help="add numbers per day, all videos together")
    args = parser.parse_with_ids(sys.argv[1:])

    video_ids = list(dict.fromkeys(parse_video_id(raw) for raw in args.video_ids))
    if None in video_ids:
        parser.error("each video must be an 11 character ID or a YouTube video address")
    if len(video_ids) > MAX_VIDEOS:
        parser.error(f"at most {MAX_VIDEOS} videos fit in one report")
    metrics = parse_metrics(parser, args.metrics)

    end = pacific_now()[0].date() - timedelta(days=DELAY_DAYS)
    try:
        begin = end - timedelta(days=args.days - 1)
    except OverflowError:
        parser.error("--days is too large")
    dates = {"start": begin.isoformat(), "end": end.isoformat(), "days": args.days}

    creds, error = get_oauth_credentials()
    if error:
        fail(**error)
    try:
        from googleapiclient.discovery import build
        service = build("youtubeAnalytics", "v2", credentials=creds)
        data_api = build("youtube", "v3", credentials=creds)
        answer = Calls().execute(data_api.channels().list(part="id", mine=True), "channels.list")
    except Exception as e:
        fail(**describe_api_error(e, "Failed to get the channel of this account"))
    if not answer.get("items"):
        fail("The signed-in Google account has no YouTube channel",
             "Sign in again with youtube_auth.py --login and choose the channel's account.")
    channel_id = answer["items"][0]["id"]

    sort = next(name for name in SORT_METRICS if name in metrics)
    reports = {"standard": query(service, channel_id, video_ids, dates, metrics, "video",
                                 sort=f"-{sort}", maxResults=MAX_VIDEOS)}
    if args.traffic_sources:
        reports["traffic_sources"] = query(service, channel_id, video_ids, dates,
                                           TRAFFIC_METRICS, "insightTrafficSourceType")
    if args.daily:
        reports["daily"] = query(service, channel_id, video_ids, dates, DAILY_METRICS, "day",
                                 sort="day")

    failed = [name for name, report in reports.items() if not report["ok"]]
    result = {
        "channel_id": channel_id,
        "video_ids": video_ids,
        "date_range": dates,
        "metrics": reports,
        "failed_reports": failed,
        "notes": NOTES,
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    if reports["standard"]["ok"]:
        found = {row.get("video") for row in reports["standard"]["rows"]}
        result["videos_without_data"] = [v for v in video_ids if v not in found]
        if result["videos_without_data"]:
            result["notes"] = NOTES + [
                "Videos without data are not on this channel, are too new, or had no views in the "
                "range. This does not mean zero."]
    emit(result)

    if failed:
        first = reports[failed[0]]
        notice(error=f"{len(failed)} of {len(reports)} reports failed: {', '.join(failed)}",
               status=first["status"], reason=first["reason"], next_step=first["next_step"])
        sys.exit(1)


if __name__ == "__main__":
    main()
