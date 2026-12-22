"""API key and sign-in: where they come from, and that no part of a secret is shown."""

import private_home  # noqa: F401  first: no test may reach a person's files

import json
import os
import subprocess
import unittest
from pathlib import Path

from helpers import CHANNEL_ID, FAKE_KEY, HAS_GOOGLE, NEEDS_GOOGLE, ScriptCase
from test_token_file import SIGN_IN

AUTH = "utils/youtube_auth.py"
README = Path(__file__).resolve().parent.parent / "README.md"
ONLY_THIS_API = "Under the key's API restrictions, allow only YouTube Data API v3."
NO_KEY = {"YOUTUBE_API_KEY": None}


class AccessTest(ScriptCase, unittest.TestCase):

    def write_old_key(self):
        self.claude.mkdir()
        (self.claude / "youtube-credentials.json").write_text(json.dumps({"api_key": "OLD-FILE-KEY"}))

    def test_old_key_file_is_named_but_not_used(self):
        self.write_old_key()
        result = self.run_script(AUTH, "--check", "api_key", env=NO_KEY)
        error = self.assert_failed(result)
        self.assertNotIn("OLD-FILE-KEY", result.stdout + result.stderr)
        self.assertIn("no longer used", error["old_key_file"])
        self.assertIn("later sessions", error["next_step"])

    @unittest.skipIf(os.name == "nt", "the printed command is for PowerShell there")
    def test_printed_command_sets_the_variable(self):
        self.write_old_key()
        error = self.assert_failed(self.run_script(AUTH, "--check", "api_key", env=NO_KEY))
        shell = subprocess.run(["sh", "-c", error["command"] + '; printf %s "$YOUTUBE_API_KEY"'],
                               env={**os.environ, "HOME": str(self.home)}, capture_output=True,
                               text=True, timeout=30)
        self.assertEqual(shell.stdout, "OLD-FILE-KEY")

    def test_missing_key(self):
        for value in (None, "", "  "):
            error = self.assert_failed(self.run_script(AUTH, "--check", "api_key",
                                                       env={"YOUTUBE_API_KEY": value}))
            self.assertNotIn("command", error)
            self.assertIn(ONLY_THIS_API, error["next_step"])
        self.assertIn(ONLY_THIS_API, README.read_text(encoding="utf-8"))

    @unittest.skipUnless(HAS_GOOGLE, NEEDS_GOOGLE)
    def test_data_scripts_ignore_the_old_file(self):
        self.write_old_key()
        for script, argument in (("fetch_channel_data.py", CHANNEL_ID),
                                 ("search_competitor_videos.py", "cooking")):
            self.assert_failed(self.run_script(script, argument, env=NO_KEY))
        self.assertEqual(self.requests(), [])

    def test_check_shows_no_part_of_the_key(self):
        result = self.run_script(AUTH, "--check", "api_key")
        self.assertEqual(self.assert_ok(result)["status"], "ok")
        self.assertNotIn(FAKE_KEY[:4], result.stdout)
        self.assertNotIn(FAKE_KEY[-4:], result.stdout)

    def test_check_oauth(self):
        self.assertEqual(self.assert_failed(self.run_script(AUTH, "--check", "oauth"))["status"], "missing")
        self.token.parent.mkdir(parents=True)
        self.token.write_text("{broken")
        self.assertEqual(self.assert_failed(self.run_script(AUTH, "--check", "oauth"))["status"], "needs_auth")
        self.token.write_text('{"refresh_token": "SECRET"}')
        result = self.run_script(AUTH, "--check", "oauth")
        self.assertEqual(self.assert_ok(result)["status"], "ok")
        self.assertNotIn("SECRET", result.stdout)


@unittest.skipUnless(HAS_GOOGLE, NEEDS_GOOGLE)
class LoginTest(ScriptCase, unittest.TestCase):

    def login(self, setup, text="{}"):
        self.claude.mkdir(exist_ok=True)
        (self.claude / "youtube_client_secrets.json").write_text(text)
        return self.run_script(AUTH, "--login", setup=setup)

    def test_refused_without_a_person(self):
        self.assertIn("own terminal", self.assert_failed(self.login(""))["next_step"])

    def test_missing_and_damaged_client_file(self):
        self.assertIn("missing", self.assert_failed(self.run_script(AUTH, "--login"))["error"])
        result = self.login("sys.stdin.isatty = lambda: True", '{"SECRET": 1}')
        self.assertIn("not usable", self.assert_failed(result)["error"])
        self.assertNotIn("SECRET", result.stderr)

    def test_time_limit_and_no_library_text(self):
        result = self.login(SIGN_IN + """
def wait(self, port, timeout_seconds):
    raise RuntimeError(f"LIBRARY TEXT {timeout_seconds}")
Flow.run_local_server = wait
""")
        self.assertEqual(self.assert_failed(result)["reason"], "RuntimeError")
        self.assertNotIn("LIBRARY TEXT", result.stdout + result.stderr)

    def test_time_limit_is_passed_on_and_stdout_stays_json(self):
        result = self.login(SIGN_IN + """
answer = Flow.run_local_server
def wait(self, port, timeout_seconds):
    assert 0 < timeout_seconds <= 600
    print("Please visit this URL")
    return answer(self, port, timeout_seconds)
Flow.run_local_server = wait
""")
        self.assertEqual(self.assert_ok(result)["status"], "ok")
        self.assertIn("Please visit", result.stderr)

    def expired(self, failure):
        self.token.parent.mkdir(parents=True, exist_ok=True)
        self.token.write_text(json.dumps({"token": "t", "refresh_token": "r", "client_id": "c",
                                          "client_secret": "s", "expiry": "2020-01-01T00:00:00Z"}))
        result = self.run_script("fetch_video_analytics.py", "abcdefghijk", setup=SIGN_IN + f"""
from google.auth import exceptions
def refresh(self, request):
    raise exceptions.{failure}("LIBRARY TEXT")
Credentials.refresh = refresh
""")
        self.assertNotIn("LIBRARY TEXT", result.stdout + result.stderr)
        return self.assert_failed(result)

    def test_expired_sign_in(self):
        self.assertIn("--login", self.expired("RefreshError")["next_step"])

    def test_no_connection_is_not_a_lost_sign_in(self):
        self.assertIn("connection", self.expired("TransportError")["next_step"])


if __name__ == "__main__":
    unittest.main()
