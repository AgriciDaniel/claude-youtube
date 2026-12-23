#!/usr/bin/env python3
"""List what a pull request adds that a person must review one by one.

Usage: python3 -I scripts/ci/check_new_surface.py BASE [HEAD]

Needs review: new web hosts, and changes to dependencies, installers, workflows,
hooks, manifests, agents and scripts. New addresses on known hosts and changed
instruction files are listed too, but do not need the label.

The report goes to standard output and to the file in GITHUB_STEP_SUMMARY.
PR_LABELS holds the labels of the pull request as a JSON list.
Exit codes: 0 nothing to review or the label surface-reviewed is set, 1 review
needed, 2 the commits cannot be compared. The script reads git objects only. It
checks nothing out and runs nothing from the pull request.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from urllib.parse import urlsplit

LABEL = "surface-reviewed"
ADDRESS = r"([a-z][a-z0-9+.-]*://|www\.)[^][:space:]<>\"'`(){}|\\[]+"  # POSIX, for git grep
REVIEW = (
    ("Workflows and repository settings", re.compile(r"^\.github/(?!ISSUE_TEMPLATE/|PULL_REQUEST_TEMPLATE)")),
    ("Dependencies", re.compile(r"(^|/)(requirements[^/]*\.(in|txt|lock)|pyproject\.toml|uv\.lock|"
                                r"setup\.(py|cfg)|Pipfile[^/]*|package(-lock)?\.json)$")),
    ("Installers", re.compile(r"(^|/)(un)?install[^/]*$")),
    ("Hooks, manifests, servers and settings",
     re.compile(r"(^|/)hooks/|(^|/)\.claude-plugin/|\.mcp\.json$|(^|/)settings[^/]*\.json$|(^|/)\.git[^/]+$")),
    ("Agents", re.compile(r"(^|/)agents/")),
    ("Scripts", re.compile(r"\.(py|pyw|pth|sh|bash|zsh|ps1|psm1|bat|cmd|js|mjs|cjs|ts|rb|pl)$")),
)
INSTRUCTIONS = re.compile(r"^skills/|(^|/)(CLAUDE|AGENTS|SKILL)[^/]*\.md$|^\.claude/")
DEPENDENCY_FILE = REVIEW[1][1]


def git(*args: str, ok: tuple[int, ...] = (0,)) -> str:
    done = subprocess.run(["git", *args], capture_output=True, timeout=60)
    if done.returncode not in ok:
        raise ValueError(done.stderr.decode("utf-8", "replace").strip() or f"git {args[0]} failed")
    return done.stdout.decode("utf-8", "replace")


def host(address: str) -> str:
    try:
        parts = urlsplit(address if "://" in address else "https://" + address)
        return (parts.hostname or address).lower().rstrip(".")
    except ValueError:
        return address.lower()


def addresses(commit: str) -> dict[str, str]:
    """Every web address in a commit, with one file that holds it."""
    found = {}
    # git grep exits 1 when nothing matches.
    for line in git("grep", "-aioEz", "-e", ADDRESS, commit, ok=(0, 1)).split("\n"):
        name, _, address = line.partition("\0")
        if address:
            found.setdefault(address.rstrip(".,;:*_"), name.removeprefix(commit + ":"))
    return found


def changed_files(base: str, head: str) -> dict[str, str]:
    """Changed paths with a note on what is special about them."""
    fields = git("diff", "--raw", "-z", "--no-renames", "--no-ext-diff", base, head).split("\0")
    found = {}
    for info, name in zip(fields[::2], fields[1::2]):
        old_mode, new_mode, _, _, status = info.lstrip(":").split()
        note = {"A": "new", "D": "removed"}.get(status[0], "changed")
        special = {"120000": "a link", "160000": "another repository", "100755": "executable"}
        if new_mode != old_mode and new_mode in special:
            note += ", " + special[new_mode]
        found[name] = note
    return found


def requirements(commit: str, name: str) -> set[str]:
    listed = git("ls-tree", "-z", "--name-only", commit, "--", name)
    text = git("cat-file", "blob", f"{commit}:{name}") if listed else ""
    lines = (line.strip().rstrip("\\").strip() for line in text.split("\n"))
    return {line for line in lines if line and not line.startswith(("#", "--hash"))}


def code(text: str) -> str:
    """Text from the pull request as inline code: one line, no Markdown, nothing hidden."""
    clean = "".join(c if c.isprintable() else "?" for c in text).replace("`", "'")
    return f"`{clean[:300]}`"


def section(title: str, lines: list[str]) -> list[str]:
    return [f"### {title} ({len(lines)})", "", *(f"- {line}" for line in lines), ""] if lines else []


def compare(base: str, head: str) -> tuple[list[str], list[str]]:
    """Return the Markdown for what needs a review and for what is only listed."""
    old, new = addresses(base), addresses(head)
    known = {host(address) for address in old}
    added = {address: name for address, name in sorted(new.items()) if address not in old}
    on_new_host = {a: n for a, n in added.items() if host(a) not in known}
    review = section("New hosts", [f"{code(host(a))}: {code(a)} in {code(n)}" for a, n in on_new_host.items()])

    left = changed_files(base, head)
    for title, pattern in REVIEW:
        hits = {name: left.pop(name) for name in list(left) if pattern.search(name)}
        review += section(title, [f"{code(name)}: {note}" for name, note in hits.items()])
        if title == "Dependencies":
            lines = []
            for name in filter(DEPENDENCY_FILE.search, hits):
                before, after = requirements(base, name), requirements(head, name)
                lines += [f"added {code(line)} in {code(name)}" for line in sorted(after - before)]
                lines += [f"removed {code(line)} from {code(name)}" for line in sorted(before - after)]
            review += section("Dependency lines", lines)
    odd = {name: left.pop(name) for name, note in list(left.items()) if "," in note}
    review += section("Links, executables and other repositories",
                      [f"{code(name)}: {note}" for name, note in odd.items()])

    listed = section("New addresses on known hosts",
                     [f"{code(a)} in {code(n)}" for a, n in added.items() if a not in on_new_host])
    listed += section("Instructions to Claude", [f"{code(name)}: {note}" for name, note in left.items()
                                                 if INSTRUCTIONS.search(name)])
    return review, listed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("base", help="commit the pull request starts from")
    parser.add_argument("head", nargs="?", default="HEAD", help="last commit of the pull request")
    args = parser.parse_args()
    try:
        labels = json.loads(os.environ.get("PR_LABELS") or "[]")
        if not isinstance(labels, list):
            raise ValueError("PR_LABELS is not a JSON list")
        os.chdir(git("rev-parse", "--show-toplevel").rstrip("\r\n"))  # git grep looks below the current folder only
        base, head = (git("rev-parse", "--verify", "--quiet", "--end-of-options", f"{name}^{{commit}}").strip()
                      for name in (args.base, args.head))
        # From the common ancestor, so that newer work on main is not shown as a change.
        review, listed = compare(git("merge-base", base, head).strip(), head)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"ERROR: cannot compare {args.base} with {args.head}: {error}", file=sys.stderr)
        return 2

    reviewed = LABEL in labels
    if not review:
        verdict = "Nothing here needs the label."
    elif reviewed:
        verdict = f"The label `{LABEL}` is set."
    else:
        verdict = (f"Read every item below as text, then set the label `{LABEL}`. "
                   "It counts only in the run it starts: after a new push or another label, "
                   "read again, remove it and set it again.")
    report = "\n".join(["## What this pull request adds", "", verdict, "", *review,
                        *(["## Also read", "", *listed] if listed else [])])
    print(report)
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as file:
            file.write(report + "\n")
    return 1 if review and not reviewed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
