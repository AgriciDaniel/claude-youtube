"""
Fetch public data of a YouTube channel and its newest videos (YouTube Data API v3).

Reads the uploads playlist, so it uses no daily search, except for an old /c/ address.
Costs 1 unit for the channel (2 for a handle), and 2 units for every 50 videos.
"""

import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote

sys.dont_write_bytecode = True  # leave nothing in the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils.common import (
    CHANNEL_ID, TMP_DIR, YOUTUBE_HOSTS, Parser, add_output, count_or_none, deliver, fail,
    forget_old_results, load_state, positive_int, save_state, split_url, start, video_url,
)
from utils.quota_tracker import Calls, pacific_now, require
from utils.youtube_auth import describe_api_error, get_data_api_service

CACHE_VERSION = 2


def is_name(text):
    """Letters of any language, with the vowel signs that some scripts put on them."""
    return 0 < len(text) <= 100 and all(
        sign.isalnum() or sign in "_.-\u00b7" or unicodedata.category(sign) in ("Mn", "Mc")
        for sign in text)


def parse_channel_input(raw):
    """Return (kind, value) for an ID, a handle or a channel address, or None."""
    raw = raw.strip()
    kind, value = "handle", raw.removeprefix("@")
    if CHANNEL_ID.fullmatch(raw):
        kind, value = "id", raw
    elif "/" in raw:
        host, path, _ = split_url(raw) or ("", [], {})
        if host not in YOUTUBE_HOSTS or not path:
            return None
        path = [unquote(part) for part in path]
        if path[0].startswith("@"):
            value = path[0][1:]
        elif path[0] in ("channel", "c", "user") and len(path) > 1:
            kind, value = {"channel": "id", "c": "custom", "user": "username"}[path[0]], path[1]
        else:
            return None
    valid = CHANNEL_ID.fullmatch(value) if kind == "id" else is_name(value)
    return (kind, value) if valid else None


def resolve_channel_id(service, calls, kind, value):
    """Return the channel ID for a handle, user name or custom address, or None."""
    if kind == "id":
        return value
    if kind == "custom":
        items = calls.execute(service.search().list(
            part="id", q=value, type="channel", maxResults=1), "search.list").get("items", [])
        return items[0]["id"]["channelId"] if items else None
    filters = {"forHandle": value} if kind == "handle" else {"forUsername": value}
    items = calls.execute(service.channels().list(part="id", **filters),
                          "channels.list").get("items", [])
    return items[0]["id"] if items else None


def fetch_channel_info(service, calls, channel_id):
    """Fetch the channel's description and counts, or None when it does not exist."""
    items = calls.execute(service.channels().list(
        part="snippet,statistics,contentDetails,brandingSettings", id=channel_id,
    ), "channels.list").get("items", [])
    if not items:
        return None

    snippet = items[0].get("snippet", {})
    stats = items[0].get("statistics", {})
    hidden = stats.get("hiddenSubscriberCount", False)
    return {
        "channel_id": channel_id,
        "title": snippet.get("title"),
        "description": snippet.get("description", "")[:500],
        "custom_url": snippet.get("customUrl"),
        "published_at": snippet.get("publishedAt"),
        "country": snippet.get("country"),
        "subscriber_count": None if hidden else count_or_none(stats, "subscriberCount"),
        "subscribers_hidden": hidden,
        "total_views": count_or_none(stats, "viewCount"),
        "video_count": count_or_none(stats, "videoCount"),
        "uploads_playlist": items[0].get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads"),
        "keywords": items[0].get("brandingSettings", {}).get("channel", {}).get("keywords", ""),
    }


def fetch_recent_videos(service, calls, playlist_id, wanted):
    """Return (videos, whether the channel has more than were asked for)."""
    video_ids = []
    page = None
    while len(video_ids) < wanted:
        response = calls.execute(service.playlistItems().list(
            part="contentDetails", playlistId=playlist_id,
            maxResults=min(wanted - len(video_ids), 50), pageToken=page,
        ), "playlistItems.list")
        new = [item["contentDetails"]["videoId"] for item in response.get("items", [])]
        video_ids = list(dict.fromkeys(video_ids + new))
        page = response.get("nextPageToken")
        if not page or not new:
            break

    videos = []
    for i in range(0, len(video_ids), 50):
        response = calls.execute(service.videos().list(
            part="snippet,statistics,contentDetails", id=",".join(video_ids[i:i + 50]),
        ), "videos.list")
        for item in response.get("items", []):
            snippet = item.get("snippet", {})
            stats = item.get("statistics", {})
            videos.append({
                "video_id": item["id"],
                "source_url": video_url(item["id"]),
                "title": snippet.get("title"),
                "published_at": snippet.get("publishedAt"),
                "description": snippet.get("description", "")[:200],
                "duration": item.get("contentDetails", {}).get("duration"),
                "views": count_or_none(stats, "viewCount"),
                "likes": count_or_none(stats, "likeCount"),
                "comments": count_or_none(stats, "commentCount"),
                "thumbnail": snippet.get("thumbnails", {}).get("high", {}).get("url"),
            })
    return videos[:wanted], bool(page) or len(video_ids) > wanted


