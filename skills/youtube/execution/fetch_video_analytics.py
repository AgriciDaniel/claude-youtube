"""
Fetch private numbers for videos on the signed-in user's own channel, or for the whole channel
(YouTube Analytics API).

Needs a Google sign-in, done once by the user with utils/youtube_auth.py --login. Numbers of
other channels are not available through any official API.
Sources, read 2026-12-23: https://developers.google.com/youtube/analytics/channel_reports
and https://developers.google.com/youtube/analytics/data_model
and https://developers.google.com/youtube/analytics/revision_history
and https://developers.google.com/youtube/analytics/reference/reports/query
"""

import argparse
import re
import sys
from datetime import date, datetime, timedelta, timezone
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
    f"The range ends {DELAY_DAYS} days ago at the latest, because YouTube needs 48 to 72 hours to process the data. "
    "One or more of the newest days can still be missing then, and each report ends by its own metrics. "
    "See last_day.",
    "Thumbnail impressions and click rate are not available here. Ask the user for them from "
    "YouTube Studio.",
    "Compare periods with engagedViews. What counts in views changed between 2026-08-24 and 2026-08-27, and on 2026-11-16.",
]


def query(service, channel_id, video_ids, dates, metrics, dimension, **options):
    """Run one report. Returns {"ok": True, "rows": [...]} or the error with "ok": False.

    Without video_ids it covers the whole channel, without a dimension it is one row of totals."""
    if video_ids:
        options["filters"] = f"video=={','.join(video_ids)}"
    if dimension:
        options["dimensions"] = dimension
    try:
        response = service.reports().query(
            ids=f"channel=={channel_id}",
            startDate=dates["start"],
            endDate=dates["end"],
            metrics=",".join(metrics),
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


def day(text):
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text, re.ASCII):
            return date.fromisoformat(text)
    except ValueError:
        pass
    raise argparse.ArgumentTypeError(f"{text!r} is not a date in the form YYYY-MM-DD")


def parse_range(parser, args):
    """Return the first and the last day, or stop with the reason why they cannot be used."""
    newest = pacific_now()[0].date() - timedelta(days=DELAY_DAYS)
    end = args.end or newest
    if end > newest:
        parser.error(f"the last day that may have numbers is {newest}, so --end cannot be later")
    if args.start and args.days:
        parser.error("give --start or --days, not both")
    try:
        begin = args.start or end - timedelta(days=(args.days or 28) - 1)
    except OverflowError:
        parser.error("--days is too large")
    if begin > end:
        parser.error(f"the range starts on {begin}, after its last day {end}")
    return {"start": begin.isoformat(), "end": end.isoformat(), "days": (end - begin).days + 1}


def check_last_day(reports, end):
    """Say whether every report holds the last day of the range, and why.

    YouTube ends each report at the last day for which all metrics of that query are ready. So a row in
    the daily report is not enough: it asks for every metric of the others, and the views must add up."""
    def answer(reason, confirmed=False):
        return {"date": end, "confirmed": confirmed, "reason": reason}

    if "daily" not in reports:
        return answer("Not checked. Run it again with --daily.")
    failed = [name for name, report in reports.items() if not report["ok"]]
    if failed:
        return answer(f"Not checked, because a report failed: {', '.join(failed)}.")
    daily = reports["daily"]["rows"]
    if end not in [row.get("day") for row in daily]:
        return answer("The daily report has no row for this day. YouTube has not processed all metrics yet, "
                      "or it lists no numbers for the day. This does not mean zero.")
    for name, report in reports.items():
        if any("views" not in row for row in report["rows"]):
            return answer(f"The report {name} has no views to compare with the daily report.")
        if sum(row["views"] for row in report["rows"]) != sum(row["views"] for row in daily):
            return answer(f"The views in the report {name} do not add up to those of the daily report, "
                          "so a day may be missing there.")
    return answer("The daily report asks for every metric of the other reports and has this day, "
                  "and the views of all reports add up to the same number.", confirmed=True)


def main():
    start()
    parser = Parser("Fetch private numbers for videos on your own channel, or for the whole channel.")
    parser.add_argument("video_ids", nargs="*", metavar="video", help="video ID or address")
    parser.add_argument("--channel", action="store_true",
                        help="totals of the whole channel, instead of videos")
    parser.add_argument("--days", type=positive_int, help="length of the range in days (default: 28)")
    parser.add_argument("--start", type=day, metavar="DATE", help="first day, YYYY-MM-DD, instead of --days")
    parser.add_argument("--end", type=day, metavar="DATE",
                        help=f"last day, YYYY-MM-DD (default and latest: {DELAY_DAYS} days ago)")
    parser.add_argument("--metrics", help="metric names separated by commas (default: standard set)")
    parser.add_argument("--traffic-sources", action="store_true",
                        help="add views by traffic source, all together")
    parser.add_argument("--daily", action="store_true",
                        help="add numbers per day, all together, and check the last day")
    args = parser.parse_with_ids(sys.argv[1:])

    video_ids = list(dict.fromkeys(parse_video_id(raw) for raw in args.video_ids))
    if None in video_ids:
        parser.error("each video must be an 11 character ID or a YouTube video address")
    if args.channel and video_ids:
        parser.error("give videos or --channel, not both")
    if not args.channel and not video_ids:
        parser.error("give at least one video, or --channel for the whole channel")
    if len(video_ids) > MAX_VIDEOS:
        parser.error(f"at most {MAX_VIDEOS} videos fit in one report")
    metrics = parse_metrics(parser, args.metrics)
    dates = parse_range(parser, args)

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

    if args.channel:
        standard = query(service, channel_id, video_ids, dates, metrics, None)
    else:
        sort = next(name for name in SORT_METRICS if name in metrics)
        standard = query(service, channel_id, video_ids, dates, metrics, "video",
                         sort=f"-{sort}", maxResults=MAX_VIDEOS)
    reports = {"standard": standard}
    if args.traffic_sources:
        reports["traffic_sources"] = query(service, channel_id, video_ids, dates,
                                           TRAFFIC_METRICS, "insightTrafficSourceType")
    if args.daily:
        # With every metric of the other reports, or it could show a day that they do not have.
        every_metric = list(dict.fromkeys(DAILY_METRICS + TRAFFIC_METRICS + metrics))
        reports["daily"] = query(service, channel_id, video_ids, dates, every_metric, "day",
                                 sort="day")

    failed = [name for name, report in reports.items() if not report["ok"]]
    result = {
        "channel_id": channel_id,
        "scope": "whole channel" if args.channel else "these videos",
        "video_ids": video_ids,
        "date_range": dates,
        "last_day": check_last_day(reports, dates["end"]),
        "metrics": reports,
        "failed_reports": failed,
        "notes": NOTES,
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    if args.channel and standard["ok"] and not standard["rows"]:
        result["notes"] = NOTES + ["YouTube returned no numbers for this range. This does not mean zero."]
    if not args.channel and standard["ok"]:
        found = {row.get("video") for row in standard["rows"]}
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
