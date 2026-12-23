"""API errors must never print the request URL, because it contains the key."""

import private_home  # noqa: F401  first: no test may reach a person's files

import json
import unittest

from helpers import FAKE_KEY, HAS_GOOGLE, NEEDS_GOOGLE, ScriptCase, api_error

QUOTA = api_error(403, "quotaExceeded")
CHANNEL_ID = "UC" + "x" * 22
CHANNEL = {"items": [{"id": CHANNEL_ID, "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]}

# A stored sign-in that is valid, so the analytics script starts without a browser.
SIGNED_IN = """
from google.oauth2.credentials import Credentials
from pathlib import Path
path = Path.home() / ".claude" / ".tmp" / "youtube_oauth_token.json"
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(json.dumps({"token": "FAKETOKEN", "refresh_token": "r", "client_id": "c",
                            "client_secret": "s", "expiry": "2999-01-01T00:00:00Z"}))
"""

# The library fails while it builds the service, with the key in the URL.
BUILD_FAILS = """
import googleapiclient.discovery
from googleapiclient.errors import HttpError
def build(*args, developerKey=None, **kwargs):
    raise HttpError(httplib2.Response({"status": "503"}), b"", uri="https://x.test/?key=" + developerKey)
googleapiclient.discovery.build = build
"""


@unittest.skipUnless(HAS_GOOGLE, NEEDS_GOOGLE)
class ApiErrorTest(ScriptCase, unittest.TestCase):

    def assert_safe(self, result):
        output = result.stdout + result.stderr
        self.assertNotIn(FAKE_KEY, output)
        self.assertNotIn("https://", output)
        self.assertNotIn("Traceback", output)

    def assert_error(self, result, status, reason):
        self.assert_safe(result)
        self.assertEqual(result.returncode, 1)
        error = json.loads(result.stderr.splitlines()[-1])
        self.assertEqual((error["status"], error["reason"]), (status, reason))

    def test_channel_lookup_by_handle(self):
        result = self.run_script("fetch_channel_data.py", "@someone",
                                 answers=[("/channels", 403, QUOTA)])
        self.assert_error(result, 403, "quotaExceeded")

    def test_channel_details_by_id(self):
        result = self.run_script("fetch_channel_data.py", CHANNEL_ID,
                                 answers=[("/channels", 403, QUOTA)])
        self.assert_error(result, 403, "quotaExceeded")

    def test_channel_videos(self):
        result = self.run_script("fetch_channel_data.py", CHANNEL_ID,
                                 answers=[("/channels", 200, CHANNEL),
                                          ("/playlistItems", 404, api_error(404, "playlistNotFound"))])
        self.assert_error(result, 404, "playlistNotFound")

    def test_competitor_search(self):
        result = self.run_script("search_competitor_videos.py", "cooking",
                                 answers=[("/search", 403, QUOTA)])
        self.assert_error(result, 403, "quotaExceeded")

    def test_invalid_key_is_named(self):
        body = api_error(400, "badRequest")
        body["error"]["details"] = [{"reason": "API_KEY_INVALID"}]
        result = self.run_script("search_competitor_videos.py", "cooking",
                                 answers=[("/search", 400, body)])
        self.assert_error(result, 400, "badRequest, API_KEY_INVALID")

    def test_invalid_key_named_only_in_the_message(self):
        body = api_error(400, "badRequest")
        body["error"]["message"] = "API key not valid. Please pass a valid API key."
        result = self.run_script("fetch_channel_data.py", "@someone", answers=[("/channels", 400, body)])
        self.assert_error(result, 400, "badRequest, API_KEY_INVALID")
        self.assertIn("YOUTUBE_API_KEY", self.assert_failed(result)["next_step"])

    def test_network_failure(self):
        for name in ("fetch_channel_data.py", "search_competitor_videos.py"):
            with self.subTest(name):
                result = self.run_script(name, "@someone", answers=[("/", 0, None)])
                self.assert_error(result, None, "OSError")

    def test_service_cannot_be_built(self):
        result = self.run_script("search_competitor_videos.py", "cooking", setup=BUILD_FAILS)
        self.assert_error(result, 503, "HttpError")

    def test_analytics_channel_lookup(self):
        result = self.run_script("fetch_video_analytics.py", "abcdefghijk", setup=SIGNED_IN,
                                 answers=[("/channels", 403, QUOTA)])
        self.assert_error(result, 403, "quotaExceeded")

    def test_analytics_reports(self):
        result = self.run_script("fetch_video_analytics.py", "abcdefghijk",
                                 "--traffic-sources", "--daily", setup=SIGNED_IN,
                                 answers=[("/channels", 200, CHANNEL),
                                          ("/reports", 400, api_error(400, "badRequest"))])
        self.assert_safe(result)
        metrics = json.loads(result.stdout)["metrics"]
        self.assertEqual(set(metrics), {"standard", "traffic_sources", "daily"})
        for error in metrics.values():
            self.assertEqual((error["status"], error["reason"]), (400, "badRequest"))


if __name__ == "__main__":
    unittest.main()
