"""Input, output and file rules shared by the scripts in this folder.

Python 3.11 is the oldest version that yt-dlp supports: https://github.com/yt-dlp/yt-dlp
(read 2026-12-22)
"""

import argparse
import json
import os
import re
import shlex
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

TMP_DIR = Path.home() / ".claude" / ".tmp"
VENV = Path.home() / ".claude" / "youtube-venv"
EXECUTION = Path(__file__).resolve().parent.parent
EXIT_CODES = """exit codes:
  0  everything asked for was returned
  1  something failed; the error and the next step are JSON on stderr
  2  the arguments are wrong"""

# Files of version 1 and later. The folder is shared with other tools.
OWN_RESULT = re.compile(r"(channel|transcript)_v\d+_.+\.json")
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
CHANNEL_ID = re.compile(r"UC[A-Za-z0-9_-]{22}")
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com",
                 "youtube-nocookie.com", "www.youtube-nocookie.com"}
# Fixed words in embed addresses that happen to have 11 characters.
NOT_VIDEO_IDS = {"videoseries", "live_stream"}


def start():
    """Use UTF-8 on every system and stop early on an old Python."""
    for stream in (sys.stdout, sys.stderr):
        # A lone surrogate becomes \\udXXX, which is still valid inside JSON.
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    if sys.version_info < (3, 11):
        fail("Python 3.11 or later is needed, this is %d.%d" % sys.version_info[:2],
             "Install a newer Python and run the script with it.")


def emit(result):
    """Print the one JSON object that a script returns."""
    print(json.dumps(result, indent=2, ensure_ascii=False))


# What a script prints when the result goes to a file: numbers and ids, no text by strangers.
PLAIN_FIELDS = ("requested", "returned", "truncated", "truncated_reason", "more_available",
                "segment_count", "caption_source", "machine_translated", "quota_consumed",
                "search_calls_used", "fetched_at", "_cached", "note", "notes")
PLAIN_CHANNEL_FIELDS = ("channel_id", "subscriber_count", "subscribers_hidden", "video_count")
PLAIN_VIDEO_FIELDS = ("video_id", "channel_id", "published_at", "duration", "views",
                      "search_position", "vs_channel_avg", "is_outlier")


def add_output(parser):
    parser.add_argument("--output", metavar="FILE", type=new_json_file,
                        help="write the result to this new .json file and print only numbers and ids; "
                             "use it for text by other people, so that the reading agent opens it")


def new_json_file(text):
    """Accept only a new .json file in a folder that exists, so nothing is overwritten."""
    path = Path(text)
    if path.suffix != ".json":
        raise argparse.ArgumentTypeError("the file name must end in .json")
    if not path.parent.is_dir():
        raise argparse.ArgumentTypeError(f"the folder {path.parent} does not exist")
    if path.exists() or path.is_symlink():
        raise argparse.ArgumentTypeError(f"{path} exists already; choose a new name")
    return path


def deliver(result, output):
    """Print the result, or write it to the file and print what holds no text by strangers."""
    if not output:
        emit(result)
        return
    try:
        handle = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(handle, "w", encoding="utf-8", errors="backslashreplace") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
    except OSError as e:
        fail(f"Could not write {output}: {e.strerror}", "Choose another file and run it again.")
    short = {"saved_to": str(output.resolve())}
    short.update((key, result[key]) for key in PLAIN_FIELDS if key in result)
    if "channel" in result:
        short["channel"] = {key: result["channel"][key] for key in PLAIN_CHANNEL_FIELDS
                            if key in result["channel"]}
    if "videos" in result:
        short["videos"] = [{key: video[key] for key in PLAIN_VIDEO_FIELDS if key in video}
                           for video in result["videos"]]
    emit(short)


def notice(**fields):
    """Print one line of JSON on stderr, so that stdout holds only the result."""
    print(json.dumps(fields, ensure_ascii=False), file=sys.stderr)


def fail(error, next_step, code=1, **extra):
    """Report an error with what to do about it, and stop."""
    notice(error=error, **extra, next_step=next_step)
    sys.exit(code)


class Parser(argparse.ArgumentParser):
    """Argument parser with exit codes in the help and errors as JSON."""

    def __init__(self, description):
        super().__init__(description=description, epilog=EXIT_CODES,
                         formatter_class=argparse.RawDescriptionHelpFormatter)

    def error(self, message):
        fail(message, f"See the options: {command(Path(sys.argv[0]).resolve(), '--help')}", code=2)

    def parse_with_ids(self, argv):
        """Parse arguments in which a video ID may start with a hyphen."""
        options = tuple(self._option_string_actions)
        return self.parse_args([
            f"https://youtu.be/{token}"
            if token.startswith("-") and VIDEO_ID.fullmatch(token)
            and not any(option.startswith(token) for option in options)
            else token for token in argv])


