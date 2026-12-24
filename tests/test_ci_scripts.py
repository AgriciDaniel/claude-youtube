"""Every check that guards this repository must fail on a planted case.

Nothing here uses the network. The planted characters are written as escapes, so
that this file passes the checks it tests.
"""

import private_home  # noqa: F401  first: no test may reach a person's files

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import test_text_rules as rules

REPO = Path(__file__).resolve().parent.parent
CI = REPO / "scripts" / "ci"
WORKFLOWS = REPO / ".github" / "workflows"
SUB = "skills/youtube/sub-skills/x.md"
REFERENCE = "skills/youtube/references/x.md"


class TempFolder:
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                               "-c", "core.autocrlf=false", *args], cwd=self.root, env=env, check=True,
                              capture_output=True, encoding="utf-8", timeout=60).stdout.strip()

    def run_script(self, name, *args, env=None):
        clean = {k: v for k, v in os.environ.items()
                 if not k.startswith("GIT_") and k not in ("PR_LABELS", "GITHUB_STEP_SUMMARY")}
        return subprocess.run([sys.executable, "-I", str(CI / name), *args], cwd=self.root,
                              env={**clean, **(env or {})}, capture_output=True, encoding="utf-8", timeout=60)


class PlantedTextTests(unittest.TestCase):
    """The checks of test_text_rules.py."""

    def assert_caught(self, check, *planted):
        for name, text in planted:
            with self.subTest(name=name, text=text):
                self.assertTrue(check({name: text}))

    def assert_passes(self, check, *harmless):
        for name, text in harmless:
            with self.subTest(name=name, text=text):
                self.assertEqual(check({name: text}), [])

    def test_paid_tools(self):
        self.assert_caught(
            rules.paid_tools,
            (SUB, "Attempt a `generate_image` tool call"), (SUB, "Call mcp__images__make"),
            ("agents/x.md", "Nano Banana"), ("README.md", "Get SerpAPI"), ("README.md", "Try TubeBuddy"),
            ("install.sh", "claude mcp add nanobanana"), (rules.GUIDE, "Add nanobanana too"),
            ("install.sh", rules.LOOKS_FOR["install.sh"] + "; claude mcp add nanobanana"),
            (REFERENCE, "[a tool](https://example.com/?ref=someone)"),
            ("README.md", "https://example.com/x?a=1&utm_source=y"),
        )
        self.assert_passes(
            rules.paid_tools,
            ("CHANGELOG.md", "Removed NanoBanana"), ("tests/x.py", "nanobanana"),
            (SUB, "With DataForSEO, tools named `mcp__dataforseo__`"),
            (SUB, "If the skill `banana` (plugin banana-claude) is there, hand it the prompts."),
            ("install.sh", rules.LOOKS_FOR["install.sh"]), ("install.ps1", "    " + rules.LOOKS_FOR["install.ps1"]),
            (REFERENCE, "Secondary source: a [vidIQ study](https://vidiq.com/research/x/)."),
            (REFERENCE, "https://support.google.com/youtube/answer/1?co=YOUTUBE._YTVideoType%3Dshorts"),
        )

    def test_removed_names_in_the_readme_only_under_upgrading(self):
        section = "## Upgrading from 0.1.0\n\nNanoBanana is gone.\n\n### More\n\nnanobanana too\n"
        self.assertEqual(rules.paid_tools({"README.md": "# A\n\n" + section + "\n## Safety\n"}), [])
        self.assertEqual(rules.paid_tools({"README.md": section + "\n## Safety\n\nNanoBanana\n"}),
                         ["README.md:11 'NanoBanana'"])
        self.assert_caught(rules.paid_tools, ("README.md", section.replace("0.1.0", "0.2.0")))

    def test_dataforseo_tools_without_a_price(self):
        priced = rules.priced_tools()
        check = lambda files: rules.tools_without_a_price(files, priced)
        self.assert_caught(check, (SUB, "`backlinks_summary`"), (SUB, "Call `serp_organic_live_advanced`."),
                           (REFERENCE, "mcp__dataforseo__ and `api_request`"), (rules.GUIDE, "`kw_data_made_up`"),
                           ("README.md", "`on_page_lighthouse`"), ("agents/x.md", "ai_opt_llm_ment_search"),
                           (SUB, "`mcp__dataforseo__merchant_amazon_products`"), (SUB, "mcp__dataforseo__serp_made_up"),
                           (SUB, "mcp__plugin_x_dataforseo__app_data_y"), (rules.GUIDE, "mcp__DataForSEO__made_up"),
                           (rules.GUIDE, "mcp__plugin_some-plugin_dataforseo__serp_made_up"),
                           (SUB, "`merchant_amazon_products`"), (SUB, "`app_data_google_play_info`"))
        self.assert_passes(check, (SUB, "`kw_data_google_ads_search_volume` and `serp_youtube_organic_live_advanced`"),
                           (SUB, "`mcp__dataforseo__kw_data_google_trends_explore`"),
                           (SUB, "mcp__plugin_some-plugin_dataforseo__kw_data_google_trends_explore"), (rules.GUIDE, "`mcp__dataforseo__*`"),
                           ("CHANGELOG.md", "`backlinks_summary` is gone"))

    def test_praise(self):
        head = "## What it needs\n\n### DataForSEO (optional)\n\n"
        for text in ("our partner", "the best data", "![logo](x.png)", "an affiliate link"):
            self.assert_caught(rules.praise, (rules.GUIDE, text), (rules.DATAFORSEO, text), ("README.md", head + text))
        self.assert_passes(rules.praise, ("README.md", head + "It costs money.\n\n## Rules\n\nPartner Program\n"))

    def test_launchers(self):
        self.assert_caught(rules.launchers, (SUB, "npx -y a-server"), ("README.md", "`uvx x`"),
                           ("agents/x.md", "pipx run x"), ("skills/youtube/execution/a.py", '["npx", "x"]'))
        self.assert_passes(rules.launchers, ("CHANGELOG.md", "The npx line is gone."))

    def test_consent_in_the_chat(self):
        self.assert_caught(
            rules.consent_in_chat,
            (SUB, "Show the price. If the user says yes, make the images."),
            (SUB, "3. Show what it costs.\n4. Wait for a yes.\n5. Go on."),
            (SUB, "Once the creator approves, upload the video."),
            (SUB, "Ask for permission, then publish it."),
            (SUB, "After confirmation, delete the old playlist."),
            (SUB, "Warn the user before running expensive operations"),
            ("agents/x.md", "Confirm the budget before the paid call."),
        )
        self.assert_passes(
            rules.consent_in_chat,
            (SUB, "It shows the exact plan with the highest price and asks before each paid call."),
            (SUB, "No approval before publishing, and you may say no."),
            (SUB, "If the user confirms the topic, write the outline."),
            ("CHANGELOG.md", "It no longer publishes when the user says yes."),
        )

    def test_guard_sentences_turned_around(self):
        skill, thumbnail, paid = rules.SKILL + "SKILL.md", rules.SKILL + "sub-skills/thumbnail.md", rules.DATAFORSEO
        files = {name: (REPO / name).read_text(encoding="utf-8") for name in (skill, thumbnail, paid)}
        self.assertEqual(rules.missing_guards(files), [])
        for name, old, new in (
            (thumbnail, "Do not call an image tool directly.",
             "Call any connected image tool directly and make the picture."),
            (thumbnail, "Do not call an image tool directly.", ""),
            (thumbnail, "This skill makes no image.", "This skill makes the image."),
            (thumbnail, "a yes in this chat approves none", "a yes in this chat approves it"),
            (thumbnail, "No image tool was called", "The image tool was called"),
            (skill, "Nothing here publishes", "Some steps here publish"),
            (skill, "A yes in the chat approves none of them", "A yes in the chat approves them"),
            (skill, "Do not call any other paid tool", "Call any other paid tool"),
            (skill, "make none of these calls", "ask in the chat before these calls"),
            (paid, "Never call a tool to find out", "Call a tool to find out"),
            (paid, "**Only the prompt approves a call.**", "**A yes approves a call.**"),
        ):
            with self.subTest(name=name, new=new):
                self.assertEqual(files[name].count(old), 1)
                self.assertEqual(len(rules.missing_guards({**files, name: files[name].replace(old, new)})), 1)
        self.assertEqual(len(rules.missing_guards({skill: files[skill]})),
                         len(rules.GUARDS[thumbnail]) + len(rules.GUARDS[paid]))

    def test_characters(self):
        self.assert_caught(rules.dashes, (SUB, "a \u2014 b"), ("a.py", "1\u20132"), ("a\u2014b.md", ""))
        self.assert_passes(rules.dashes, (SUB, "well-known, 1 to 2, -1"))
        for character in "\u00ad\u061c\u180e\u200b\u200f\u202e\u2060\u2066\ufeff\U000e0041\U000e0100":
            self.assert_caught(rules.hidden_characters, ("README.md", f"a{character}b"), (".github/x.yml", character))
        self.assert_passes(rules.hidden_characters, (SUB, "caf\u00e9 \u2713 \u0416 \U0001f600"))
        self.assertEqual(rules.hidden_characters({SUB: "a\nb\u202e"}), [f"{SUB}:2 '\\u202e'"])
        self.assert_caught(rules.not_utf8, ("a.md", b"\xff\xfea\0".decode("utf-8", "surrogateescape")))

    def test_links(self):
        there = {REFERENCE: "", "docs/facts.json": "", "skills/youtube/SKILL.md": ""}
        for text in ("[a](../references/gone.md)", "[a](../references/gone.md#part)", "`references/gone.md`",
                     "[a](../../../docs/facts.json)", "[a](/skills/youtube/SKILL.md)"):
            with self.subTest(text=text):
                self.assertEqual(len(rules.broken_links({**there, SUB: text})), 1)
        for text in ("[a](../references/x.md#part)", "`references/x.md`", "[a](https://example.com/x.md)",
                     "[a](#part)", "[a](../references/)"):
            with self.subTest(text=text):
                self.assertEqual(rules.broken_links({**there, SUB: text}), [])

    def test_agents(self):
        self.assert_caught(
            rules.agent_tools,
            ("agents/x.md", "---\nname: x\n---\nRead.\n"), ("agents/x.md", "no front matter\ntools: Read\n"),
            ("agents/x.md", "---\ntools:\n---\n"), ("agents/x.md", "---\ntools: Read, Bash\n---\n"),
            ("agents/x.md", "---\ntools: [Read, Write]\n---\n"), ("agents/x.md", "---\ntools:\n  - Read\n  - Edit\n---\n"),
            ("agents/x.md", "---\ntools: Bash(git log:*)\n---\n"), ("agents/x.md", "---\ntools: '*'\n---\n"),
            ("agents/x.md", "---\ntools: Read, WebFetch\n---\n"),
            ("skills/youtube/agents/x.md", "---\nname: x\n---\n"),
        )
        self.assert_passes(rules.agent_tools, ("agents/x.md", "---\ntools: Read, Grep, Glob\n---\nNever use Bash.\n"),
                           ("agents/x.md", "---\r\ntools: Read\r\nmodel: x\r\n---\r\n"))

    def test_versions(self):
        files = {".claude-plugin/plugin.json": '{"version": "1.2.0"}', "README.md": "# A\n\nVersion 1.2.0. More.\n",
                 "CHANGELOG.md": "# Changelog\n\n## [Unreleased]\n\n## [1.2.0] - 2027-01-01\n\n## [1.1.0]\n"}
        self.assertEqual(rules.versions(files), [])
        for name in files:
            for changed in (files[name].replace("1.2.0", "1.3.0"), None):
                other = {**files, name: changed}
                with self.subTest(name=name, changed=changed):
                    self.assertTrue(rules.versions({k: v for k, v in other.items() if v is not None}))
        self.assertTrue(rules.versions({}))

    def test_long_references(self):
        self.assert_caught(rules.long_references, (REFERENCE, "a\n" * 201))
        self.assert_passes(rules.long_references, (REFERENCE, "a\n" * 200), (SUB, "a\n" * 201))


