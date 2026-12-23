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

# Answers as Google does: a report ends at the last day for which all metrics of that query are ready.
# https://developers.google.com/youtube/analytics/reference/reports/query (endDate, read 2026-12-23)
# Ten views a day. "late" holds the metrics that are ready a day later, "ready_after" the number of
# reports after which they are ready too, "fewer" the traffic sources' missing views.
GOOGLE = SIGNED_IN + """
import datetime, json
from urllib.parse import parse_qs, urlsplit
plain, sent = httplib2.Http.request, []
def google(self, uri, *args, **kwargs):
    if "/reports" not in uri:
        return plain(self, uri, *args, **kwargs)
    ask = {key: value[0] for key, value in parse_qs(urlsplit(uri).query).items()}
    names, group = ask["metrics"].split(","), ask.get("dimensions")
    first, last = (datetime.date.fromisoformat(ask[key]) for key in ("startDate", "endDate"))
    if set(names) & set(LATE) and len(sent) < READY_AFTER:
        last -= datetime.timedelta(days=1)
    sent.append(uri)
    days = [(first + datetime.timedelta(days=n)).isoformat() for n in range((last - first).days + 1)]
    numbers = lambda views: [views if name == "views" else 1 for name in names]
    if group == "day":
        rows = [[day, *numbers(10)] for day in days]
    else:
        less = FEWER if group == "insightTrafficSourceType" else 0
        rows = [[*(["abcdefghijk"] if group else []), *numbers(10 * len(days) - less)]]
    heads = [{"name": name} for name in ([group] if group else []) + names]
    body = {"columnHeaders": heads, "rows": rows}
    return httplib2.Response({"status": "200", "content-type": "application/json"}), json.dumps(body).encode()
httplib2.Http.request = google
"""


def google(late=(), ready_after=99, fewer=0):
    return f"LATE, READY_AFTER, FEWER = {list(late)!r}, {ready_after}, {fewer}\n" + GOOGLE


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
        self.assertIn("can still be missing", note)
        self.assertIn("last_day", note)
        error = self.assert_failed(self.fetch(VIDEO, "--end", date.today().isoformat()), code=2)["error"]
        self.assertNotIn("complete", error)
        self.assertIn("may have", error)

    def last_day(self, *args, **stand_in):
        data = self.assert_ok(self.fetch(*args, setup=google(**stand_in)))
        rows = {name: report["rows"] for name, report in data["metrics"].items()}
        return data["last_day"], rows, data["date_range"]["end"]

    def test_a_day_that_one_report_lacks_is_never_confirmed(self):
        """Shares, comments and three more are asked for only by the standard report."""
        for target in (VIDEO, "--channel"):
            for late in ("shares", "averageViewPercentage", "views"):
                with self.subTest(target=target, late=late):
                    data = self.assert_ok(self.fetch(target, "--daily", "--traffic-sources", setup=google(late=[late])))
                    days = [row["day"] for row in data["metrics"]["daily"]["rows"]]
                    self.assertEqual(data["metrics"]["standard"]["rows"][0]["views"], 270)  # 27 of 28 days
                    self.assertNotIn(data["date_range"]["end"], days, "the daily report hides the gap of the standard one")
                    self.assertIs(data["last_day"]["confirmed"], False)
                    self.assertIn("no row", data["last_day"]["reason"])

    def test_a_metric_of_the_users_choice_counts_too(self):
        found, rows, end = self.last_day(VIDEO, "--daily", "--metrics", "views,cardClicks", late=["cardClicks"])
        self.assertNotIn(end, [row["day"] for row in rows["daily"]])
        self.assertIs(found["confirmed"], False)

    def test_the_last_day_is_confirmed_when_all_reports_have_it(self):
        for args in ((VIDEO, "--daily", "--traffic-sources"), ("--channel", "--daily", "--traffic-sources"), (VIDEO, "--daily")):
            with self.subTest(args):
                found, rows, end = self.last_day(*args)
                self.assertEqual((found["date"], found["confirmed"]), (end, True))
                self.assertEqual({sum(row["views"] for row in report) for report in rows.values()}, {280})

    def test_the_last_day_is_not_confirmed_by_another_query_alone(self):
        """The day arrives between two requests, or a report holds fewer views: the daily row proves nothing."""
        for stand_in, name in (({"late": ["shares"], "ready_after": 1}, "standard"), ({"fewer": 10}, "traffic_sources")):
            with self.subTest(name):
                found, rows, end = self.last_day(VIDEO, "--daily", "--traffic-sources", **stand_in)
                self.assertEqual(rows["daily"][-1]["day"], end)
                self.assertIs(found["confirmed"], False)
                self.assertIn(name, found["reason"])

    def test_the_last_day_is_not_confirmed_without_a_check(self):
        found, _, _ = self.last_day(VIDEO, "--traffic-sources")
        self.assertIs(found["confirmed"], False)
        self.assertIn("--daily", found["reason"])
        found, _, _ = self.last_day(VIDEO, "--daily", "--metrics", "subscribersGained")
        self.assertIs(found["confirmed"], False)
        self.assertIn("views", found["reason"])
        failed = [CHANNEL, ("dimensions=day", 400, api_error(400, "badRequest")), ("/reports", 200, ROWS)]
        data = json.loads(self.fetch(VIDEO, "--daily", answers=failed).stdout)
        self.assertIs(data["last_day"]["confirmed"], False)
        self.assertIn("failed", data["last_day"]["reason"])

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
