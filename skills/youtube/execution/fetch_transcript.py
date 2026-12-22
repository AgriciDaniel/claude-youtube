"""
Fetch the subtitles of a public YouTube video with yt-dlp. Needs no API key and no quota.

Subtitles written by the creator are preferred over automatic ones, and the result says
which kind it holds. yt-dlp needs a JavaScript runtime for YouTube:
https://github.com/yt-dlp/yt-dlp/wiki/EJS (read 2026-12-22)
"""

import html
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True  # leave nothing in the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
from utils.common import (
    TMP_DIR, Parser, add_output, deliver, fail, forget_old_results, install_steps, load_state,
    parse_video_id, save_state, start, video_url,
)

CACHE_VERSION = 2
CACHE_DAYS = 30
TIMEOUT_SECONDS = 90
LANGUAGE = re.compile(r"[A-Za-z]{2,3}(-[A-Za-z0-9_]{1,16}){0,4}")
# Regional and named tracks such as en-GB, zh-Hans or en-uYU-mmqFLq8. yt-dlp ignores case here.
VARIANTS = "([A-Z]{2}|[0-9]{3}|[A-Z][a-z]{3}|[A-Za-z0-9_-]{11})"
TIMING = re.compile(r"(?:(\d+):)?(\d{2}):(\d{2})[.,](\d{3})\s*-->")


def find_ytdlp():
    """Find yt-dlp on the PATH, or beside this Python when a virtual environment is not active.

    shutil.which is not used: on Windows it looks in the current folder first, and that is
    the user's project, where anybody's file could lie.
    """
    name = "yt-dlp.exe" if os.name == "nt" else "yt-dlp"
    folders = [Path(entry) for entry in os.environ.get("PATH", "").split(os.pathsep) if entry]
    for folder in [*folders, Path(sys.executable).parent]:
        program = folder / name
        if folder.is_absolute() and program.is_file() and os.access(program, os.X_OK):
            return str(program)
    return None


def fetch_via_ytdlp(video_id, lang):
    """Return (result fields, failure fields). One of them is None."""
    ytdlp = find_ytdlp()
    if not ytdlp:
        return None, {"reason": "yt-dlp is not installed"}

    with tempfile.TemporaryDirectory() as folder:
        cmd = [
            # yt-dlp would also read a yt-dlp.conf in the current folder, and one can run commands.
            ytdlp, "--ignore-config", "--skip-download", "--no-simulate", "--no-playlist",
            "--write-subs", "--write-auto-subs",
            "--sub-langs", lang if "-" in lang else f"{lang},{lang}-{VARIANTS},-{lang}-orig",
            # Without this, one machine translation per creator language would be fetched too.
            "--extractor-args", "youtube:skip=translated_subs",
            "--sub-format", "vtt/srt",
            "--print", "%(.{language,subtitles})j",
            "--output", str(Path(folder) / "transcript"),
            video_url(video_id),
        ]
        environment = {name: value for name, value in os.environ.items() if name != "YOUTUBE_API_KEY"}
        environment["PYTHONIOENCODING"] = "utf-8"
        try:
            run = subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL,
                                 encoding="utf-8", errors="replace", timeout=TIMEOUT_SECONDS, cwd=folder,
                                 env=environment)
        except subprocess.TimeoutExpired:
            return None, {"reason": f"yt-dlp gave no result within {TIMEOUT_SECONDS} seconds"}
        except OSError as e:
            return None, {"reason": f"yt-dlp could not be started: {e.strerror}"}

        info = read_info(run.stdout)
        creator = [name for name in info.get("subtitles") or {} if name != "live_chat"]
        files = {path.name.split(".")[1]: path for path in sorted(Path(folder).glob("transcript.*.*"))
                 if path.suffix in (".vtt", ".srt")}

        # Creator before automatic, and the exact language before a variant of it.
        for name in sorted(files, key=lambda n: (n not in creator, n != lang, n)):
            segments = parse_subtitles(files[name].read_text(encoding="utf-8", errors="replace"))
            if segments:
                return describe_track(name, name in creator, info.get("language"), segments), None

    messages = [line for line in run.stderr.splitlines() if line.startswith(("WARNING", "ERROR"))]
    refused = any("HTTP Error 429" in line for line in messages)
    failure = {"reason": "YouTube refused the subtitle request for now (HTTP 429)" if refused
               else f"No subtitles in '{lang}' were found",
               "ytdlp_messages": [line[:400] for line in messages[-5:]]}
    if info.get("language"):
        failure["spoken_language"] = info["language"]
    if creator:
        failure["creator_languages"] = creator
    return None, failure


def read_info(stdout):
    """Return the video fields that yt-dlp printed, or an empty dict."""
    for line in stdout.splitlines():
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                pass
    return {}


def describe_track(name, by_creator, spoken, segments):
    translated = None
    if not by_creator and spoken:
        translated = name.split("-")[0].lower() != spoken.split("-")[0].lower()
    return {
        "language": name,
        "caption_source": "creator" if by_creator else "automatic",
        "spoken_language": spoken,
        "machine_translated": False if by_creator else translated,
        "segments": segments,
    }


