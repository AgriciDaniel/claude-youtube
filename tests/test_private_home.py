"""No test may read or write the real home folder of the person who runs them."""

import private_home  # first, before anything reads the home folder

import ast
import os
import subprocess
import sys
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent


class PrivateHome(unittest.TestCase):
    def test_every_test_file_asks_for_it_first(self):
        files = sorted(TESTS.glob("test_*.py"))
        self.assertTrue(files)
        for path in files:
            with self.subTest(path.name):
                # The parsed code, not the text: an import inside the docstring does nothing.
                code = ast.parse(path.read_text("utf-8")).body
                first = next(line for line in code if isinstance(line, (ast.Import, ast.ImportFrom)))
                self.assertEqual(ast.unparse(first), "import private_home")

    def test_the_scripts_get_it_too(self):
        done = subprocess.run([sys.executable, "-I", "-c", "from pathlib import Path; print(Path.home())"],
                              capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(done.stdout.strip(), private_home.HOME)
        self.assertEqual(os.path.expanduser("~"), private_home.HOME)

    @unittest.skipIf(os.name == "nt", "the account database is not on Windows")
    def test_it_is_not_the_home_of_the_account(self):
        import pwd
        self.assertNotEqual(Path.home(), Path(pwd.getpwuid(os.getuid()).pw_dir))


if __name__ == "__main__":
    unittest.main()
