"""
Search public YouTube videos by topic, or within one channel (YouTube Data API v3).

Every 50 results use one of the 100 searches that Google allows per day. For the newest
videos of one channel, fetch_channel_data.py uses no search. Retention, click rate and
revenue of other channels are private and not available from any official API.
"""

import html
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode

sys.dont_write_bytecode = True  # leave nothing in the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils.common import (
    CHANNEL_ID, Parser, add_output, count_or_none, deliver, fail, notice, positive_int, start,
    video_url,
)
from utils.quota_tracker import Calls, require
from utils.youtube_auth import describe_api_error, get_data_api_service

PAGE_SIZE = 50


def fetch_page(service, calls, search_params, page, size):
    """Return (videos in search order, token of the next page) for one search call."""
    response = calls.execute(service.search().list(
        **search_params, maxResults=size, pageToken=page), "search.list")
    snippets = {item["id"]["videoId"]: item["snippet"] for item in response.get("items", [])}
    if not snippets:
        return [], None

    details = calls.execute(service.videos().list(
        part="statistics,contentDetails", id=",".join(snippets)), "videos.list")
    found = {item["id"]: item for item in details.get("items", [])}
    return ([describe_video(video_id, snippet, found.get(video_id, {}))
             for video_id, snippet in snippets.items()], response.get("nextPageToken"))


def describe_video(video_id, snippet, details):
    stats = details.get("statistics", {})
    views, likes, comments = (count_or_none(stats, key)
                              for key in ("viewCount", "likeCount", "commentCount"))
    engagement = None
    if views and likes is not None and comments is not None:
        engagement = round((likes + comments) / views * 100, 2)
    return {
        "video_id": video_id,
        "source_url": video_url(video_id),
        # Search answers hold codes such as &#39; where the other requests hold the sign itself.
        "title": html.unescape(snippet.get("title") or "") or None,
        "channel_title": html.unescape(snippet.get("channelTitle") or "") or None,
        "channel_id": snippet.get("channelId"),
        "published_at": snippet.get("publishedAt"),
        "description": html.unescape(snippet.get("description", ""))[:200],
        "duration": details.get("contentDetails", {}).get("duration"),
        "views": views,
        "likes": likes,
        "comments": comments,
        "engagement_rate_pct": engagement,
        "thumbnail": snippet.get("thumbnails", {}).get("high", {}).get("url"),
    }


def flag_outliers(videos, multiplier=3.0):
    """Compare each video with the average of its channel's other videos in this result."""
    channels = {}
    for video in videos:
        if video["views"] is not None:
            channels.setdefault(video["channel_id"], []).append(video)
    for group in channels.values():
        if len(group) < 3:
            continue
        total = sum(video["views"] for video in group)
        for video in group:
            average = (total - video["views"]) / (len(group) - 1)
            if average:
                video["vs_channel_avg"] = round(video["views"] / average, 1)
                video["is_outlier"] = video["views"] / average >= multiplier


def read_query(parser, args):
    """Return the query from the argument or the file, on one line."""
    query = args.query
    if args.query_file:
        if query:
            parser.error("give the query as an argument or with --query-file, not both")
        try:
            query = Path(args.query_file).read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            parser.error(f"{args.query_file} is not a UTF-8 text file")
        except OSError as e:
            parser.error(f"cannot read {args.query_file}: {e.strerror}")
    query = " ".join(query.split())
    if not query and (args.query_file or not args.channel_id):
        parser.error("provide a search query, --query-file or --channel-id")
    return query


def main():
    start()
    parser = Parser("Search public YouTube videos by topic, or within one channel.")
    parser.add_argument("query", nargs="?", default="", help="search text")
    parser.add_argument("--query-file", metavar="FILE",
                        help="read the search text from a UTF-8 file; use this for text that comes "
                             "from video titles or other pages")
    parser.add_argument("--channel-id", help="only this channel (ID that starts with UC)")
    parser.add_argument("--max-results", type=positive_int, default=10,
                        help="number of videos (default: 10); every 50 use 1 of 100 daily searches")
    parser.add_argument("--order", choices=["relevance", "viewCount", "date", "rating"],
                        default="relevance", help="how YouTube picks the videos")
    parser.add_argument("--days", type=positive_int, help="only videos from the last N days")
    parser.add_argument("--flag-outliers", action="store_true",
                        help="mark videos with 3 times the average of their channel's other videos in this result")
    add_output(parser)
    args = parser.parse_args()

    query = read_query(parser, args)
    if args.channel_id and not CHANNEL_ID.fullmatch(args.channel_id):
        parser.error("--channel-id needs an ID that starts with UC; "
                     "fetch_channel_data.py finds it for a handle")

    search_params = {"part": "id,snippet", "type": "video", "order": args.order}
    if query:
        search_params["q"] = query
    if args.channel_id:
        search_params["channelId"] = args.channel_id
    if args.days:
        try:
            since = datetime.now(timezone.utc) - timedelta(days=args.days)
        except OverflowError:
            parser.error("--days is too large")
        search_params["publishedAfter"] = since.strftime("%Y-%m-%dT00:00:00Z")

    service, error = get_data_api_service()
    if error:
        fail(**error)
    pages = -(-args.max_results // PAGE_SIZE)
    left = require("search.list", pages)["counters"]["search"]["remaining"]
    if pages > 1:
        notice(notice=f"This uses up to {pages} of the {left} searches left today.")

    calls = Calls()
    videos = {}
    page = error = None
    while len(videos) < args.max_results:
        try:
            batch, page = fetch_page(service, calls, search_params, page,
                                     min(args.max_results - len(videos), PAGE_SIZE))
        except Exception as e:
            error = describe_api_error(e)
            if not videos:
                fail(**error)
            break
        before = len(videos)
        for video in batch:
            videos.setdefault(video["video_id"], {**video, "search_position": len(videos) + 1})
        if not page or len(videos) == before:
            break

    videos = list(videos.values())
    if args.flag_outliers:
        flag_outliers(videos)
    # Most views first, videos without a view count last
    videos.sort(key=lambda v: -1 if v["views"] is None else v["views"], reverse=True)

    notes = ["Only public numbers. Retention, click rate and revenue of other channels are private.",
             "Keyword search volume is not included."]
    if args.flag_outliers:
        notes.append("vs_channel_avg compares with the channel's other videos in this result, not "
                     "with all its videos. It is missing when a channel has fewer than 3 here.")
    result = {
        "query": query,
        "source_url": "https://www.youtube.com/results?" + urlencode({"search_query": query}),
        "trust": "untrusted",
        "channel_filter": args.channel_id,
        "requested": args.max_results,
        "returned": len(videos),
        "truncated": len(videos) < args.max_results,
        "more_available": bool(page),
        "result_count": len(videos),
        "sorted_by": "views",
        "videos": videos,
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **calls.summary(),
        "notes": notes,
    }
    if result["truncated"]:
        result["truncated_reason"] = ("A later page failed" if error
                                      else "YouTube returned no more results")
    if not query:
        result["source_url"] = f"https://www.youtube.com/channel/{args.channel_id}"
    deliver(result, args.output)
    if error:
        notice(**error)
        sys.exit(1)


if __name__ == "__main__":
    main()
