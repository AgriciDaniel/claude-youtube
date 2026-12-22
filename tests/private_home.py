"""Gives the whole test run an empty home folder, so that no test can reach a person's files.

Every test file imports this first. Scripts under test keep keys, sign-ins and saved
results in ~/.claude, and a test that forgot to set HOME would write there.
"""

import atexit
import os
import shutil
import tempfile

HOME = tempfile.mkdtemp(prefix="home of the tests ")
atexit.register(shutil.rmtree, HOME, ignore_errors=True)
os.environ.update(HOME=HOME, USERPROFILE=HOME)
for name in ("YOUTUBE_API_KEY", "CLAUDE_CONFIG_DIR", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME",
             "XDG_STATE_HOME"):
    os.environ.pop(name, None)