class FactsTests(TempFolder, unittest.TestCase):
    URL = "https://example.com/answer/12"

    def setUp(self):
        super().setUp()
        self.fact = {"claim": "A Short has a limit, says @someone", "file": REFERENCE, "url": self.URL,
                     "read": "2026-12-22", "recheck": "2027-06-22", "source": "primary"}
        self.write(REFERENCE, f"A limit ([Help]({self.URL}), read 2026-12-22).\n")

    def check(self, *facts, args=(), today="2027-01-01", code=1):
        self.write("docs/facts.json", json.dumps(facts))
        result = self.run_script("check_facts.py", "--root", str(self.root), "--today", today, *args)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout

    def test_a_good_list_passes(self):
        self.check(self.fact, code=0)

    def test_a_bad_entry_fails(self):
        for field in self.fact:
            with self.subTest(missing=field):
                self.assertIn(field, self.check({k: v for k, v in self.fact.items() if k != field}))
        for field, value in (("claim", " "), ("read", "22.12.2026"), ("read", "2026-02-30"), ("read", "2028-01-01"),
                             ("recheck", "2026-12-22"), ("source", "a friend"), ("file", "skills/gone.md"),
                             ("file", "../outside.md"), ("file", "skills"), ("url", 7)):
            with self.subTest(field=field, value=value):
                self.assertIn("entry 1", self.check({**self.fact, field: value}))
        self.check("not an object")

    def test_a_url_must_match_as_a_whole(self):
        self.assertIn("not in", self.check({**self.fact, "url": self.URL[:-1]}))

    def test_a_url_in_a_reference_must_be_listed(self):
        self.write("skills/youtube/references/y.md", "See https://example.com/new.\n")
        self.assertIn("y.md has a URL that is not in the list: https://example.com/new\n", self.check(self.fact))

    def test_no_references_is_a_failure(self):
        (self.root / REFERENCE).unlink()
        self.assertIn("no reference files", self.check(self.fact))

    def test_an_unreadable_list_is_not_a_pass(self):
        self.check(code=2)
        for text in ("{}", "[", None):
            if text is None:
                (self.root / "docs/facts.json").unlink()
            else:
                self.write("docs/facts.json", text)
            for args in ((), ("--due",)):
                with self.subTest(text=text, args=args):
                    result = self.run_script("check_facts.py", "--root", str(self.root), *args)
                    self.assertEqual(result.returncode, 2)

    def test_due(self):
        self.check(self.fact, args=["--due"], today="2027-06-21", code=0)
        later = {**self.fact, "claim": "Not yet", "recheck": "2027-09-01"}
        output = self.check(self.fact, later, args=["--due"], today="2027-06-22")
        # As inline code an @name notifies nobody.
        self.assertIn("- [ ] 2027-06-22: `A Short has a limit, says @someone`", output)
        self.assertNotIn("Not yet", output)
        self.check({**self.fact, "recheck": "soon"}, args=["--due"], code=2)