def fit_request(result, wanted):
    """Cut a saved or new result to the number asked for and say what is missing."""
    fetched = result["videos"]
    result["videos"] = fetched[:wanted]
    returned = len(result["videos"])
    result["more_available"] = result["more_available"] or len(fetched) > wanted
    result.update(requested=wanted, returned=returned, truncated=returned < wanted)
    result.pop("truncated_reason", None)
    if returned < wanted:
        result["truncated_reason"] = (
            "YouTube left out some videos, for example private or deleted ones"
            if result["more_available"] else "The channel has no more public videos")
    return result


def load_cache(path, lookup, wanted):
    """Return a saved result of today that is large enough for this request."""
    saved = load_state(path)
    if not saved or saved.get("lookup") != lookup or not isinstance(saved.get("videos"), list):
        return None
    if saved.get("requested", 0) < wanted and saved.get("more_available", True):
        return None
    return {**fit_request(saved, wanted), "quota_consumed": 0, "search_calls_used": 0,
            "_cached": True}


def main():
    start()
    parser = Parser("Fetch public data of a YouTube channel and its newest videos.")
    parser.add_argument("channel", help="channel ID, @handle or channel address")
    parser.add_argument("--videos", type=positive_int, default=10,
                        help="number of newest videos (default: 10; 2 quota units for every 50)")
    parser.add_argument("--no-cache", action="store_true",
                        help="fetch again, also when there is a saved result from today")
    add_output(parser)
    args = parser.parse_args()

    parsed = parse_channel_input(args.channel)
    if not parsed:
        parser.error("that is not a channel ID, @handle or YouTube channel address")
    kind, value = parsed
    lookup = f"{kind}:{value if kind == 'id' else value.lower()}"
    today = pacific_now()[0].strftime("%Y-%m-%d")
    cache_path = TMP_DIR / f"channel_v{CACHE_VERSION}_{lookup.replace(':', '_')}_{today}.json"
    if not args.no_cache:
        cached = load_cache(cache_path, lookup, args.videos)
        if cached:
            deliver(cached, args.output)
            return

    service, error = get_data_api_service()
    if error:
        fail(**error)
    if kind == "custom":
        require("search.list", 1)
    require("channels.list", 2 + 2 * -(-args.videos // 50))

    calls = Calls()
    try:
        channel_id = resolve_channel_id(service, calls, kind, value)
        channel = channel_id and fetch_channel_info(service, calls, channel_id)
        if not channel:
            fail(f"No channel was found for {args.channel}",
                 "Check the spelling, or use the channel address from the browser.")
        videos, more = [], False
        if channel["uploads_playlist"]:
            try:
                videos, more = fetch_recent_videos(
                    service, calls, channel["uploads_playlist"], args.videos)
            except Exception as e:
                # YouTube names an uploads list also for a channel without public videos,
                # and then does not find it. With a count of 0 that is an empty channel.
                if (channel["video_count"] != 0
                        or "playlistNotFound" not in describe_api_error(e)["reason"]):
                    raise
    except Exception as e:
        fail(**describe_api_error(e))

    result = {
        "lookup": lookup,
        "source_url": f"https://www.youtube.com/channel/{channel_id}",
        "trust": "untrusted",
        "channel": channel,
        "videos": videos,
        "more_available": more,
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **calls.summary(),
    }
    if kind == "custom":
        result["note"] = ("Found by search, because YouTube has no exact lookup for /c/ addresses. "
                          "Check that this is the right channel.")
    fit_request(result, args.videos)
    forget_old_results()
    save_state(cache_path, result)
    deliver(result, args.output)


if __name__ == "__main__":
    main()
