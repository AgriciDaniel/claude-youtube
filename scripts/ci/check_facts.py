#!/usr/bin/env python3
"""Check docs/facts.json, the list of outside facts this skill relies on.

Without --due: every entry is complete, its file exists and holds its URL, and
every URL in skills/youtube/references/ is in the list for that file.
With --due: print the facts whose re-check date has come, as Markdown.

Exit codes: 0 nothing to report, 1 problems or facts that are due, 2 the list
cannot be read. The script makes no request.
"""

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

FIELDS = ("claim", "file", "url", "read", "recheck", "source")
REFERENCES = "skills/youtube/references"
URL = re.compile(r"https?://[^\s<>\"'`)\]|\\]+")


def urls_in(path: Path) -> set[str]:
    return {url.rstrip(".,;:") for url in URL.findall(path.read_text("utf-8"))}


def date(text: str) -> datetime.date | None:
    """Return a YYYY-MM-DD date, or None for anything else."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return None
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        return None


def entry_problems(entry: object, root: Path, today: datetime.date) -> list[str]:
    if not isinstance(entry, dict):
        return ["is not an object"]
    missing = [f for f in FIELDS if not isinstance(entry.get(f), str) or not entry[f].strip()]
    if missing:
        return ["has no " + ", ".join(missing)]
    found = []
    read, recheck = date(entry["read"]), date(entry["recheck"])
    if not read or not recheck:
        found.append("has a date that is not YYYY-MM-DD")
    else:
        # One day of room: a reader east of the CI machine can be a day ahead.
        if read > today + datetime.timedelta(days=1):
            found.append(f"was read in the future ({read})")
        if recheck <= read:
            found.append("has a re-check date that is not after the read date")
    if entry["source"] not in ("primary", "secondary"):
        found.append(f"has the source {entry['source']!r}, not primary or secondary")
    path = (root / entry["file"]).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        found.append(f"names a file that does not exist: {entry['file']}")
    elif entry["url"] not in urls_in(path):
        found.append(f"names a URL that is not in {entry['file']}: {entry['url']}")
    return found


def list_problems(facts: list, root: Path, today: datetime.date) -> list[str]:
    found = [f"entry {number} {problem}" for number, entry in enumerate(facts, 1)
             for problem in entry_problems(entry, root, today)]
    listed = {(entry.get("file"), entry.get("url")) for entry in facts if isinstance(entry, dict)}
    references = sorted((root / REFERENCES).glob("**/*.md"))
    if not references:
        found.append(f"no reference files in {REFERENCES}")
    for path in references:
        name = path.relative_to(root).as_posix()
        found += [f"{name} has a URL that is not in the list: {url}"
                  for url in sorted(urls_in(path)) if (name, url) not in listed]
    return found


def due_report(facts: list, today: datetime.date) -> list[str]:
    """Markdown lines for the facts that are due. Raises ValueError on a bad entry."""
    due = []
    for number, entry in enumerate(facts, 1):
        recheck = date(str(entry.get("recheck"))) if isinstance(entry, dict) else None
        if not recheck:
            raise ValueError(f"entry {number} has no usable re-check date")
        if recheck <= today:
            due.append((recheck, entry))
    if not due:
        return []
    lines = [f"{len(due)} facts are due for a re-check on {today}.", "",
             "Open the source, correct the file if the page changed, then set new dates in "
             "`docs/facts.json`.", ""]
    for recheck, entry in sorted(due, key=lambda item: (item[0], str(item[1].get("file")))):
        # As inline code, so that an @name in a claim notifies nobody.
        claim, name, url = (" ".join(str(entry.get(field)).split()).replace("`", "'")
                            for field in ("claim", "file", "url"))
        lines.append(f"- [ ] {recheck}: `{claim}` in `{name}`, source `{url}`")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--due", action="store_true", help="list facts whose re-check date has come")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2],
                        help="folder of the repository")
    parser.add_argument("--facts", type=Path, help="the list, if not docs/facts.json in the repository")
    parser.add_argument("--today", type=datetime.date.fromisoformat, help="use this date, YYYY-MM-DD",
                        default=datetime.datetime.now(datetime.timezone.utc).date())
    args = parser.parse_args()
    root = args.root.resolve()
    source = args.facts or root / "docs" / "facts.json"
    try:
        facts = json.loads(source.read_text("utf-8"))
        if not isinstance(facts, list) or not facts:
            raise ValueError("it is not a list with entries")
        lines = due_report(facts, args.today) if args.due else list_problems(facts, root, args.today)
    except (OSError, ValueError) as error:
        print(f"ERROR: cannot use {source}: {error}", file=sys.stderr)
        return 2
    print("\n".join(lines) if lines else f"{len(facts)} facts, nothing to report.")
    return 1 if lines else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
