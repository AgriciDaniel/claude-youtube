"""A count that YouTube does not send is null in the output, never zero."""

import private_home  # noqa: F401  first: no test may reach a person's files

import json
import unittest

from helpers import HAS_GOOGLE, NEEDS_GOOGLE, ScriptCase, api_error

CHANNEL_ID = "UC" + "x" * 22
FULL = {"viewCount": "100", "likeCount": "8", "commentCount": "0"}


@unittest.skipUnless(HAS_GOOGLE, NEEDS_GOOGLE)
class MissingCountTest(ScriptCase, unittest.TestCase):

    def channel(self, channel_stats, video_stats=FULL):
        result = self.run_script("fetch_channel_data.py", CHANNEL_ID, answers=[
            ("/channels", 200, {"items": [{
                "id": CHANNEL_ID, "statistics": channel_stats,
                "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]}),
            ("/playlistItems", 200, {"items": [{"contentDetails": {"videoId": "a"}}]}),
            ("/videos", 200, {"items": [{"id": "a", "statistics": video_stats}]}),
        ])
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        return data["channel"], data["videos"][0]

    def search(self, stats_by_id, *args):
        found = [{"id": {"videoId": v}, "snippet": {"channelId": "c"}} for v in stats_by_id]
        stats = [{"id": v, "statistics": s} for v, s in stats_by_id.items()]
        result = self.run_script("search_competitor_videos.py", "cooking", *args, answers=[
            ("/search", 200, {"items": found}), ("/videos", 200, {"items": stats})])
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["videos"]

    def test_hidden_subscribers(self):
        for stats in ({"hiddenSubscriberCount": True},
                      {"hiddenSubscriberCount": True, "subscriberCount": "0"}):
            with self.subTest(stats):
                self.claude.joinpath(".tmp").mkdir(parents=True, exist_ok=True)
                for cached in self.claude.glob(".tmp/channel_*"):
                    cached.unlink()
                channel, _ = self.channel(stats)
                self.assertIsNone(channel["subscriber_count"])
                self.assertIs(channel["subscribers_hidden"], True)

    def test_missing_channel_and_video_counts(self):
        channel, video = self.channel({}, {})
        for key in ("subscriber_count", "total_views", "video_count"):
            self.assertIsNone(channel[key], key)
        for key in ("views", "likes", "comments"):
            self.assertIsNone(video[key], key)

    def test_real_zero_stays_zero(self):
        channel, video = self.channel({"subscriberCount": "0", "viewCount": "5", "videoCount": "1"})
        self.assertEqual(channel["subscriber_count"], 0)
        self.assertEqual((video["views"], video["likes"], video["comments"]), (100, 8, 0))

    def test_search_counts_and_engagement(self):
        videos = self.search({"hidden": {}, "nolikes": {"viewCount": "50", "commentCount": "2"},
                              "full": FULL})
        self.assertEqual([v["video_id"] for v in videos], ["full", "nolikes", "hidden"])
        self.assertEqual([v["views"] for v in videos], [100, 50, None])
        self.assertEqual([v["likes"] for v in videos], [8, None, None])
        self.assertEqual([v["engagement_rate_pct"] for v in videos], [8.0, None, None])

    def test_outliers_ignore_missing_views(self):
        views = {"a": "100", "b": "100", "c": "1000"}
        stats = {v: {"viewCount": n} for v, n in views.items()}
        videos = {v["video_id"]: v for v in self.search({**stats, "hidden": {}}, "--flag-outliers")}
        self.assertEqual(videos["c"]["vs_channel_avg"], 10.0)  # its own views do not count
        self.assertEqual([videos[v]["is_outlier"] for v in "abc"], [False, False, True])
        self.assertNotIn("is_outlier", videos["hidden"])

    def test_channel_without_uploads(self):
        result = self.run_script("fetch_channel_data.py", CHANNEL_ID, answers=[
            ("/channels", 200, {"items": [{
                "id": CHANNEL_ID, "statistics": {"subscriberCount": "3", "videoCount": "0"},
                "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]}),
            ("/playlistItems", 404, api_error(404, "playlistNotFound"))])
        data = self.assert_ok(result)
        self.assertEqual((data["channel"]["subscriber_count"], data["videos"], data["returned"]), (3, [], 0))
        self.assertIn("no more public videos", data["truncated_reason"])


if __name__ == "__main__":
    unittest.main()