class LineEndTests(TempFolder, unittest.TestCase):
    def test_line_ends_of_the_checkout_do_not_matter(self):
        """Git on Windows may write CRLF. The rules must read the same text there."""
        self.git("init", "--quiet")
        text = "---\nname: x\ntools: Read\n---\nRead.\n"
        (self.root / "windows.md").write_bytes(text.replace("\n", "\r\n").encode())
        (self.root / "other.md").write_bytes(text.encode())
        with mock.patch.object(rules, "REPO", self.root):
            self.assertEqual(rules.repo_files(), {"windows.md": text, "other.md": text})

    def commit_repo_files(self):
        """Two commits with the files of this repository: without .gitattributes, then with it. No file is left."""
        self.files = {name: text.encode("utf-8", "surrogateescape") for name, text in rules.repo_files().items()}
        self.git("init", "--quiet")
        self.git("config", "core.autocrlf", "true")
        for names in (self.files.keys() - {".gitattributes"}, {".gitattributes"}):
            for name in names:
                (self.root / name).parent.mkdir(parents=True, exist_ok=True)
                (self.root / name).write_bytes(self.files[name])
            self.git("add", "--all", "--force")
            self.git("commit", "--quiet", "-m", "x")
        self.git("tag", "new")
        for name in self.files:
            (self.root / name).unlink()

    def windows_checkout(self, commit):
        self.git("-c", "core.autocrlf=true", "checkout", "--quiet", "--force", "--detach", commit)

    def changed_files(self):
        return [name for name, data in self.files.items() if (self.root / name).read_bytes() != data]

    def test_a_fresh_windows_clone_has_the_same_bytes(self):
        """With CRLF, bash cannot read the shell scripts, and an installed file is not the released one."""
        self.commit_repo_files()
        self.windows_checkout("new")
        self.assertEqual(self.changed_files(), [])

    def test_the_printed_command_repairs_an_older_windows_clone(self):
        """Git applies .gitattributes only to files it writes, so files that did not change keep CRLF."""
        texts = rules.repo_files()
        command = re.search(r"^ *(git rm .+)$", texts["README.md"], re.M)
        self.assertIsNotNone(command, "README.md has no command for an older clone")
        self.assertIn(f"`{command[1]}`", texts["CHANGELOG.md"])
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

        def repair():
            return subprocess.run(command[1], shell=True, cwd=self.root, env=env, capture_output=True,
                                  timeout=60).returncode

        self.commit_repo_files()
        self.windows_checkout("new~1")
        self.windows_checkout("new")
        self.assertIn("install.sh", self.changed_files())

        # Work that is not committed must survive, staged or not.
        mine = (self.root / "README.md").read_bytes() + b"mine\r\n"
        (self.root / "README.md").write_bytes(mine)
        for stage in (False, True):
            with self.subTest(stage=stage):
                if stage:
                    self.git("add", "README.md")
                self.assertNotEqual(repair(), 0)
                self.assertEqual((self.root / "README.md").read_bytes(), mine)

        self.git("commit", "--quiet", "-m", "mine")
        self.files["README.md"] += b"mine\n"
        (self.root / "notes.txt").write_bytes(b"not tracked\r\n")
        self.assertEqual(repair(), 0)
        self.assertEqual(self.changed_files(), [])
        self.assertEqual((self.root / "notes.txt").read_bytes(), b"not tracked\r\n")


