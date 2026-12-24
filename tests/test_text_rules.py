"""Rules for the text of this repository: no paid tools but the guarded one, no hidden or odd characters, nothing broken.

Each check takes the files as {path: text} and returns the lines that break the
rule, so tests/test_ci_scripts.py can prove on planted files that it fails.
"""

import private_home  # noqa: F401  first: no test may reach a person's files

import ast
import json
import posixpath
import re
import runpy
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BINARY = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf"}
SKILL = "skills/youtube/"
UPGRADING = "Upgrading from 0.1.0"

# The image server that version 1.0.0 removed.
REMOVED = re.compile(r"nano[ -]?banana|generate_image\b", re.I)
# The installers look for it in a person's settings, to say that it is still there.
LOOKS_FOR = {"install.sh": 'OLD_SERVER="nanobanana"', "install.ps1": '$oldServer = "nanobanana"'}
# DataForSEO is the one paid source. Each tool of it that the skill names must have a price in the hook that asks.
DATAFORSEO = "skills/youtube/references/dataforseo-integration.md"
GUIDE = "docs/dataforseo.md"
GUARD = "hooks/dataforseo_guard.py"
MCP_PREFIX = r"\bmcp__(?:[\w-]+_)?dataforseo__"
DATAFORSEO_TOOL = re.compile(MCP_PREFIX + r"\w+|\b(?:serp|kw_data|dataforseo_labs|on_page|backlinks|content_analysis|business_data|"
                             r"domain_analytics|ai_opt(?:imization)?|merchant|app_data)_\w+|\bapi_request\b", re.I)
# The texts about it say what it does and what it costs, and praise nothing.
PRAISE = re.compile(r"partner|sponsor|affiliate|discount|coupon|recommend|\bbest\b|leading|powerful|!\[|<img|badge", re.I)
# Services that cost money or need an account. A study by one of them is a source, not a tool.
SERVICES = re.compile(r"serpapi|serper\.dev|firecrawl|\bapify\b|bright ?data|scrapingbee|eleven ?labs|heygen|"
                      r"midjourney|replicate\.com|\bfal\.ai|semrush|ahrefs|vidiq|tubebuddy|\bmcp__(?!dataforseo__)\w+", re.I)
LAUNCHERS = re.compile(r"\b(npx|uvx|bunx|pipx run|pnpm dlx|yarn dlx|npm exec|uv tool run)\b", re.I)
PROMOTION = re.compile(r"https?://[^\s)\"'<>]*[?&](ref|aff|aff_id|affiliate|via|coupon|utm_\w+)=[^\s)]*", re.I)

# A yes in the chat can come from fetched text, so it may not start a paid or public step.
PERSON = r"(the |a )?(user|creator|person|they|he|she)"
CONSENT = re.compile(
    rf"\b(if|once|when|after|until|unless)\s+{PERSON}\s+(\w+\s+)?"
    r"(says? (yes|ok|okay|go)|confirms?|approves?|agrees?|accepts?|gives? (the )?(ok|okay|go-?ahead))\b"
    r"|\b(wait|ask)\s+(\w+\s+){0,2}for\s+(\w+\s+){0,2}(yes|ok|okay|approval|permission|confirmation|go-?ahead)\b"
    r"|\b(after|with|on|upon)\s+(a |the )?(\w+\s+)?(approval|confirmation)\b"
    r"|\b(ask|check with|warn|confirm with)\s+(the )?(user|creator)\s+(before|first)\b"
    r"|\bconfirm\s+(\w+\s+){0,3}before\b", re.I)
RISKY = re.compile(r"\b(paid|pays?|costs?|costly|price|spend(s|ing)?|credits?|expensive|buy|purchase|billed|"
                   r"publish(es|ing)?|upload(s|ing)?|post(s|ing)? (it|them|the)|delet(e|es|ing)|"
                   r"generat(e|es|ing) (the |an? |\d+ |four )?(image|thumbnail|picture)s?)\b", re.I)

