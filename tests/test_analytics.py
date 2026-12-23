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

    def test_a_chosen_period(self):
        for args, start, days in ((["--start", "2026-09-01", "--end", "2026-09-28"], "2026-09-01", 28),
                                  (["--end", "2026-09-28", "--days", "7"], "2026-09-22", 7),
                                  (["--end", "2026-09-28"], "2026-09-01", 28)):
            with self.subTest(args):
                self.log.unlink(missing_ok=True)
                data = self.assert_ok(self.fetch(VIDEO, *args, "--daily", "--traffic-sources"))
                self.assertEqual(data["date_range"], {"start": start, "end": "2026-09-28", "days": days})
                sent = self.requests("/reports")
                self.assertEqual(len(sent), 3)
                for request in sent:
                    self.assertEqual((request["startDate"], request["endDate"]), ([start], ["2026-09-28"]))
                    self.assertEqual(request.get("filters"), [f"video=={VIDEO}"])  # else these are channel numbers

    def test_a_start_alone_runs_to_the_last_day_with_data(self):
        newest = date.fromisoformat(self.assert_ok(self.fetch(VIDEO))["date_range"]["end"])
        data = self.assert_ok(self.fetch(VIDEO, "--start", (newest - timedelta(days=9)).isoformat()))
        self.assertEqual((data["date_range"]["end"], data["date_range"]["days"]), (newest.isoformat(), 10))

    def test_the_newest_day_is_not_called_complete(self):
        """Google needs 48 to 72 hours, so the day three days ago can still be missing."""
        note = self.assert_ok(self.fetch(VIDEO))["notes"][0]
        self.assertIn("The last day can still be missing", note)
        self.assertIn("--daily", note)
        error = self.assert_failed(self.fetch(VIDEO, "--end", date.today().isoformat()), code=2)["error"]
        self.assertNotIn("complete", error)
        self.assertIn("may have", error)

    def test_refused_periods(self):
        soon = date.today().isoformat()
        for args, reason in ((["--start", "2026-09-28", "--end", "2026-09-01"], "after"), (["--end", soon], "last day"),
                             (["--start", soon], "after"), (["--start", "2026-02-30"], "YYYY-MM-DD"),
                             (["--start", "20260901"], "YYYY-MM-DD"),
                             (["--start", "2026-09-01", "--days", "7"], "not both")):
            with self.subTest(args):
                self.assertIn(reason, self.assert_failed(self.fetch(VIDEO, *args), code=2)["error"])
        self.assertEqual(self.requests(), [])

    def test_the_whole_channel(self):
        totals = {"columnHeaders": [{"name": "views"}, {"name": "averageViewPercentage"}], "rows": [[900, 41.5]]}
        data = self.assert_ok(self.fetch("--channel", "--daily", "--traffic-sources",
                                         answers=(CHANNEL, ("/reports", 200, totals))))
        standard, sources, daily = self.requests("/reports")
        for request in (standard, sources, daily):
            self.assertNotIn("filters", request)
            self.assertEqual(request["ids"], [f"channel=={CHANNEL_ID}"])
        for option in ("dimensions", "sort", "maxResults"):
            self.assertNotIn(option, standard)
        self.assertEqual((sources["dimensions"], daily["dimensions"]), (["insightTrafficSourceType"], ["day"]))
        self.assertEqual(data["metrics"]["standard"]["rows"], [{"views": 900, "averageViewPercentage": 41.5}])
        self.assertEqual((data["scope"], data["video_ids"]), ("whole channel", []))
        self.assertNotIn("videos_without_data", data)

    def test_a_channel_without_rows_is_not_zero(self):
        data = self.assert_ok(self.fetch("--channel", answers=(CHANNEL, ("/reports", 200, {"columnHeaders": []}))))
        self.assertIn("does not mean zero", " ".join(data["notes"]))

    def test_videos_or_the_channel(self):
        for args, reason in (([], "at least one video"), ([VIDEO, "--channel"], "not both")):
            with self.subTest(args):
                self.assertIn(reason, self.assert_failed(self.fetch(*args), code=2)["error"])
        self.assertEqual(self.requests(), [])


if __name__ == "__main__":
    unittest.main()