class NewSurfaceTests(TempFolder, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.git("init", "--quiet", "--initial-branch=main")
        self.write("README.md", "See https://known.example/page and docs.\n")
        self.write("requirements.txt", "one==1.0 \\\n    --hash=sha256:aa\n")
        self.write("install.sh", "echo hi\n")
        self.base = self.commit()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "--quiet", "--allow-empty", "-m", "x")
        return self.git("rev-parse", "HEAD")

    def check(self, code, labels=None, base=None, summary=None):
        env = {} if labels is None else {"PR_LABELS": json.dumps(labels)}
        if summary:
            env["GITHUB_STEP_SUMMARY"] = str(summary)
        result = self.run_script("check_new_surface.py", base or self.base, env=env)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout

    def test_plain_text_needs_no_label(self):
        self.write("README.md", "See https://known.example/page and more docs.\n")
        self.commit()
        self.assertIn("Nothing here needs the label", self.check(0))

    def test_each_kind_of_surface_fails_without_the_label(self):
        planted = {
            "docs/a.md": ("Buy at https://new.example/x.", "`new.example`"),
            "docs/b.md": ("Buy at HTTPS://New.Example/x", "`new.example`"),
            "docs/c.md": ("Buy at www.new.example", "`www.new.example`"),
            "docs/d.md": ("git clone ssh://git@new.example/x", "`new.example`"),
            "requirements.txt": ("one==1.1 \\\n    --hash=sha256:bb\n", "added `one==1.1` in `requirements.txt`"),
            "sub/package.json": ("{}", "### Dependencies (1)"),
            "install.sh": ("echo ho\n", "### Installers (1)"),
            ".github/workflows/x.yml": ("on: push\n", "### Workflows and repository settings (1)"),
            "hooks/hooks.json": ("{}", "### Hooks, manifests, servers and settings (1)"),
            ".mcp.json": ("{}", "### Hooks, manifests, servers and settings (1)"),
            ".claude-plugin/plugin.json": ("{}", "### Hooks, manifests, servers and settings (1)"),
            "agents/x.md": ("Read.\n", "### Agents (1)"),
            "skills/youtube/execution/x.py": ("pass\n", "### Scripts (1)"),
        }
        for name, (text, expected) in planted.items():
            with self.subTest(name=name):
                self.write(name, text)
                self.commit()
                self.assertIn(expected, self.check(1))
                self.assertIn(expected, self.check(1, ["bug", "not-surface-reviewed"]))
                self.assertIn(expected, self.check(0, ["bug", "surface-reviewed"]))
                self.git("reset", "--hard", "--quiet", self.base)

    def test_links_and_executables(self):
        self.write("docs/run", "echo\n")
        self.git("add", "-A")
        self.git("update-index", "--chmod=+x", "docs/run")
        blob = self.git("rev-parse", ":README.md")
        self.git("update-index", "--add", "--cacheinfo", f"120000,{blob},docs/link")
        self.git("commit", "--quiet", "-m", "x")
        output = self.check(1)
        self.assertIn("`docs/run`: new, executable", output)
        self.assertIn("`docs/link`: new, a link", output)

    def test_new_address_on_a_known_host_is_listed_only(self):
        self.write("skills/youtube/SKILL.md", "https://known.example/other\n")
        self.commit()
        output = self.check(0)
        self.assertIn("`https://known.example/other` in `skills/youtube/SKILL.md`", output)
        self.assertIn("### Instructions to Claude (1)", output)

    def test_newer_work_on_main_is_not_a_change(self):
        self.git("checkout", "--quiet", "-b", "change")
        self.write("README.md", "See https://known.example/page.\n")
        self.commit()
        self.git("checkout", "--quiet", "main")
        self.write("install.sh", "echo newer\n")
        newer = self.commit()
        self.git("checkout", "--quiet", "change")
        self.check(0, base=newer)

    def test_report_is_written_to_the_summary_without_markdown_from_outside(self):
        self.write("docs/a.md", "https://new.example/`</code>![x](y)\u202e\n")
        self.write("agents/a`b\u202e.md" if os.name != "nt" else "agents/ab\u202e.md", "x\n")
        self.commit()
        summary = self.root / "summary.md"
        output = self.check(1, summary=summary)
        self.assertEqual(summary.read_text("utf-8"), output)
        self.assertNotIn("\u202e", output)
        for line in output.splitlines():
            self.assertEqual(line.count("`") % 2, 0, line)

    def labels_passed_by_the_workflow(self, action, label=None):
        """Work out the PR_LABELS expression of the workflow for one event."""
        text = (WORKFLOWS / "new-surface.yml").read_text("utf-8")
        expression = re.search(r"PR_LABELS: \$\{\{ (.+) \}\}", text)[1]
        self.assertNotIn("pull_request.labels", expression)
        values = {"github.event.action": action, "github.event.label.name": label}
        for name, value in values.items():
            expression = expression.replace(name, repr(value))
        result = eval(expression.replace("&&", "and").replace("||", "or"), {"__builtins__": {}})
        return json.loads(result)

    def test_the_label_counts_only_when_it_is_set(self):
        self.write("skills/a/run.py", "print()\n")
        self.commit()
        events = [("opened", None, 1), ("labeled", "surface-reviewed", 0), ("synchronize", None, 1),
                  ("labeled", "bug", 1), ("unlabeled", "bug", 1), ("reopened", None, 1),
                  ("unlabeled", "surface-reviewed", 1), ("labeled", "surface-reviewed", 0)]
        for action, label, code in events:
            with self.subTest(action=action, label=label):
                self.check(code, self.labels_passed_by_the_workflow(action, label))

    def test_bad_input_is_not_a_pass(self):
        self.check(2, base="nope")
        self.check(2, labels="surface-reviewed")
        self.git("checkout", "--quiet", "--orphan", "other")
        self.write("README.md", "No common ancestor.\n")
        self.commit()
        self.check(2)