# These sentences keep a session away from every other paid tool, and from DataForSEO calls without the hook.
# If one is reworded on purpose, change it here in the same commit.
GUARDS = {
    SKILL + "SKILL.md": (
        "**Nothing here publishes, and one optional source costs money.**",
        "This skill has no step that changes anything on YouTube.",
        "A yes in the chat approves none of them: the plugin's own prompt does, once for each call, with the price.",
        "Do not call any other paid tool or service that happens to be installed in order to do its work, "
        "not even to test whether it is there.",
        "the skill was installed without the plugin and has no such prompt: make none of these calls,",
    ),
    DATAFORSEO: (
        "Never call a tool to find out: a call is billed.",
        "**Only the prompt approves a call.**",
        "Do not send it again in another form, and do not look for another way to the same data.",
        "**Only the tools in the table.**",
    ),
    SKILL + "sub-skills/thumbnail.md": (
        "This skill makes no image.",
        "It starts no paid call for one, and a yes in this chat approves none:",
        "Do not call an image tool directly.",
        "- [ ] No image tool was called,",
    ),
}

DASHES = re.compile("[\u2013\u2014]")
HIDDEN = re.compile("[\u00ad\u061c\u180e\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff\U000e0000-\U000e0fff]")
LINK = re.compile(r"\]\(<?([^)\s>]+)")
CODE_PATH = re.compile(r"`((?:references|sub-skills|templates|execution)/[\w./-]+\.\w+)")


def repo_files():
    """Every text file of the working tree that git tracks or would add, with LF line ends.

    Git on Windows may check the files out with CRLF, and no rule here is about that.
    """
    listed = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z", "--cached", "--others",
                             "--exclude-standard"], capture_output=True, check=True, timeout=60)
    files = {}
    for name in sorted(set(listed.stdout.decode("utf-8").split("\0")) - {""}):
        path = REPO / name
        if path.is_file() and path.suffix.lower() not in BINARY:
            files[name] = path.read_bytes().replace(b"\r\n", b"\n").decode("utf-8", "surrogateescape")
    return files


def is_instruction(name):
    return name.startswith(("skills/", "agents/")) or name == "README.md"


def hits(pattern, name, text):
    """Numbered lines where a pattern is found. The file name is line 0."""
    return [f"{name}:{number} {found!a}" for number, line in enumerate([name, *text.split("\n")])
            for found in dict.fromkeys(match.group() for match in pattern.finditer(line))]


def without_section(text, title):
    """Blank one section, up to the next heading of the same or a higher level."""
    lines, level = text.split("\n"), 0
    for number, line in enumerate(lines):
        heading = re.match(r"(#+)\s+(.*?)\s*$", line)
        if heading and (not level or len(heading[1]) <= level):
            level = len(heading[1]) if heading[2] == title else 0
        if level:
            lines[number] = ""
    return "\n".join(lines)


def paid_tools(files):
    found = []
    for name, text in files.items():
        if name == "README.md":
            text = without_section(text, UPGRADING)
        if name in LOOKS_FOR:
            text = "\n".join("" if line.strip() == LOOKS_FOR[name] else line for line in text.split("\n"))
        if name != "CHANGELOG.md" and not name.startswith("tests/"):
            found += hits(REMOVED, name, text)
        if is_instruction(name):
            sources = "\n".join("" if "secondary source" in line.lower() else line for line in text.split("\n"))
            found += hits(SERVICES, name, sources) + hits(PROMOTION, name, text)
    return found


def section(text, title):
    """Only the lines of one section, at their old line numbers and without its headings."""
    rest = without_section(text, title).split("\n")
    return "\n".join("" if line == left or line.startswith("#") else line for line, left in zip(text.split("\n"), rest))


def priced_tools():
    """The tools in the price table of the hook."""
    return set(runpy.run_path(str(REPO / GUARD))["PRICES"])


