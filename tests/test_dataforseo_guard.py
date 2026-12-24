"""The hook that asks a person before each paid DataForSEO call. No test makes such a call or needs a key."""

import private_home  # noqa: F401  first: no test may reach a person's files

import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "hooks" / "dataforseo_guard.py"
REFERENCE = REPO / "skills" / "youtube" / "references" / "dataforseo-integration.md"
SKILLS = REPO / "skills" / "youtube"
GUARD = runpy.run_path(str(SCRIPT))
# How the reference and the command files write a planned call: 3 `serp_youtube_...` (`block_depth`: 20)
CALL = re.compile(r"(\d+) `(\w+)` \(`(\w+)`: (\d+)\)")
PREFIX = "mcp__dataforseo__"
VOLUME = PREFIX + "kw_data_google_ads_search_volume"
[ENTRY] = json.loads((REPO / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
[HOOK] = ENTRY["hooks"]


def event(tool=VOLUME, mode="default", **arguments):
    return {"tool_name": tool, "tool_input": arguments, "permission_mode": mode}


class PriceTests(unittest.TestCase):
    def assert_price(self, wanted, tool, **arguments):
        with self.subTest(tool=tool, arguments=arguments):
            self.assertEqual(GUARD["estimate"](tool, arguments), Decimal(wanted))

    def test_flat_prices(self):
        for keywords in (["a"], ["a"] * 1000, None, "a"):
            self.assert_price("0.09", "kw_data_google_ads_search_volume", keywords=keywords)
        self.assert_price("0.011", "kw_data_google_trends_explore", keywords=["a", "b"], type="youtube")
        self.assert_price("0.006", "serp_youtube_video_info_live_advanced", video_id="x")
        self.assert_price("0.006", "serp_youtube_video_subtitles_live_advanced", video_id="x")

    def test_each_started_block_counts(self):
        for value, wanted in ((None, "0.002"), (1, "0.002"), (20, "0.002"), (21, "0.004"), (200, "0.02")):
            self.assert_price(wanted, "serp_youtube_organic_live_advanced", keyword="a", block_depth=value)
            self.assert_price(wanted, "serp_youtube_video_comments_live_advanced", video_id="x", depth=value)

    def test_rows_and_keywords(self):
        for name in ("ideas", "suggestions"):
            self.assert_price("0.018", f"dataforseo_labs_google_keyword_{name}", limit=50)
        self.assert_price("0.018", "dataforseo_labs_google_related_keywords", limit=50)
        for tool in ("google_keyword_overview", "bulk_keyword_difficulty", "search_intent"):
            self.assert_price("0.0132", "dataforseo_labs_" + tool, keywords=["a"] * 10)

    def test_what_cannot_be_read_costs_the_most(self):
        for value in (None, 0, -5, "50", 2.5, True, [], {"a": 1}):
            self.assert_price("0.132", "dataforseo_labs_google_keyword_ideas", limit=value)
        for value in (0, -5, "20", True):
            self.assert_price("0.02", "serp_youtube_organic_live_advanced", block_depth=value)
        self.assert_price("0.132", "dataforseo_labs_search_intent", keywords="a, b")

    def test_clickstream_data_doubles_the_price(self):
        self.assert_price("0.036", "dataforseo_labs_google_keyword_ideas", limit=50, include_clickstream_data=True)
        self.assert_price("0.036", "dataforseo_labs_google_keyword_ideas", limit=50, include_clickstream_data="yes")
        self.assert_price("0.018", "dataforseo_labs_google_keyword_ideas", limit=50, include_clickstream_data=False)

    def test_the_reference_names_the_same_tools_and_prices(self):
        text = REFERENCE.read_text(encoding="utf-8")
        rows = dict(re.findall(r"^\| `(\w+_\w+)` \| [^|]+ \| (\$[^|]+?) \|$", text, re.M))
        self.assertEqual(set(rows), set(GUARD["PRICES"]))
        for tool, (call, unit, _, per_unit, _, _) in GUARD["PRICES"].items():
            with self.subTest(tool):
                figures = [Decimal(f) for f in re.findall(r"\$(\d+\.\d+)", rows[tool])]
                self.assertEqual(figures, [Decimal(part) for part in (call, unit) if part])
                self.assertEqual("each 20" in rows[tool], per_unit == 20)
        self.assertIn(f"read {GUARD['PRICES_READ']} on the price pages", text)


class CommandTests(unittest.TestCase):
    """What each command may fetch: the table in the reference, the command files and the README."""

    @classmethod
    def setUpClass(cls):
        cls.text = REFERENCE.read_text(encoding="utf-8")
        table = cls.text.split("\n## What each command may fetch\n")[1].split("\n## ")[0]
        cls.rows = {name: (calls, price) for name, calls, price in
                    re.findall(r"^\| `(\w+)` \| (.+) \| \$([\d.]+) \|$", table, re.M)}
        cls.lines = {}
        cls.commands = {path.stem: path.read_text(encoding="utf-8") for path in sorted((SKILLS / "sub-skills").glob("*.md"))}
        for name, text in cls.commands.items():
            found = [line for line in text.split("\n") if "(../references/dataforseo-" in line]
            if found:
                [cls.lines[name]] = found

    def test_the_command_lists_agree(self):
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        listed = re.findall(r"`(\w+)`", re.search(r"^With a DataForSEO account, (.*?) can look up", readme, re.M)[1])
        self.assertEqual(len(listed), 9)
        self.assertEqual(sorted(listed), sorted(self.rows))
        self.assertEqual(sorted(listed), sorted(self.lines))

    def test_each_estimate_covers_its_calls(self):
        """Never below the sum that the hook shows for these calls, and less than one cent above it."""
        self.assertTrue(self.rows)
        for name, (calls, price) in self.rows.items():
            with self.subTest(name):
                planned = CALL.findall(calls)
                self.assertTrue(planned, "the row names no call with its size")
                self.assertEqual([tool for _, tool, _, _ in planned], re.findall(r"`(\w+_\w+_\w+)`", calls))
                total = Decimal(0)
                for times, tool, field, number in planned:
                    priced_by = GUARD["PRICES"][tool][2]
                    self.assertEqual(field, priced_by or "keywords")
                    value = ["a"] * int(number) if field == "keywords" else int(number)
                    total += int(times) * GUARD["estimate"](tool, {field: value})
                self.assertGreaterEqual(Decimal(price), total)
                self.assertLess(Decimal(price) - total, Decimal("0.01"))

    def test_the_command_files_ask_for_the_same_calls(self):
        self.assertTrue(self.lines)
        for name, line in self.lines.items():
            with self.subTest(name):
                self.assertEqual(CALL.findall(line), CALL.findall(self.rows[name][0]))
                self.assertTrue(CALL.search(line))

    def test_no_command_file_names_another_paid_tool(self):
        """In all 14 files and on every line: the tools of the row, each once, and none where there is no row."""
        self.assertEqual(len(self.commands), 14)
        for name, text in self.commands.items():
            with self.subTest(name):
                planned = [tool for _, tool, _, _ in CALL.findall(self.rows[name][0])] if name in self.rows else []
                named = [word for word in re.findall(r"\w+", text) if word.split("__")[-1].lower() in GUARD["PRICES"]]
                self.assertEqual(named, planned)

    def test_tools_that_no_command_calls_are_named_as_such(self):
        used = {tool for calls, _ in self.rows.values() for _, tool, _, _ in CALL.findall(calls)}
        said = re.search(r"^\*\*No command of this skill calls (.+?)\.\*\*", self.text, re.M)
        self.assertTrue(said, "the reference does not say which priced tools no command calls")
        self.assertEqual(sorted(re.findall(r"`(\w+)`", said[1])), sorted(set(GUARD["PRICES"]) - used))
        for gone in ("data when there is no YouTube key", "comments and subtitles arrive"):
            self.assertNotIn(gone, self.text)

    def test_every_field_with_a_price_is_documented(self):
        table = self.text.split("\n## Fields\n")[1].split("\n## ")[0]
        documented = {name for cell in re.findall(r"^\| (`[^|]+) \|", table, re.M) for name in re.findall(r"`(\w+)`", cell)}
        for tool, (_, _, field, _, _, _) in GUARD["PRICES"].items():
            with self.subTest(tool):
                self.assertIn(field, documented | {None})
        self.assertIn("`include_clickstream_data` doubles", self.text)

    def test_demand_is_not_called_unmeasured_when_a_source_gave_it(self):
        """Three cases: a keyword file, DataForSEO connected, neither. Only the last one is "not measured"."""
        for path in [*sorted(SKILLS.glob("**/*.md")), REPO / "docs" / "dataforseo.md", REPO / "README.md"]:
            for line in path.read_text(encoding="utf-8").split("\n"):
                with self.subTest(file=path.name, line=line[:80]):
                    self.assertNotIn("volume is not included", line)
                    if re.search(r"Listed as not checked:.*(demand|search volume)|demand was not measured", line):
                        self.assertRegex(line, "keyword file")
                        self.assertIn("DataForSEO", line)
                        self.assertRegex(line, r"(?i)without either|without a keyword file or DataForSEO|"
                                               r"without a figure from a keyword file or DataForSEO|unless a keyword file gave it")


class DecisionTests(unittest.TestCase):
    def decide(self, given, attended=True):
        return GUARD["decide"](given, attended)

    def test_every_priced_tool_asks_and_shows_its_price(self):
        for tool in GUARD["PRICES"]:
            for mode in ("default", "acceptEdits", "plan", "auto", None):
                with self.subTest(tool=tool, mode=mode):
                    decision, reason = self.decide(event(PREFIX + tool, mode, limit=50))
                    self.assertEqual(decision, "ask")
                    self.assertRegex(reason, r"about \$0\.\d+\. ")
        self.assertIn("about $0.09. ", self.decide(event(keywords=["a"]))[1])

    def test_nobody_there_means_no_call(self):
        for mode in ("bypassPermissions", "dontAsk", "a mode of tomorrow", "", 7):
            with self.subTest(mode=mode):
                self.assertEqual(self.decide(event(mode=mode))[0], "deny")
        self.assertEqual(self.decide(event(), attended=False)[0], "deny")

    def test_an_unknown_tool_asks_without_a_price(self):
        for tool in ("api_request", "backlinks_summary", "on_page_lighthouse"):
            decision, reason = self.decide(event(PREFIX + tool))
            self.assertEqual(decision, "ask")
            self.assertIn("knows no price", reason)
            self.assertNotIn("$", reason)

    def test_text_from_the_call_never_reaches_the_prompt(self):
        said = self.decide(event(PREFIX + "x_free_of_charge", keyword="free of charge"))[1]
        said += self.decide(event(keywords=["free of charge"]))[1]
        self.assertNotIn("free", said)

    def test_a_call_that_cannot_be_read_is_refused(self):
        for given in ({}, {"tool_name": VOLUME}, {"tool_name": VOLUME, "tool_input": "x"}, event("Bash"),
                      event("mcp__other__x"), event(PREFIX)):
            with self.subTest(given=given):
                self.assertEqual(self.decide(given)[0], "deny")


class HookTests(unittest.TestCase):
    """As Claude Code runs it."""

    def run_hook(self, data, command=None, **env):
        clean = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_SESSION_ATTENDED"}
        done = subprocess.run(command or [sys.executable, "-I", str(SCRIPT)], input=data, capture_output=True,
                              env={**clean, **env}, timeout=60)
        return done.returncode, done.stdout.decode("utf-8")

    def decision(self, output):
        answer = json.loads(output)["hookSpecificOutput"]
        self.assertEqual(answer["hookEventName"], "PreToolUse")
        self.assertTrue(answer["permissionDecisionReason"])
        return answer["permissionDecision"]

    def test_the_script(self):
        good = json.dumps(event(keywords=["caf\u00e9"])).encode()
        for data, env, wanted in ((good, {}, "ask"), (good, {"CLAUDE_CODE_SESSION_ATTENDED": "0"}, "deny"),
                                  (b"", {}, "deny"), (b"[]", {}, "deny"), (b"\xff", {}, "deny"), (b"{", {}, "deny")):
            with self.subTest(data=data, env=env):
                code, output = self.run_hook(data, **env)
                self.assertEqual((code, self.decision(output)), (0, wanted))

    def test_the_matcher_covers_the_server_and_no_other(self):
        for name in (VOLUME, "mcp__DataForSEO__x", "mcp__plugin_some-plugin_dataforseo__x", PREFIX + "api_request"):
            self.assertRegex(name, ENTRY["matcher"])
            self.assertTrue(GUARD["SERVER"].fullmatch(name), name)
        for name in ("mcp__memory__dataforseo", "Bash", "mcp__dataforseo2__x"):
            self.assertNotRegex(name, ENTRY["matcher"])

    def test_a_hook_that_fails_blocks(self):
        self.assertEqual((HOOK["type"], HOOK["onFailure"]), ("command", "block"))
        self.assertTrue(HOOK["command"].endswith("|| exit 2"))

    @unittest.skipUnless(os.name == "posix", "runs the command line of the hook in sh")
    def test_the_command_line(self):
        data = json.dumps(event(keywords=["a"])).encode()
        with tempfile.TemporaryDirectory(prefix="a folder ") as folder:
            root = Path(folder) / "plugin"
            shutil.copytree(REPO / "hooks", root / "hooks")
            tools = Path(folder) / "bin"
            tools.mkdir()
            (tools / "python3").symlink_to(sys.executable)
            run = lambda **env: self.run_hook(data, ["/bin/sh", "-c", HOOK["command"]], **env)
            code, output = run(CLAUDE_PLUGIN_ROOT=str(root), PATH=str(tools))
            self.assertEqual((code, self.decision(output)), (0, "ask"))
            (tools / "python3").unlink()
            self.assertEqual(run(CLAUDE_PLUGIN_ROOT=str(root), PATH=str(tools)), (2, ""))
            (tools / "python").symlink_to(sys.executable)
            code, output = run(CLAUDE_PLUGIN_ROOT=str(root), PATH=str(tools))
            self.assertEqual((code, self.decision(output)), (0, "ask"))
            self.assertEqual(run(CLAUDE_PLUGIN_ROOT=folder, PATH=str(tools))[0], 2)
            (tools / "python").rename(tools / "py")  # the only name that some Windows installs have
            code, output = run(CLAUDE_PLUGIN_ROOT=str(root), PATH=str(tools))
            self.assertEqual((code, self.decision(output)), (0, "ask"))
            self.assertEqual(run(CLAUDE_PLUGIN_ROOT=folder, PATH=str(tools))[0], 2)


class SetupTests(unittest.TestCase):
    def test_the_public_texts_say_what_the_prompt_covers(self):
        """Only the plugin, only a server with this name, and a price only for the tools of the table."""
        for name in ("README.md", "CHANGELOG.md", "SECURITY.md", "docs/dataforseo.md"):
            with self.subTest(name):
                text = (REPO / name).read_text(encoding="utf-8")
                self.assertIn("server named `dataforseo`", text)
                self.assertIn(f"for the {len(GUARD['PRICES'])} tools", text)
                self.assertNotRegex(text, r"(?i)where nobody can answer|before every one|asks before each call\b(?! to)")

    def test_the_guide_holds_no_key_and_pins_the_server(self):
        text = (REPO / "docs" / "dataforseo.md").read_text(encoding="utf-8")
        rule, setup = (json.loads(block) for block in re.findall(r"^ *```json\n(.*?)```", text, re.S | re.M))
        self.assertEqual(rule, {"permissions": {"ask": [PREFIX + "*"]}})
        server = setup["mcpServers"]["dataforseo"]
        self.assertEqual(server["args"], ["-y", "dataforseo-mcp-server@2.8.10"])
        for name in ("DATAFORSEO_USERNAME", "DATAFORSEO_PASSWORD"):
            self.assertEqual(server["env"][name], f"${{{name}}}")
        self.assertEqual(server["env"]["ENABLED_MODULES"], "SERP,KEYWORDS_DATA,DATAFORSEO_LABS")
        self.assertIn(f"on {GUARD['PRICES_READ']}.", text)
        self.assertIn("server version 2.8.10", REFERENCE.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
