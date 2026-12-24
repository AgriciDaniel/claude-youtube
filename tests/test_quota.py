"""The local quota count follows Google's three daily limits and the Pacific day."""

import private_home  # noqa: F401  first: no test may reach a person's files

import json
import sys
import unittest
from datetime import datetime, timezone
from unittest import mock

from helpers import EXECUTION, ScriptCase

sys.path.insert(0, str(EXECUTION))
from utils import quota_tracker  # noqa: E402

TRACKER = "utils/quota_tracker.py"


class PacificDayTest(unittest.TestCase):

    def test_summer_and_winter(self):
        for utc, day in ((datetime(2026, 7, 15, 7, 30), "2026-07-15"), (datetime(2026, 7, 15, 6, 30), "2026-07-14"),
                         (datetime(2026, 12, 15, 7, 30), "2026-12-14"), (datetime(2026, 12, 15, 8, 30), "2026-12-15")):
            now, warning = quota_tracker.pacific_now(utc.replace(tzinfo=timezone.utc))
            self.assertEqual((now.strftime("%Y-%m-%d"), warning), (day, None))

    def test_without_time_zone_data(self):
        with mock.patch.object(quota_tracker, "ZoneInfo", side_effect=quota_tracker.ZoneInfoNotFoundError):
            now, warning = quota_tracker.pacific_now(datetime(2026, 12, 15, 7, 30, tzinfo=timezone.utc))
        self.assertEqual(now.strftime("%Y-%m-%d"), "2026-12-14")
        self.assertIn("tzdata", warning)


class TrackerTest(ScriptCase, unittest.TestCase):

    def tracker(self, *args):
        return self.run_script(TRACKER, *args)

    def write_today(self, text):
        folder = self.claude / ".tmp"
        folder.mkdir(parents=True, exist_ok=True)
        day = quota_tracker.pacific_now()[0].strftime("%Y-%m-%d")
        (folder / f"youtube_quota_{day}.json").write_text(text)

    def used(self):
        counters = self.assert_ok(self.tracker("--check"))["counters"]
        return {name: counter["used"] for name, counter in counters.items()}

    def test_refused(self):
        for args, code in ((["--consume", "nothing.list"], 1), (["--can-afford", "nothing.list"], 1), ([], 2),
                           (["--consume", "videos.list", "--count", "-5"], 2)):
            with self.subTest(args):
                self.assert_failed(self.tracker(*args), code=code)
        self.assertEqual(self.used(), {"search": 0, "insert": 0, "units": 0})

    def test_searches_do_not_block_other_calls(self):
        self.assert_ok(self.tracker("--consume", "search.list", "--count", "100"))
        self.assert_failed(self.tracker("--can-afford", "search.list"))
        self.assert_failed(self.tracker("--consume", "search.list"))
        self.assertTrue(self.assert_ok(self.tracker("--can-afford", "channels.list"))["can_execute"])
        self.assert_ok(self.tracker("--consume", "videos.insert"))
        self.assert_ok(self.tracker("--consume", "captions.list", "--count", "2"))
        self.assertEqual(self.used(), {"search": 100, "insert": 1, "units": 100})

    def test_warning_from_80_percent(self):
        self.assertNotIn("warning", self.assert_ok(self.tracker("--consume", "search.list", "--count", "79")))
        self.assertIn("80 of 100", self.assert_ok(self.tracker("--consume", "search.list"))["warning"])

    def test_old_and_damaged_files(self):
        self.write_today('{"date": "x", "consumed": 210, "operations": {"search.list": 2, "videos.list": 10}}')
        self.assertEqual(self.used(), {"search": 2, "insert": 0, "units": 10})
        for text in ("{broken", "[]", "{}", '{"operations": [1]}', '{"operations": {"videos.list": "9", "x": 1}}'):
            with self.subTest(text):
                self.write_today(text)
                self.assertEqual(self.used()["units"], 0)

    def test_reset(self):
        self.assert_ok(self.tracker("--consume", "videos.list"))
        self.assertEqual(self.assert_ok(self.tracker("--reset"))["status"], "reset")
        self.assertEqual(self.used()["units"], 0)

    def test_a_larger_limit_from_the_environment(self):
        self.assert_ok(self.tracker("--consume", "search.list", "--count", "100"))
        call = ("--can-afford", "search.list", "--count", "150")
        self.assert_failed(self.tracker(*call))
        larger = {"YOUTUBE_QUOTA_SEARCH": "300"}
        data = self.assert_ok(self.run_script(TRACKER, *call, env=larger))
        self.assertEqual({name: c["limit"] for name, c in data["counters"].items()},
                         {"search": 300, "insert": 100, "units": 10000})
        self.assertEqual(data["counters"]["search"]["used"], 100)
        self.assertNotIn("warning", data)

    def test_an_unusable_limit_is_named_and_not_used(self):
        for value in ("many", "0", "-5", "1e6", " "):
            with self.subTest(value):
                data = self.assert_ok(self.run_script(TRACKER, "--check", env={"YOUTUBE_QUOTA_UNITS": value}))
                self.assertEqual(data["counters"]["units"]["limit"], 10000)
                self.assertIn("YOUTUBE_QUOTA_UNITS", data["warning"])


if __name__ == "__main__":
    unittest.main()
