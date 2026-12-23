"""Private numbers: only real metrics are asked for, and a failed report is never a success."""

import private_home  # noqa: F401  first: no test may reach a person's files

import json
import unittest
from datetime import date, timedelta

from helpers import CHANNEL_ID, HAS_GOOGLE, NEEDS_GOOGLE, ScriptCase, api_error
from test_api_errors import SIGNED_IN

VIDEO = "abcdefghijk"
CHANNEL = ("/channels", 200, {"items": [{"id": CHANNEL_ID}]})
ROWS = {"columnHeaders": [{"name": "video"}, {"name": "views"}], "rows": [[VIDEO, 5]]}


@unittest.skipUnless(HAS_GOOGLE, NEEDS_GOOGLE)
class AnalyticsTest(ScriptCase, unittest.TestCase):

    def fetch(self, *args, answers=(CHANNEL, ("/reports", 200, ROWS)), setup=SIGNED_IN):
        return self.run_script("fetch_video_analytics.py", *args, answers=answers, setup=setup)

    def test_not_signed_in_stops_without_a_browser(self):
        no_browser = """
from google_auth_oauthlib.flow import InstalledAppFlow
InstalledAppFlow.from_client_secrets_file = None
"""
        self.assertIn("OAuth client file", self.assert_failed(self.fetch(VIDEO, setup=no_browser))["error"])
        self.claude.mkdir(exist_ok=True)
        (self.claude / "youtube_client_secrets.json").write_text("{}")
        error = self.assert_failed(self.fetch(VIDEO, setup=no_browser))
        self.assertIn("Not signed in", error["error"])
        self.assertRegex(error["next_step"], r"""youtube_auth\.py['"]? "?--login"?$""")
        self.assertEqual(self.requests(), [])

    def test_one_failed_report(self):
        answers = [CHANNEL, ("dimensions=day", 400, api_error(400, "badRequest")), ("/reports", 200, ROWS)]
        result = self.fetch(VIDEO, "--daily", "--traffic-sources", answers=answers)
        self.assertIn("daily", self.assert_failed(result)["error"])
        data = json.loads(result.stdout)
        self.assertEqual(data["failed_reports"], ["daily"])
        self.assertEqual(data["metrics"]["standard"]["rows"], [{"video": VIDEO, "views": 5}])
        self.assertEqual([data["metrics"][name]["ok"] for name in ("standard", "traffic_sources", "daily")],
                         [True, True, False])

    def test_account_without_a_channel(self):
        result = self.fetch(VIDEO, answers=[("/channels", 200, {})])
        self.assertIn("no YouTube channel", self.assert_failed(result)["error"])

    def test_refused_arguments(self):
        for args in (["no"], [VIDEO, "--days", "0"], [VIDEO, "--days", "99999999"], [VIDEO, "--metrics", ","],
                     [VIDEO, "--metrics", "views,impressionClickThroughRate"], [VIDEO, "--metrics", "cpm"],
                     [VIDEO, "--metrics", "a;b"]):
            with self.subTest(args):
                self.assert_failed(self.fetch(*args), code=2)
        self.assertEqual(self.requests(), [])

    def test_standard_request(self):
        data = self.assert_ok(self.fetch(VIDEO, "-abcdefghij"))
        sent, = self.requests("/reports")
        metrics = sent["metrics"][0].split(",")
        self.assertFalse({"impressions", "impressionClickThroughRate"} & set(metrics))
        self.assertTrue({"engagedViews", "averageViewPercentage"} <= set(metrics))
        self.assertEqual((sent["sort"], sent["filters"]), (["-views"], [f"video=={VIDEO},-abcdefghij"]))
        self.assertEqual(data["videos_without_data"], ["-abcdefghij"])
        self.assertIn("click rate", " ".join(data["notes"]))

    def test_sort_uses_a_metric_that_is_asked_for(self):
        for metrics, sent_metrics, sort in (("likes", "likes,views", "-views"),
                                            ("subscribersGained,likes", "subscribersGained,likes",
                                             "-subscribersGained")):
            self.log.unlink(missing_ok=True)
            self.assert_ok(self.fetch(VIDEO, "--metrics", metrics))
            sent, = self.requests("/reports")
            self.assertEqual((sent["metrics"], sent["sort"]), ([sent_metrics], [sort]))

    def test_range_ends_three_days_back(self):
        data = self.assert_ok(self.fetch(VIDEO, "--days", "300", "--daily"))
        begin, end = (date.fromisoformat(data["date_range"][key]) for key in ("start", "end"))
        self.assertEqual((end - begin).days, 299)
        self.assertIn((date.today() - end).days, (2, 3, 4))  # the test may run in another time zone
        self.assertLessEqual(end, date.today() - timedelta(days=2))
        self.assertIn("3 days ago", data["notes"][0])
        daily, = self.requests("dimensions=day")
        self.assertNotIn("maxResults", daily)


if __name__ == "__main__":
    unittest.main()
