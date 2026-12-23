"""The OAuth token file holds a refresh token and must be private to the user."""

import private_home  # noqa: F401  first: no test may reach a person's files

import json
import os
import unittest

from helpers import HAS_GOOGLE, NEEDS_GOOGLE, ScriptCase

CHANNEL_ID = "UC" + "x" * 22
ANSWERS = [("/channels", 200, {"items": [{"id": CHANNEL_ID}]}),
           ("/reports", 200, {"columnHeaders": [], "rows": []})]

# Replaces the browser sign-in and the token refresh with fixed results.
SIGN_IN = """
import datetime
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
later = datetime.datetime(2999, 1, 1)
class Flow:
    def run_local_server(self, port, timeout_seconds):
        return Credentials("FAKETOKEN", refresh_token="r", client_id="c",
                           client_secret="s", expiry=later)
InstalledAppFlow.from_client_secrets_file = lambda *args, **kwargs: Flow()
def refresh(self, request):
    self.token, self.expiry = "REFRESHED", later
Credentials.refresh = refresh
sys.stdin.isatty = lambda: True
"""


@unittest.skipUnless(HAS_GOOGLE, NEEDS_GOOGLE)
@unittest.skipIf(os.name == "nt", "Windows does not use these permission bits")
class TokenFileTest(ScriptCase, unittest.TestCase):

    def write_open_token(self, expiry):
        self.token.parent.mkdir(parents=True)
        self.token.write_text(json.dumps({
            "token": "FAKETOKEN", "refresh_token": "r", "client_id": "c",
            "client_secret": "s", "expiry": expiry}))
        self.token.chmod(0o644)
        self.token.parent.chmod(0o755)

    def run_ok(self, *args):
        result = self.run_script(*args, answers=ANSWERS, setup=SIGN_IN)
        self.assertEqual(result.returncode, 0, result.stderr)

    def assert_private(self):
        self.assertEqual(oct(self.token.stat().st_mode & 0o777), "0o600")
        self.assertEqual(oct(self.token.parent.stat().st_mode & 0o777), "0o700")

    def test_new_token(self):
        self.claude.mkdir()
        (self.claude / "youtube_client_secrets.json").write_text("{}")
        self.run_ok("utils/youtube_auth.py", "--login")
        self.assertEqual(json.loads(self.token.read_text())["token"], "FAKETOKEN")
        self.assert_private()

    def test_existing_token_is_tightened(self):
        self.write_open_token("2999-01-01T00:00:00Z")
        self.run_ok("fetch_video_analytics.py", "abcdefghijk")
        self.assert_private()

    def test_refreshed_token(self):
        self.write_open_token("2020-01-01T00:00:00Z")
        self.run_ok("fetch_video_analytics.py", "abcdefghijk")
        self.assertEqual(json.loads(self.token.read_text())["token"], "REFRESHED")
        self.assert_private()

    def test_public_data_script_also_tightens(self):
        self.write_open_token("2999-01-01T00:00:00Z")
        self.run_ok("fetch_channel_data.py", CHANNEL_ID)
        self.assert_private()


if __name__ == "__main__":
    unittest.main()
