"""Installing, upgrading and removing the skill must never destroy a user's file.

Each test has its own home folder, with a space in its name, and installs from a
git repository made on the spot. The scripts run the way users run them: read
from a pipe by bash, or through Invoke-Expression by PowerShell if it is there.
"""

import private_home  # noqa: F401  first: no test may reach a person's files

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LIST = ".installed-files"
TOKEN = "youtube_oauth_token.json"


def snapshot(folder):
    """Every path below a folder with its content, link target or None for a folder."""
    found = {}
    for path in sorted(folder.rglob("*")):
        name = path.relative_to(folder).as_posix()
        if path.is_symlink():
            found[name] = "link to " + os.readlink(path)
        else:
            found[name] = path.read_bytes() if path.is_file() else None
    return found


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


class InstallerTests:
    """The same behaviour is asked of the bash and the PowerShell scripts."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.home = self.root / "home of a user"
        self.claude = self.home / ".claude"
        self.skills = self.claude / "skills"
        self.skill = self.skills / "youtube"
        self.agent = self.claude / "agents" / "youtube-reader.md"
        self.temp = self.root / "temp"
        self.source = self.root / "source repo"
        for path in (self.home, self.temp, self.source):
            path.mkdir()

        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith(("GIT_", "CLAUDE_YOUTUBE_"))}
        self.env.update(HOME=str(self.home), USERPROFILE=str(self.home),
                        TMPDIR=str(self.temp), LC_ALL="C", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_CONFIG_NOSYSTEM="1", CLAUDE_YOUTUBE_REPO=self.source.as_uri(),
                        POWERSHELL_TELEMETRY_OPTOUT="1", POWERSHELL_UPDATECHECK="Off",
                        XDG_CACHE_HOME=str(self.root / "ps"), XDG_DATA_HOME=str(self.root / "ps"),
                        XDG_CONFIG_HOME=str(self.root / "ps"))

        shutil.copytree(REPO / "skills" / "youtube", self.source / "skills" / "youtube",
                        ignore=shutil.ignore_patterns("__pycache__"))
        write(self.source / "agents" / "youtube-reader.md", "the agent\n")
        self.git("init", "--quiet", "--initial-branch=main")
        self.commit()

    def git(self, *args):
        # No background upkeep: it would change the source while a test compares it.
        subprocess.run(["git", "-C", str(self.source), "-c", "maintenance.auto=false",
                        "-c", "gc.auto=0", "-c", "user.name=t",
                        "-c", "user.email=t@example.invalid", *args],
                       env=self.env, check=True, capture_output=True, timeout=60)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", "x")

    def run_script(self, name, ok=True, **settings):
        """Run a script and check that it left nothing outside the home folder."""
        outside = [self.source, self.temp]
        before = [snapshot(folder) for folder in outside]
        result = self.start(name, {**self.env, **settings})
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        self.assertEqual([snapshot(folder) for folder in outside], before)
        self.assertEqual(list(self.claude.glob("youtube-install*")), [])
        # PowerShell breaks long error lines, so compare without line ends.
        return " ".join((result.stdout + result.stderr).split())

    def backups(self):
        folder = self.claude / "backups"
        return sorted(folder.iterdir()) if folder.exists() else []

    def assert_installed(self):
        installed = snapshot(self.skill)
        lines = installed.pop(LIST).decode().splitlines()
        self.assertEqual(installed, snapshot(self.source / "skills" / "youtube"))
        self.assertEqual(self.agent.read_text(), "the agent\n")
        listed = {line[66:]: line[:64] for line in lines if not line.startswith("#")}
        expected = {"skills/youtube/" + name: hashlib.sha256(data).hexdigest()
                    for name, data in installed.items() if data is not None}
        expected["agents/youtube-reader.md"] = hashlib.sha256(b"the agent\n").hexdigest()
        self.assertEqual(listed, expected)

    # Installing

    def test_fresh_install(self):
        self.run_script("install")
        self.assert_installed()
        self.assertEqual(self.backups(), [])

    def test_upgrade_from_the_old_script_keeps_edited_and_own_files(self):
        write(self.skill / "SKILL.md", "old")
        write(self.skill / "references" / "seo-playbook.md", "edited by the user")
        write(self.skill / "my notes.md", "mine")
        write(self.agent, "an agent of the user")
        write(self.skills / "other" / "SKILL.md", "another skill")
        before = snapshot(self.skill)
        output = self.run_script("install")
        self.assert_installed()
        [backup] = self.backups()
        self.assertEqual(snapshot(backup / "skills" / "youtube"), before)
        self.assertEqual((backup / "agents" / "youtube-reader.md").read_text(),
                         "an agent of the user")
        self.assertIn(str(backup), output)
        self.assertEqual((self.skills / "other" / "SKILL.md").read_text(), "another skill")

    def test_upgrade_from_the_readme_copy(self):
        old = self.skills / "claude-youtube"
        write(old / "SKILL.md", "old")
        write(old / "mine.md", "mine")
        before = snapshot(old)
        self.run_script("install")
        self.assert_installed()
        self.assertFalse(old.exists())
        [backup] = self.backups()
        self.assertEqual(snapshot(backup / "skills" / "claude-youtube"), before)

    def test_linked_checkout_loses_only_the_links(self):
        checkout = self.root / "checkout"
        write(checkout / "skill" / "SKILL.md", "work in progress")
        self.skills.mkdir(parents=True)
        self.skill.symlink_to(checkout / "skill")
        (self.skills / "claude-youtube").symlink_to(checkout / "renamed since")
        before = snapshot(checkout)
        output = self.run_script("install")
        self.assert_installed()
        self.assertFalse(self.skill.is_symlink())
        self.assertFalse((self.skills / "claude-youtube").is_symlink())
        self.assertEqual(snapshot(checkout), before)
        self.assertEqual(self.backups(), [])
        self.assertIn("run from your own checkout again", output)

    def test_second_install_keeps_the_first(self):
        self.run_script("install")
        (self.skill / "SKILL.md").write_text("edited")
        self.run_script("install")
        self.run_script("install")
        self.assert_installed()
        self.assertEqual(len(self.backups()), 2)
        self.assertEqual((self.backups()[0] / "skills" / "youtube" / "SKILL.md").read_text(),
                         "edited")

    def test_the_old_image_server_is_named_and_left(self):
        settings, state = self.claude / "settings.json", self.home / ".claude.json"
        server = {"command": "x", "env": {"PASSWORD": "not for the screen"}}
        write(settings, json.dumps({"mcpServers": {"nanobanana": server}}))
        write(state, json.dumps({"projects": {"/p": {"mcpServers": {"nanobanana": server}}}}, indent=2))
        before = settings.read_bytes(), state.read_bytes()
        output = self.run_script("install")
        self.assert_installed()
        self.assertIn(f"{settings} still names the MCP server nanobanana.", output)
        self.assertIn(f"{state} still names the MCP server nanobanana.", output)
        self.assertEqual(output.count("still names"), 2)
        self.assertIn("claude mcp remove nanobanana", output)
        self.assertNotIn("dataforseo", output)
        self.assertNotIn("not for the screen", output)
        self.assertEqual((settings.read_bytes(), state.read_bytes()), before)

    def test_the_extension_server_is_left_and_nobody_is_told_to_remove_it(self):
        settings, state = self.claude / "settings.json", self.home / ".claude.json"
        server = {"type": "http", "url": "https://mcp.example.invalid", "headers": {"A": "not for the screen"}}
        write(settings, '{"permissions": {"ask": ["mcp__dataforseo__api_request"]},\n\t"mcpServers" : {"dataforseo" :{}}}')
        write(state, json.dumps({"projects": {"/p": {"mcpServers": {"dataforseo": server}}}}, indent=3))
        before = settings.read_bytes(), state.read_bytes()
        output = self.run_script("install")
        self.assert_installed()
        for file in (settings, state):
            self.assertIn(f"{file} names the MCP server dataforseo. It was not changed", output)
        self.assertIn("Calls made through dataforseo cost money.", output)
        self.assertIn("so this copy of the skill is told to make none.", output)
        for wrong in ("remove", "no longer uses", "not for the screen"):
            self.assertNotIn(wrong, output)
        self.run_script("uninstall")
        self.assertEqual((settings.read_bytes(), state.read_bytes()), before)

    def test_no_note_without_a_server_of_that_name(self):
        write(self.claude / "settings.json", json.dumps(
            {"permissions": {"allow": ["mcp__dataforseo__x"]}, "mcpServers": {"other": {"args": ["nanobanana"]}}}))
        self.assertNotIn("the MCP server", self.run_script("install"))

    def test_failed_download_changes_nothing(self):
        missing = (self.root / "no such repo").as_uri()
        output = self.run_script("install", ok=False, CLAUDE_YOUTUBE_REPO=missing)
        self.assertIn("no such repo", output)
        self.assertIn("Nothing was changed", output)
        self.assertEqual(snapshot(self.home), {})

        write(self.skill / "SKILL.md", "old")
        before = snapshot(self.home)
        self.run_script("install", ok=False, CLAUDE_YOUTUBE_REPO=missing)
        output = self.run_script("install", ok=False, CLAUDE_YOUTUBE_REF="v9.9.9")
        self.assertIn("v9.9.9 not found", output)
        self.assertEqual(snapshot(self.home), before)

    def test_tag_is_installed_and_a_version_without_the_skill_is_refused(self):
        self.git("tag", "v1.0.0")
        write(self.source / "skills" / "youtube" / "later.md", "later")
        self.commit()
        self.run_script("install", CLAUDE_YOUTUBE_REF="v1.0.0")
        self.assertFalse((self.skill / "later.md").exists())
        self.assertTrue((self.skill / "SKILL.md").exists())

        self.git("rm", "--quiet", "skills/youtube/SKILL.md")
        self.commit()
        before = snapshot(self.home)
        output = self.run_script("install", ok=False)
        self.assertIn("no skills/youtube/SKILL.md", output)
        self.assertEqual(snapshot(self.home), before)

    def refuse_moves_of(self, folder):
        """A folder without write permission cannot be moved to another parent."""
        folder.chmod(0o555)
        self.addCleanup(lambda: folder.exists() and folder.chmod(0o755))

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root may move everything")
    def test_a_move_that_fails_undoes_the_ones_before(self):
        write(self.skill / "SKILL.md", "old")
        write(self.skill / "my notes.md", "mine")
        old = self.skills / "claude-youtube"
        write(old / "SKILL.md", "older")
        self.refuse_moves_of(old)
        before = snapshot(self.skills)
        output = self.run_script("install", ok=False)
        self.assertEqual(snapshot(self.skills), before)
        self.assertEqual(self.backups(), [])
        self.assertIn("could not be moved", output)
        self.assertIn("Everything was put back as it was", output)
        self.assertNotIn("Your earlier files are in", output)

        old.chmod(0o755)
        output = self.run_script("install")
        self.assert_installed()
        [backup] = self.backups()
        self.assertEqual(snapshot(backup / "skills"), before)
        self.assertIn(f"copy them back from {backup}", output)

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root may move everything")
    def test_a_late_failure_takes_the_new_copy_away_again(self):
        checkout = self.root / "checkout"
        write(checkout / "SKILL.md", "work in progress")
        self.skills.mkdir(parents=True)
        self.skill.symlink_to(checkout)
        write(self.skills / "claude-youtube" / "SKILL.md", "older")
        write(self.agent, "an agent of the user")
        write(self.claude / "backups" / "of another tool", "x")
        self.refuse_moves_of(self.agent.parent)
        before = snapshot(self.claude)
        output = self.run_script("install", ok=False)
        self.assertEqual(snapshot(self.claude), before)
        self.assertIn("Everything was put back as it was", output)

    # Removing

    def test_uninstall_removes_what_was_installed(self):
        self.run_script("install")
        write(self.skills / "other" / "SKILL.md", "another skill")
        self.run_script("uninstall")
        self.assertFalse(self.skill.exists())
        self.assertFalse(self.agent.exists())
        self.assertEqual((self.skills / "other" / "SKILL.md").read_text(), "another skill")
        self.assertEqual(self.backups(), [])

    def test_uninstall_keeps_changed_and_own_files(self):
        self.run_script("install")
        same = self.root / "elsewhere"
        shutil.copytree(self.skill / "templates", same)
        shutil.rmtree(self.skill / "templates")
        (self.skill / "templates").symlink_to(same)
        write(self.skill / "SKILL.md", "edited")
        write(self.skill / "references" / "my notes.md", "mine")
        write(self.agent, "edited agent")
        elsewhere = snapshot(same)

        for _ in range(2):  # a second run finds the same and changes nothing
            output = self.run_script("uninstall")
            left = snapshot(self.skill)
            left.pop(LIST)
            self.assertEqual(left, {"SKILL.md": b"edited", "references": None,
                                    "references/my notes.md": b"mine",
                                    "templates": f"link to {same}"})
            self.assertEqual(self.agent.read_text(), "edited agent")
            self.assertEqual(snapshot(same), elsewhere)
            for path in (self.skill / "SKILL.md", self.agent):
                self.assertIn(f"changed since the installation: {path}", output)
            for path in (self.skill / "references" / "my notes.md", self.skill / "templates"):
                self.assertIn(f"not from the installer: {path}", output)
            self.assertIn("still loads the skill", output)
        self.assertEqual(self.backups(), [])

    def test_uninstall_without_a_list_moves_the_folders(self):
        for name in ("youtube", "claude-youtube"):
            write(self.skills / name / "SKILL.md", name)
            write(self.skills / name / "mine.md", "mine")
        write(self.agent, "an agent of the user")
        before = snapshot(self.skills)
        output = self.run_script("uninstall")
        self.assertEqual(snapshot(self.skills), {})
        [backup] = self.backups()
        self.assertEqual(snapshot(backup / "skills"), before)
        self.assertEqual(self.agent.read_text(), "an agent of the user")
        self.assertIn(str(backup), output)

    def test_uninstall_of_a_linked_checkout_removes_the_links(self):
        self.skills.mkdir(parents=True)
        self.agent.parent.mkdir()
        self.skill.symlink_to(self.source / "skills" / "youtube")
        self.agent.symlink_to(self.source / "agents" / "youtube-reader.md")
        self.run_script("uninstall")  # also checks that the source did not change
        self.assertFalse(self.skill.is_symlink() or self.agent.is_symlink())

    def test_uninstall_names_saved_data_and_leaves_it(self):
        self.run_script("install")
        data = self.claude / ".tmp"
        ours = [TOKEN, "youtube_quota_2026-12-22.json", "channel_someone_2026-12-22.json",
                "transcript_abc_en.json"]
        for name in ours + ["of another tool.json"]:
            write(data / name, "{}")
        write(self.claude / "youtube-venv" / "pyvenv.cfg", "")
        before = snapshot(data)
        output = self.run_script("uninstall")
        self.assertEqual(snapshot(data), before)
        for name in ours:
            self.assertIn(name, output)
        self.assertNotIn("of another tool", output)
        self.assertIn("youtube-venv", output)
        self.assertTrue((self.claude / "youtube-venv" / "pyvenv.cfg").exists())
        self.assertIn("https://myaccount.google.com/linkedapps", output)

    def test_another_config_folder_is_named(self):
        for script in ("install", "uninstall"):
            output = self.run_script(script, CLAUDE_CONFIG_DIR=str(self.root / "elsewhere"))
            self.assertIn("The plugin has no such limit", output)
            self.assertNotIn("no such limit", self.run_script(script, CLAUDE_CONFIG_DIR=str(self.claude)))

    def test_uninstall_when_not_installed(self):
        self.assertIn("not installed", self.run_script("uninstall"))
        self.assertEqual(snapshot(self.home), {})


@unittest.skipIf(os.name == "nt", "the bash scripts are for macOS and Linux")
class BashTests(InstallerTests, unittest.TestCase):
    def start(self, name, env):
        return subprocess.run(["bash"], input=(REPO / f"{name}.sh").read_text(), env=env,
                              cwd=self.root, capture_output=True, text=True, timeout=120)


@unittest.skipIf(os.name == "nt", "the tests make links, which Windows refuses to most users")
@unittest.skipUnless(shutil.which("pwsh"), "needs PowerShell")
class PowerShellTests(InstallerTests, unittest.TestCase):
    def start(self, name, env):
        # Windows PowerShell 5.1 has no Get-FileHash when PowerShell 7 started the program that started it.
        command = "function Get-FileHash { throw 'Get-FileHash is not there' }; Get-Content -Raw -LiteralPath $env:SCRIPT_UNDER_TEST | Invoke-Expression"
        return subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", command],
                              env={**env, "SCRIPT_UNDER_TEST": str(REPO / f"{name}.ps1")},
                              cwd=self.root, capture_output=True, text=True, timeout=120)


if __name__ == "__main__":
    unittest.main()