def parse_subtitles(content):
    """Turn WebVTT or SRT text into segments with a start time and the new words."""
    cues = []
    for block in re.split(r"\n\n+", content.lstrip("\ufeff").replace("\r\n", "\n")):
        lines = None
        for line in block.split("\n"):
            timing = TIMING.match(line.strip())
            if timing:
                hours, minutes, seconds, millis = timing.groups()
                lines = []
                cues.append((f"{int(hours or 0):02d}:{minutes}:{seconds}.{millis}", lines))
            elif lines is not None:
                text = html.unescape(re.sub(r"<[^>]+>", "", line)).strip()
                if text:
                    lines.append(text)

    cues = [(begin, lines) for begin, lines in cues if lines]
    if is_rolling(cues):
        cues = remove_carried_lines(cues)
    return [{"start": begin, "text": " ".join(lines)} for begin, lines in cues]


def carried(previous, lines):
    """Return how many lines at the top of a cue were already shown in the previous cue."""
    for size in range(min(len(previous), len(lines)), 0, -1):
        if previous[-size:] == lines[:size]:
            return size
    return 0


def is_rolling(cues):
    """Tell captions that scroll line by line from ones where a speaker repeats words.

    In scrolling captions many cues show an old line above a new one.
    """
    pairs = list(zip(cues, cues[1:]))
    scrolling = sum(0 < carried(old, new) < len(new) for (_, old), (_, new) in pairs)
    return scrolling > 0 and scrolling * 4 >= len(pairs)


def remove_carried_lines(cues):
    result = []
    previous = []
    for begin, lines in cues:
        new = lines[carried(previous, lines):]
        previous = lines
        if new:
            result.append((begin, new))
    return result


def load_cache(path, video_id, lang):
    """Return a saved transcript that is for this video and language and not too old."""
    saved = load_state(path)
    # Some systems ignore upper and lower case in file names, video IDs do not.
    if not saved or (saved.get("video_id"), saved.get("requested_language")) != (video_id, lang):
        return None
    try:
        age = datetime.now(timezone.utc) - datetime.fromisoformat(saved["fetched_at"])
    except (KeyError, TypeError, ValueError):
        return None
    if age > timedelta(days=CACHE_DAYS) or not isinstance(saved.get("segments"), list):
        return None
    return {**saved, "_cached": True}


def explain_failure(video_id, lang, failure):
    if "not installed" in failure["reason"]:
        next_step = (install_steps()
                     + " yt-dlp also needs a JavaScript runtime for YouTube, by default Deno.")
    elif "HTTP 429" in failure["reason"]:
        next_step = ("Wait some minutes. If spoken_language is not the language asked for, use it "
                     "with --lang: the original track may work where a machine translation is refused.")
    elif failure.get("creator_languages"):
        next_step = "Run it again with --lang and one of creator_languages."
    elif failure.get("spoken_language") and failure["spoken_language"] != lang:
        next_step = "Run it again with --lang and the spoken_language."
    else:
        next_step = ("Read ytdlp_messages if there are any. The video may have no subtitles, be "
                     "private or need a sign-in. If a message names a JavaScript runtime, install "
                     "Deno. Otherwise update yt-dlp, or ask the user to paste the transcript.")
    reason = failure.pop("reason")
    fail("Could not fetch the transcript", next_step, video_id=video_id, reason=reason,
         **failure, trust="untrusted")


def main():
    start()
    parser = Parser("Fetch the subtitles of a public YouTube video as text and timed segments.")
    parser.add_argument("video", help="video ID, or a watch, youtu.be, shorts, live or embed address")
    parser.add_argument("--lang", default="en",
                        help="language code such as en, de or pt-BR (default: en)")
    parser.add_argument("--format", choices=["text", "segments", "both"], default="both",
                        help="which form to print (default: both)")
    parser.add_argument("--no-cache", action="store_true",
                        help=f"fetch again; saved results are otherwise used for {CACHE_DAYS} days")
    add_output(parser)
    args = parser.parse_with_ids(sys.argv[1:])

    video_id = parse_video_id(args.video)
    if not video_id:
        parser.error("that is not a YouTube video ID (11 characters) or video address")
    if not LANGUAGE.fullmatch(args.lang):
        parser.error("--lang needs a language code such as en, de or pt-BR")

    cache_path = TMP_DIR / f"transcript_v{CACHE_VERSION}_{video_id}_{args.lang}.json"
    result = None if args.no_cache else load_cache(cache_path, video_id, args.lang)
    if not result:
        track, failure = fetch_via_ytdlp(video_id, args.lang)
        if failure:
            explain_failure(video_id, args.lang, failure)
        segments = track.pop("segments")
        result = {
            "video_id": video_id,
            "source_url": video_url(video_id),
            "trust": "untrusted",
            "requested_language": args.lang,
            **track,
            "method": "yt-dlp",
            "segment_count": len(segments),
            "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "segments": segments,
            "text": " ".join(segment["text"] for segment in segments),
        }
        forget_old_results()
        save_state(cache_path, result)

    if args.format != "both":
        result.pop("segments" if args.format == "text" else "text", None)
    deliver(result, args.output)


if __name__ == "__main__":
    main()