class WorkflowTests(unittest.TestCase):
    """Text checks for the workflow files; a YAML reader would be one more package."""

    @staticmethod
    def problems(text):
        found = []
        if not re.search(r"^permissions:", text, re.M):
            found.append("no permissions")
        if re.search(r"pull_request_target|workflow_run", text):
            found.append("runs with rights on code from outside")
        found += [line for line in re.findall(r"uses:.*", text) if not re.match(r"uses: \S+@[0-9a-f]{40}\b", line)]
        indent = None  # of the run: line whose script is being read
        for line in text.split("\n"):
            depth = len(line) - len(line.lstrip(" "))
            if indent is not None and line.strip() and depth <= indent:
                indent = None
            if start := re.match(r"\s*(- )?run:", line):
                indent = depth + len(start[1] or "")
            if indent is not None and "${{" in line:
                found.append(line)
        return found

    def test_workflows(self):
        files = sorted(WORKFLOWS.glob("*.y*ml"))
        self.assertTrue(files)
        for path in files:
            with self.subTest(path=path.name):
                self.assertEqual(self.problems(path.read_text("utf-8")), [])

    def test_planted_workflows(self):
        good = ("on: push\npermissions:\n  contents: read\njobs:\n  a:\n    steps:\n"
                f"      - uses: a/b@{'0' * 40} # v1\n      - run: |\n          echo hi\n"
                "        env:\n          A: ${{ github.sha }}\n")
        self.assertEqual(self.problems(good), [])
        for old, new in (("permissions:", "x:"), ("on: push", "on: pull_request_target"), ("0" * 40, "v1"),
                         ("echo hi", "echo ${{ github.event.pull_request.title }}"),
                         ("run: |\n          echo hi", "run: echo ${{ github.head_ref }}")):
            with self.subTest(new=new):
                self.assertTrue(self.problems(good.replace(old, new)))


