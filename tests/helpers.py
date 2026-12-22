"""Run an execution script as a user would, with all HTTP answered by the test.

The real Google client library runs. Only the lowest level call that would reach
the network is replaced, so no test makes a request or needs a real key.
"""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

EXECUTION = Path(__file__).resolve().parent.parent / "skills" / "claude-youtube" / "execution"
FAKE_KEY = "FAKEKEYfakekey0123456789"
HAS_GOOGLE = all(
    importlib.util.find_spec(name) for name in ("googleapiclient", "google_auth_oauthlib")
)
NEEDS_GOOGLE = "needs google-api-python-client and google-auth-oauthlib"

DRIVER = r'''
import json, os, runpy, sys
import httplib2

os.umask(0o022)
script, answers, setup = sys.argv[1], json.loads(sys.argv[2]), sys.argv[3]

def request(self, uri, *args, **kwargs):
    for part, status, body in answers:
        if part in uri:
            if status == 0:
                raise OSError("could not reach " + uri)
            headers = {"status": str(status), "content-type": "application/json"}
            return httplib2.Response(headers), json.dumps(body).encode()
    raise AssertionError("unexpected request")

httplib2.Http.request = request
exec(setup)
sys.argv = [script] + sys.argv[4:]
runpy.run_path(script, run_name="__main__")
'''


def api_error(status, reason):
    """Error body in the shape the YouTube API uses."""
    return {"error": {"code": status, "message": "Request refused.",
                      "errors": [{"reason": reason}]}}


class ScriptCase:
    """Mixin that gives each test its own empty home folder."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.claude = self.home / ".claude"
        self.token = self.claude / ".tmp" / "youtube_oauth_token.json"

    def run_script(self, name, *args, answers=(), setup=""):
        env = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home),
               "YOUTUBE_API_KEY": FAKE_KEY}
        return subprocess.run(
            [sys.executable, "-c", DRIVER, str(EXECUTION / name),
             json.dumps(list(answers)), setup, *args],
            env=env, capture_output=True, text=True, timeout=60,
        )
