"""Every script starts from any folder in isolated mode and explains itself."""

import private_home  # noqa: F401  first: no test may reach a person's files

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

from helpers import EXECUTION, ScriptCase

SCRIPTS = ["fetch_channel_data.py", "fetch_transcript.py", "fetch_video_analytics.py",
           "search_competitor_videos.py", "channel_numbers.py", "count_text.py",
           "utils/quota_tracker.py", "utils/youtube_auth.py"]


class CommandLineTest(ScriptCase, unittest.TestCase):

    def run_isolated(self, name, *args):
        with tempfile.TemporaryDirectory() as folder:
            return subprocess.run([sys.executable, "-I", str(EXECUTION / name), *args], cwd=folder,
                                  env={**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home)},
                                  stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", timeout=60)

    def test_help(self):
        for name in SCRIPTS:
            with self.subTest(name):
                result = self.run_isolated(name, "--help")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("exit codes:", result.stdout)
                self.assertNotIn("python execution/", (EXECUTION / name).read_text(encoding="utf-8"))

    def test_intel_macs_get_a_package_that_exists_for_them(self):
        # cryptography has had no file for Intel Macs since version 49.
        text = (EXECUTION / "requirements.txt").read_text("utf-8")
        intel = "platform_machine == 'x86_64' and sys_platform == 'darwin'"
        found = re.findall(r"(?m)^cryptography==(\d+)\S* ; (.*?) \\$", text)
        self.assertEqual([int(version) < 49 for version, marker in found if marker == intel], [True])
        self.assertEqual(len(found), 2)

    def test_install_commands_load_nothing_from_the_current_folder(self):
        # Also when a person runs a script without -I.
        for code in ("", "sys.prefix = sys.base_prefix = 'x'"):
            result = subprocess.run(
                [sys.executable, "-c", f"import sys; {code or 'pass'}; sys.path.insert(0, {str(EXECUTION)!r}); "
                 "from utils.common import install_steps; print(install_steps())"],
                capture_output=True, encoding="utf-8", timeout=60)
            self.assertIn("-m", result.stdout, result.stderr)
            self.assertEqual(result.stdout.count(" -m "), result.stdout.count(" -I -m ")
                             + result.stdout.count('"-I" "-m"'))

    def test_wrong_option(self):
        for name in SCRIPTS:
            with self.subTest(name):
                result = self.run_isolated(name, "--no-such-option")
                self.assertEqual((result.returncode, result.stdout), (2, ""))
                self.assertIn("--help", json.loads(result.stderr)["next_step"])

    def test_old_python(self):
        for name in SCRIPTS:
            with self.subTest(name):
                error = self.assert_failed(self.run_script(name, "--help", setup="sys.version_info = (3, 9)"))
                self.assertIn("3.11", error["error"])

    @unittest.skipIf(os.name == "nt", "Windows does not use these permission bits")
    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root may write everywhere")
    def test_state_folder_that_cannot_be_written(self):
        self.claude.mkdir()
        self.claude.chmod(0o500)
        self.addCleanup(self.claude.chmod, 0o700)
        result = self.run_script("utils/quota_tracker.py", "--consume", "videos.list")
        self.assertIn("Could not save", json.loads(result.stderr)["warning"])
        self.assertEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
