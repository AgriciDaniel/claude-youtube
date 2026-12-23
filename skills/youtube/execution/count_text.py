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

TITLE, DESCRIPTION, TAGS, HASHTAGS, X_POST, LINKEDIN = 100, 5000, 500, 60, 280, 3000
REFUSED = "<>"  # YouTube refuses a title or a description that holds one of these
# An address ends before a sign that is not ASCII, and before the full stop of its sentence.
ADDRESS = re.compile(r"https?://[!-~]*[\w/=&#%+~-]", re.ASCII)
BARE_ADDRESS = re.compile(r"(?<![\w@./-])(?:[a-z0-9-]+\.)+(?:ai|app|be|ca|co|com|de|dev|es|eu|fr|gg|io|it|ly|me|net|org|tv|uk|us)"
                          r"\b(?:/[!-~]*)?", re.ASCII | re.IGNORECASE)
MARK = re.compile(r"(?m)^((?:\d+:)?\d+:\d\d)\b")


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
    return {"count": len(tags), "characters": length, "limit": TAGS, "fits": length <= TAGS}


def x_length(text):
    """Any address counts 23. When in doubt this counts too much: some signs that count 1 are
    counted as 2, and an address without https:// is never counted shorter than 23."""
    text = ADDRESS.sub("x" * 23, text)
    text = BARE_ADDRESS.sub(lambda found: "x" * max(23, len(found[0])), text)
    return sum(2 if ord(sign) > 0x10FF else 1 for sign in text)


def chapters(text):
    """Return the chapter times and what is wrong with them, or None without any."""
    marks = MARK.findall(text)
    if not marks:
        return None
    times = [sum(int(part) * 60 ** i for i, part in enumerate(reversed(mark.split(":"))))
             for mark in marks]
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
        result["description"] = {**count_upload(text, DESCRIPTION), "hashtags": tags,
                                 "hashtags_fit": tags <= HASHTAGS, "chapters": chapters(text)}
    if "x" in texts:
        lengths = [x_length(post.strip()) for post in re.split(r"(?m)^---\s*$", texts["x"])]
        result["x"] = [{"weighted_characters": n, "limit": X_POST, "fits": n <= X_POST}
                       for n in lengths]
    if "linkedin" in texts:
        result["linkedin"] = count(texts["linkedin"], LINKEDIN)
    emit(result)


if __name__ == "__main__":
    main()