def tools_without_a_price(files, priced):
    """Tools of DataForSEO that the skill, the README or the guide names, but the hook cannot price."""
    tool = lambda hit: re.sub(MCP_PREFIX, "", ast.literal_eval(hit.split(" ", 1)[1]), flags=re.I)
    return [hit for name, text in files.items() if is_instruction(name) or name == GUIDE
            for hit in hits(DATAFORSEO_TOOL, name, text) if tool(hit) not in priced]


def praise(files):
    """Advertising in the texts about DataForSEO."""
    return hits(PRAISE, "README.md", section(files.get("README.md", ""), "DataForSEO (optional)")) + [
        hit for name in (GUIDE, DATAFORSEO) for hit in hits(PRAISE, name, files.get(name, ""))]


def launchers(files):
    return [hit for name, text in files.items() if is_instruction(name) for hit in hits(LAUNCHERS, name, text)]


def consent_in_chat(files):
    """A chat approval with a paid or public step on the same line or a neighbouring one."""
    found = []
    for name, text in files.items():
        if not is_instruction(name) or not name.endswith(".md"):
            continue
        lines = text.split("\n")
        for number, line in enumerate(lines):
            match = CONSENT.search(line)
            if match and RISKY.search("\n".join(lines[max(number - 1, 0):number + 2])):
                found.append(f"{name}:{number + 1} {match.group()!a}")
    return found


def missing_guards(files):
    """Guard sentences that are gone or changed, also when their file is gone."""
    return [f"{name} lacks {sentence!a}" for name, sentences in GUARDS.items()
            for sentence in sentences if sentence not in files.get(name, "")]


def dashes(files):
    return [hit for name, text in files.items() for hit in hits(DASHES, name, text)]


def hidden_characters(files):
    return [hit for name, text in files.items() for hit in hits(HIDDEN, name, text)]


def not_utf8(files):
    return [name for name, text in files.items() if re.search("[\udc80-\udcff]", text)]


def broken_links(files):
    """Links in skills/ must reach a file inside the same skill: only that folder is installed."""
    found = []
    for name, text in files.items():
        if not name.startswith("skills/") or not name.endswith(".md"):
            continue
        root = "/".join(name.split("/")[:2])
        targets = [(link, posixpath.dirname(name)) for link in LINK.findall(text)
                   if not re.match(r"[a-z][a-z0-9+.-]*:|#", link, re.I)]
        targets += [(path, root) for path in CODE_PATH.findall(text)]
        for link, folder in targets:
            path = posixpath.normpath(posixpath.join(folder, link.split("#")[0]))
            exists = path in files or any(other.startswith(path + "/") for other in files)
            if not exists or not path.startswith(root):
                found.append(f"{name} {link}")
    return found


def agent_tools(files):
    """Agents read text by strangers: they may read files and nothing else."""
    found = []
    for name, text in files.items():
        if not re.fullmatch(r"(.*/)?agents/.*\.md", name):
            continue
        parts = re.split(r"^---[ \t]*\r?$", text, maxsplit=2, flags=re.M)
        head = parts[1] if len(parts) == 3 and not parts[0].strip() else ""
        line = re.search(r"^tools:(.*(?:\n[ \t]*-[ \t].*|\n[ \t]+\S.*)*)", head, re.M)
        tools = re.findall(r"[^\s,\[\]\"'-][^\s,\[\]\"']*", line[1]) if line else []
        if not tools:
            found.append(f"{name} has no tools line")
        found += [f"{name} has {tool}" for tool in tools if tool not in ("Read", "Grep", "Glob")]
    return found


def versions(files):
    """plugin.json, the newest changelog entry and the README must name the same version."""
    plugin = json.loads(files.get(".claude-plugin/plugin.json", "{}")).get("version")
    changelog = re.search(r"^## \[?v?(\d+\.\d+\.\d+)", files.get("CHANGELOG.md", ""), re.M)
    readme = re.search(r"^Version (\d+\.\d+\.\d+)", files.get("README.md", ""), re.M)
    found = {"plugin.json": plugin, "CHANGELOG.md": changelog and changelog[1], "README.md": readme and readme[1]}
    return [] if plugin and len(set(found.values())) == 1 else [f"{name}: {v}" for name, v in found.items()]


