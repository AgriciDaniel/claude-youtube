"""
Count titles, tags, a description with its chapters, X posts and a LinkedIn post against their limits.

Makes no request. Sources of the limits are in references/seo-playbook.md and
references/repurposing-guide.md. How YouTube counts emoji was not checked.
"""

import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils.common import Parser, emit, start

TITLE, DESCRIPTION, TAGS, ONE_TAG, HASHTAGS, X_POST, LINKEDIN = 100, 5000, 500, 100, 60, 280, 3000
REFUSED = "<>"  # YouTube refuses a title or a description that holds one of these
# An address ends before a sign that is not ASCII, and before the full stop of its sentence.
ADDRESS = re.compile(r"https?://[!-~]*[\w/=&#%+~-]", re.ASCII)
BARE_ADDRESS = re.compile(r"(?<![\w@./-])(?:[a-z0-9-]+\.)+(?:ai|app|be|ca|co|com|de|dev|es|eu|fr|gg|io|it|ly|me|net|org|tv|uk|us)"
                          r"\b(?:/[!-~]*)?", re.ASCII | re.IGNORECASE)
# A time at the start of a line, and one behind a bullet, a bracket, a list number or a space.
MARK = re.compile(r"((?:\d+:)?\d+:\d\d)\b")
LOOSE_MARK = re.compile(r"(?:\W+|\d+[.)]\s*)" + MARK.pattern)


def count(text, limit):
    return {"characters": len(text), "limit": limit, "fits": len(text) <= limit}


def count_upload(text, limit):
    """Count a title or a description, which YouTube also refuses for some signs."""
    signs = [sign for sign in REFUSED if sign in text]
    counted = count(text, limit)
    return {**counted, "fits": counted["fits"] and not signs, "refused_signs": signs}


def count_tags(text):
    """All tags together: one more for each gap, two more for a tag that has a space in it."""
    tags = [" ".join(tag.split()) for tag in re.split(r"[,\n]", text) if tag.strip()]
    length = sum(len(tag) + (2 if " " in tag else 0) for tag in tags) + max(len(tags) - 1, 0)
    dropped = []  # YouTube counts these tags and then leaves them out without an error
    for number, tag in enumerate(tags, 1):
        reason = ("longer than 100 characters" if len(tag) > ONE_TAG
                  else "a single character" if len(tag) == 1 and ord(tag) < 256
                  else "a duplicate" if tag in tags[:number - 1] else None)
        if reason:
            dropped.append({"tag": number, "reason": reason})
    return {"count": len(tags), "characters": length, "limit": TAGS, "fits": length <= TAGS,
            "dropped_by_youtube": dropped}


def x_length(text):
    """Any address counts 23. When in doubt this counts too much: some signs that count 1 are
    counted as 2, and an address without https:// is never counted shorter than 23."""
    text = ADDRESS.sub("x" * 23, text)
    text = BARE_ADDRESS.sub(lambda found: "x" * max(23, len(found[0])), text)
    return sum(2 if ord(sign) > 0x10FF else 1 for sign in text)


def seconds(mark):
    return sum(int(part) * 60 ** i for i, part in enumerate(reversed(mark.split(":"))))


def find_times(text):
    """Return the times that count as chapters, and those that a person must look at.

    YouTube does not document which lines it accepts besides a time at the start. Also in doubt:
    a time above the 00:00 line or in another paragraph, and one or two times without 00:00."""
    marks, doubtful, paragraph = [], [], 0
    for number, line in enumerate(text.splitlines()):
        paragraph += not line.strip()
        if mark := MARK.match(line):
            marks.append((number, paragraph, mark[1]))
        elif mark := LOOSE_MARK.match(line):
            doubtful.append((number, mark[1]))
    first = next((i for i, mark in enumerate(marks) if seconds(mark[2]) == 0), None)
    if first is None:
        first = 0 if len(marks) > 2 else len(marks)
    listed = marks[first:]
    doubtful += [(number, mark) for number, _, mark in marks[:first]]
    doubtful += [(number, mark) for number, part, mark in listed if part != listed[0][1]]
    return [mark for _, _, mark in listed], [mark for _, mark in sorted(doubtful)]


def chapters(marks):
    """Return what is wrong with the chapter times, or None without any."""
    if not marks:
        return None
    times = [seconds(mark) for mark in marks]
    gaps = [later - earlier for earlier, later in zip(times, times[1:])]
    problems = []
    if times[0] != 0:
        problems.append("the first chapter does not start at 00:00")
    if len(times) < 3:
        problems.append("there are fewer than three chapters")
    if any(gap <= 0 for gap in gaps):
        problems.append("the times are not in rising order")
    elif any(gap < 10 for gap in gaps):
        problems.append("a chapter is shorter than 10 seconds")
    return {"count": len(times), "last_starts_at_second": times[-1], "problems": problems}


def main():
    start()
    parser = Parser("Count texts against the limits of YouTube, X and LinkedIn.")
    parser.add_argument("--titles", metavar="FILE", help="titles, one per line")
    parser.add_argument("--tags", metavar="FILE", help="tags, separated by commas or lines")
    parser.add_argument("--description", metavar="FILE", help="the description with its chapters")
    parser.add_argument("--x", metavar="FILE", help="X posts, separated by a line with only ---")
    parser.add_argument("--linkedin", metavar="FILE", help="one LinkedIn post")
    args = parser.parse_args()

    texts = {}
    for name, path in vars(args).items():
        if path:
            try:
                texts[name] = Path(path).read_text(encoding="utf-8-sig").strip()
            except UnicodeDecodeError:
                parser.error(f"{path} is not a UTF-8 text file")
            except OSError as e:
                parser.error(f"cannot read {path}: {e.strerror}")
    if not texts:
        parser.error("give at least one file")

    result = {}
    if "titles" in texts:
        result["titles"] = [{"title": number, **count_upload(title, TITLE)} for number, title in enumerate(
            (line.strip() for line in texts["titles"].splitlines() if line.strip()), 1)]
    if "tags" in texts:
        result["tags"] = count_tags(texts["tags"])
    if "description" in texts:
        text = texts["description"]
        tags = len(re.findall(r"(?<!\S)#\w+", text))
        marks, doubtful = find_times(text)
        result["description"] = {**count_upload(text, DESCRIPTION), "hashtags": tags,
                                 "hashtags_fit": tags <= HASHTAGS, "chapters": chapters(marks),
                                 "times_to_check_by_hand": doubtful}
    if "x" in texts:
        lengths = [x_length(post.strip()) for post in re.split(r"(?m)^---\s*$", texts["x"])]
        result["x"] = [{"weighted_characters": n, "limit": X_POST, "fits": n <= X_POST}
                       for n in lengths]
    if "linkedin" in texts:
        result["linkedin"] = count(texts["linkedin"], LINKEDIN)
    emit(result)


if __name__ == "__main__":
    main()