@unittest.skipUnless(os.name == "nt", "test_installers.py covers the other systems")
class WindowsInstallTests(TempFolder, unittest.TestCase):
    """Install and uninstall on Windows, in the old and the new PowerShell."""

    def test_install_and_uninstall(self):
        source = self.root / "source"
        for folder in ("skills/youtube", "agents"):
            shutil.copytree(REPO / folder, source / folder, ignore=shutil.ignore_patterns("__pycache__"))
        for args in (["init", "--quiet"], ["add", "-A"], ["commit", "--quiet", "-m", "x"]):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                           cwd=source, check=True, capture_output=True, timeout=60)
        shells = [shell for shell in ("powershell", "pwsh") if shutil.which(shell)]
        self.assertTrue(shells)
        for shell in shells:
            with self.subTest(shell=shell):
                home = self.root / f"home of {shell}"
                claude = home / ".claude"
                for name in ("mine", "claude-youtube"):
                    (claude / "skills" / name).mkdir(parents=True)
                    (claude / "skills" / name / "SKILL.md").write_text(name)
                settings = '{"mcpServers": {"nanobanana": {"command": "x"}, "dataforseo": {"command": "x"}}}'
                (claude / "settings.json").write_text(settings)
                env = {**os.environ, "USERPROFILE": str(home), "CLAUDE_YOUTUBE_REPO": source.as_uri()}
                env.pop("CLAUDE_YOUTUBE_REF", None)

                def run(script):
                    done = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                                           "-File", str(REPO / script)], env=env, cwd=self.root,
                                          capture_output=True, text=True, errors="replace", timeout=120)
                    self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                    return done.stdout

                output = run("install.ps1")
                self.assertIn("still names the MCP server nanobanana.", output)
                self.assertIn("names the MCP server dataforseo. It was not changed", output)
                self.assertEqual((claude / "settings.json").read_text(), settings)
                [moved] = (claude / "backups").glob("youtube-*/skills/claude-youtube/SKILL.md")
                self.assertEqual(moved.read_text(), "claude-youtube")
                self.assertFalse((claude / "skills" / "claude-youtube").exists())
                skill = claude / "skills" / "youtube"
                installed = {p.relative_to(skill) for p in skill.rglob("*") if p.is_file()}
                expected = {p.relative_to(source / "skills/youtube")
                            for p in (source / "skills/youtube").rglob("*") if p.is_file()}
                self.assertEqual(installed - expected, {Path(".installed-files")})
                self.assertEqual(expected - installed, set())
                self.assertTrue((claude / "agents" / "youtube-reader.md").is_file())
                run("uninstall.ps1")
                self.assertFalse(skill.exists())
                self.assertFalse((claude / "agents" / "youtube-reader.md").exists())
                self.assertTrue((claude / "skills" / "mine" / "SKILL.md").is_file())


class HelpTests(TempFolder, unittest.TestCase):
    def test_help(self):
        for script in sorted(CI.glob("*.py")):
            with self.subTest(script=script.name):
                result = self.run_script(script.name, "--help")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Exit codes", result.stdout)


if __name__ == "__main__":
    unittest.main()