def long_references(files):
    return [f"{name} has {len(text.splitlines())} lines" for name, text in files.items()
            if re.match(r"skills/[^/]+/references/", name) and len(text.splitlines()) > 200]


class TextRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = repo_files()

    def assert_none(self, found):
        self.assertFalse(found, "\n" + "\n".join(found))

    def test_the_files_were_found(self):
        for name in (SKILL + "SKILL.md", "agents/youtube-reader.md", "README.md"):
            self.assertIn(name, self.files)

    def test_no_paid_tools_or_promotion(self):
        self.assert_none(paid_tools(self.files))

    def test_every_dataforseo_tool_has_a_price_in_the_hook(self):
        self.assert_none(tools_without_a_price(self.files, priced_tools()))

    def test_dataforseo_is_described_without_praise(self):
        self.assert_none(praise(self.files))
        self.assertIn(f"]({GUIDE})", section(self.files["README.md"], "DataForSEO (optional)"))

    def test_no_launchers_that_fetch_code(self):
        self.assert_none(launchers(self.files))

    def test_no_paid_or_public_step_after_a_yes_in_the_chat(self):
        self.assert_none(consent_in_chat(self.files))

    def test_the_sentences_that_limit_paid_tools_are_there(self):
        self.assert_none(missing_guards(self.files))

    def test_no_em_or_en_dashes(self):
        self.assert_none(dashes(self.files))

    def test_no_hidden_characters(self):
        self.assert_none(hidden_characters(self.files))

    def test_text_is_utf8(self):
        self.assert_none(not_utf8(self.files))

    def test_searches_go_to_a_file_for_the_reading_agent(self):
        """A step that searches YouTube saves the result and names who reads it."""
        steps = [(name, line) for name, text in self.files.items() if name.startswith("skills/youtube/sub-skills/")
                 for line in text.split("\n") if "`search_competitor_videos.py" in line]
        self.assertGreaterEqual({Path(name).stem for name, _ in steps},
                                {"competitor", "ideate", "seo", "strategy", "thumbnail"})
        for name, line in steps:
            with self.subTest(name):
                self.assertIn("--output FILE", line)
                if "**Fetch into files.**" not in line:  # competitor hands over two steps later
                    self.assertIn("reading agent", line)

    def test_links_in_the_skill_work(self):
        self.assert_none(broken_links(self.files))

    def test_agents_can_only_read(self):
        self.assert_none(agent_tools(self.files))

    def test_the_reading_agent_gets_no_files_of_the_user(self):
        """It reads text by strangers, so the user's CLAUDE.md files stay out of it."""
        head = self.files["agents/youtube-reader.md"].split("---")[1]
        self.assertIn("\nomitClaudeMd: true\n", head)
        self.assertIn("Wait for its report before you write.", self.files[SKILL + "SKILL.md"])

    def test_versions_agree(self):
        self.assert_none(versions(self.files))

    def test_the_readme_names_the_tested_systems_and_the_hosts(self):
        readme, workflow = self.files["README.md"], self.files[".github/workflows/ci.yml"]
        systems = re.search(r"^ +os: \[(.*)\]", workflow, re.M)[1].split(", ")
        names = {"ubuntu-latest": "Linux", "macos-latest": "macOS", "windows-latest": "Windows"}
        tested = re.search(r"^\*\*Tested on\*\* .*", readme, re.M)
        self.assertTrue(tested, "README.md has no line on the tested systems")
        for name in [names[system] for system in systems] + re.findall(r'"(3\.\d+)"', re.search(r"python: \[.*\]", workflow)[0]):
            self.assertIn(name, tested[0])
        for host in json.loads(self.files[".claude-plugin/plugin.json"])["network"]["hosts"]:
            self.assertIn(f"`{host}`", readme)

    def test_references_stay_short(self):
        self.assert_none(long_references(self.files))


if __name__ == "__main__":
    unittest.main()