def positive_int(text):
    if not text.isascii() or not text.isdigit() or int(text) < 1:
        raise argparse.ArgumentTypeError(f"{text!r} is not a whole number above 0")
    return int(text)


def command(*args, python=sys.executable, isolated=sys.flags.isolated):
    """Return a command line for this Python, or another one, that works from any folder."""
    # Isolated mode hides packages installed for the user only, so it is kept as it is.
    # The install commands always use it: -m would load modules from the current folder.
    parts = [str(python), *(["-I"] if isolated else []), *map(str, args)]
    if os.name == "nt":
        return "& " + " ".join(f'"{part}"' for part in parts)  # PowerShell
    return shlex.join(parts)


def install_steps():
    """Return how to install the packages in a private environment for this skill."""
    requirements = EXECUTION / "requirements.txt"
    if sys.prefix != sys.base_prefix:
        install = command("-m", "pip", "install", "-r", requirements, isolated=True)
        return f"Ask the user before you run: {install}"
    python = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    install = command("-m", "pip", "install", "-r", requirements, python=python, isolated=True)
    create = command("-m", "venv", VENV, isolated=True)
    return (f"Ask the user before you run: {create} and then: {install} . "
            f"After that, run the scripts with {python}.")


def missing_packages():
    """Return the error for a missing Google package, with the install commands."""
    return {"error": "The Google API packages are not installed for this Python",
            "next_step": install_steps()}


def restrict(path, mode):
    """Set permissions on an existing path; warn if the system refuses."""
    try:
        os.chmod(path, mode)
    except OSError as e:
        notice(warning=f"Could not restrict access to {path}: {e.strerror}")


def write_private(path, text):
    """Replace a file in one step, readable only by the current user."""
    path.parent.mkdir(parents=True, exist_ok=True)
    restrict(path.parent, 0o700)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".part")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", errors="backslashreplace") as f:
            f.write(text)
        os.replace(temporary, path)
    except OSError:
        os.unlink(temporary)
        raise


def save_state(path, data):
    """Save a cache or counter file. A failure is a warning, the result still counts."""
    try:
        write_private(path, json.dumps(data, indent=2, ensure_ascii=False))
    except OSError as e:
        notice(warning=f"Could not save {path}: {e.strerror}")


def forget_old_results():
    """Delete channel files and transcripts that these scripts saved more than 30 days ago.

    YouTube allows no longer storage of public data without a new request:
    https://developers.google.com/youtube/terms/developer-policies (III.E.4, read 2026-12-22)
    """
    limit = time.time() - 30 * 86400
    for path in TMP_DIR.glob("*.json"):
        try:
            if OWN_RESULT.fullmatch(path.name) and not path.is_symlink() and path.stat().st_mtime < limit:
                path.unlink()
        except OSError as e:
            notice(warning=f"Could not delete the old file {path}: {e.strerror}")


def load_state(path):
    """Return a saved JSON object, or None when it is missing or damaged.

    From bytes, json finds out by itself whether it is UTF-8 or UTF-16. Windows PowerShell 5.1
    writes UTF-16 when the output of a script is sent to a file.
    """
    try:
        data = json.loads(path.read_bytes())
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def split_url(raw):
    """Return (host, path parts, query) of a web address, or None."""
    try:
        parts = urlsplit(raw if "://" in raw else f"https://{raw}")
        host = parts.hostname or ""
    except ValueError:
        return None
    if parts.scheme not in ("http", "https"):
        return None
    return host, [part for part in parts.path.split("/") if part], parse_qs(parts.query)


def parse_video_id(raw):
    """Return the 11 character video ID from an ID or a YouTube address, or None."""
    raw = raw.strip()
    found = raw
    if not VIDEO_ID.fullmatch(raw):
        host, path, query = split_url(raw) or ("", [], {})
        found = ""
        if host in ("youtu.be", "www.youtu.be"):
            found = path[0] if path else ""
        elif host in YOUTUBE_HOSTS and path[:1] == ["watch"]:
            found = query.get("v", [""])[0]
        elif host in YOUTUBE_HOSTS and len(path) > 1 and path[0] in ("shorts", "live", "embed", "v"):
            found = path[1]
    if VIDEO_ID.fullmatch(found) and found not in NOT_VIDEO_IDS:
        return found
    return None


def video_url(video_id):
    return f"https://www.youtube.com/watch?v={video_id}"


def count_or_none(stats, key):
    """Return a count, or None when YouTube did not send it (hidden or disabled)."""
    return int(stats[key]) if key in stats else None
