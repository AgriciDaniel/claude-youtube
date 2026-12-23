"""Subtitles: which track is used, how times and scrolling lines are read, what is refused."""

import private_home  # noqa: F401  first: no test may reach a person's files

import json
import os
import sys
import unittest

from helpers import EXECUTION, ScriptCase

sys.path.insert(0, str(EXECUTION))
from fetch_transcript import parse_subtitles, video_url  # noqa: E402
from utils.common import parse_video_id  # noqa: E402

VIDEO = "dQw4w9WgXcQ"

# Stands in for yt-dlp: notes its arguments, then does what tracks.json says.
FAKE_YTDLP = '''#!{python}
import json, pathlib, sys
here = pathlib.Path(__file__).parent
(here / "started-in.txt").write_text(str(pathlib.Path.cwd()), encoding="utf-8")
with open(here / "calls.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps(sys.argv[1:]) + "\\n")
plan = json.loads((here / "tracks.json").read_text(encoding="utf-8"))
print(json.dumps({{"language": plan.get("spoken"), "subtitles": {{n: [] for n in plan.get("creator", [])}}}}))
output = sys.argv[sys.argv.index("--output") + 1]
for name, text in plan.get("files", {{}}).items():
    pathlib.Path(output + "." + name).write_text(text, encoding="utf-8")
sys.stderr.write(plan.get("stderr", ""))
sys.exit(plan.get("code", 0))
'''


def vtt(*cues):
    return "WEBVTT\n\n" + "\n\n".join(f"{time} --> 00:59:00.000\n{text}" for time, text in cues)


def words(content):
    return " ".join(segment["text"] for segment in parse_subtitles(content))


class ParseTest(unittest.TestCase):

    def test_addresses(self):
        for raw in (VIDEO, f"https://www.youtube.com/watch?v={VIDEO}",
                    f"https://www.youtube.com/watch?app=desktop&v={VIDEO}&t=10s",
                    f"youtube.com/watch?v={VIDEO}", f"https://youtu.be/{VIDEO}?si=abc",
                    f"https://m.youtube.com/shorts/{VIDEO}", f"https://youtube.com/live/{VIDEO}?x=1",
                    f"https://www.youtube-nocookie.com/embed/{VIDEO}"):
            self.assertEqual(parse_video_id(raw), VIDEO, raw)

    def test_refused_addresses(self):
        for raw in ("", "short", "x; touch PWNED", "../../../etc", VIDEO + "x", VIDEO + "\u0660",
                    f"https://example.com/watch?v={VIDEO}", f"file://youtube.com/watch?v={VIDEO}",
                    "https://youtube.com/@someone", "https://youtube.com/watch?list=PL1",
                    "https://www.youtube.com/embed/videoseries?list=PL1", "https://[bad"):
            self.assertIsNone(parse_video_id(raw), raw)

    def test_times_with_and_without_hours(self):
        segments = parse_subtitles(vtt(("59:58.000", "a"), ("01:00:01.500", "b"), ("100:00:00.000", "c")))
        self.assertEqual([s["start"] for s in segments],
                         ["00:59:58.000", "01:00:01.500", "100:00:00.000"])

    def test_srt(self):
        text = "\ufeff1\r\n00:00:01,000 --> 00:00:02,000\r\nfirst\r\n\r\n2\r\n00:00:03,000 --> 00:00:04,000\r\n42\r\n"
        self.assertEqual(parse_subtitles(text), [{"start": "00:00:01.000", "text": "first"},
                                                 {"start": "00:00:03.000", "text": "42"}])

    def test_scrolling_lines_are_not_repeated(self):
        text = vtt(("00:01.000", "hello world"), ("00:02.000", "hello world\nthis is line two"),
                   ("00:03.000", "this is line two\nand line three"))
        self.assertEqual(words(text), "hello world this is line two and line three")

    def test_youtube_automatic_layout(self):
        text = vtt(("00:00.160", " \nhello<00:00:00.400><c> world</c>"), ("00:02.389", "hello world\n "),
                   ("00:02.399", "hello world\nno<00:00:03.000><c> no no</c>"), ("00:04.000", "no no no\n "),
                   ("00:04.010", "no no no\nthe end"))
        self.assertEqual(words(text), "hello world no no no the end")
        self.assertEqual(parse_subtitles(text)[1]["start"], "00:00:02.399")

    def test_real_repeats_stay(self):
        self.assertEqual(words(vtt(("00:01.000", "No."), ("00:02.000", "No."), ("00:03.000", "Why?"))),
                         "No. No. Why?")

    def test_tags_entities_and_notes(self):
        text = "WEBVTT\n\nNOTE not spoken\n\ncue-1\n00:01.000 --> 00:02.000\n<v Ann>Q&amp;A &lt;live&gt;</v>"
        self.assertEqual(words(text), "Q&A <live>")


@unittest.skipIf(os.name == "nt", "the stand-in for yt-dlp is a script with a shebang line")
class TranscriptTest(ScriptCase, unittest.TestCase):

    def setUp(self):
        super().setUp()
        self.bin = self.home / "bin"
        self.bin.mkdir()
        tool = self.bin / "yt-dlp"
        tool.write_text(FAKE_YTDLP.format(python=sys.executable), encoding="utf-8")
        tool.chmod(0o755)
        self.plan(files={"en.vtt": vtt(("00:01.000", "Café 日本"))}, creator=["en"], spoken="en")

    def plan(self, **plan):
        (self.bin / "tracks.json").write_text(json.dumps(plan), encoding="utf-8")

    def calls(self):
        log = self.bin / "calls.jsonl"
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def fetch(self, *args, **kwargs):
        env = {"PATH": str(self.bin), **kwargs.pop("env", {})}
        return self.run_script("fetch_transcript.py", *args, env=env, **kwargs)

    def test_bad_input_never_reaches_ytdlp(self):
        for args in (["x; touch PWNED"], ["https://example.com/a"], [VIDEO, "--lang", "../en"],
                     [VIDEO, "--lang", "en,all"], [VIDEO, "--lang", ".*"], [VIDEO, "--format", "x"], []):
            with self.subTest(args):
                self.assert_failed(self.fetch(*args), code=2)
        self.assertEqual(self.calls(), [])

    def test_failure_shows_the_warning_of_ytdlp(self):
        self.plan(creator=["de", "live_chat"], code=1,
                  stderr="WARNING: No supported JavaScript runtime could be found\nnoise\n")
        error = self.assert_failed(self.fetch(VIDEO))
        self.assertEqual(error["ytdlp_messages"],
                         ["WARNING: No supported JavaScript runtime could be found"])
        self.assertEqual(error["creator_languages"], ["de"])

    def test_refused_by_youtube_is_not_called_missing(self):
        self.plan(spoken="es", code=1, stderr="ERROR: Unable to download video subtitles for 'en': "
                                              "HTTP Error 429: Too Many Requests\n")
        error = self.assert_failed(self.fetch(VIDEO))
        self.assertIn("429", error["reason"])
        self.assertEqual(error["spoken_language"], "es")
        self.assertIn("--lang", error["next_step"])

    def test_ytdlp_missing(self):
        error = self.assert_failed(self.fetch(
            VIDEO, setup="import os; os.access = lambda *a, **k: False"))
        self.assertIn("requirements.txt", error["next_step"])

    def test_ytdlp_too_slow(self):
        error = self.assert_failed(self.fetch(VIDEO, setup="""
import subprocess
def run(cmd, timeout, **kwargs):
    raise subprocess.TimeoutExpired(cmd, timeout)
subprocess.run = run
"""))
        self.assertIn("90 seconds", error["reason"])

    def test_both_kinds_are_requested_and_creator_wins(self):
        self.plan(files={"en.vtt": vtt(("00:01.000", "machine")), "en-GB.vtt": vtt(("00:01.000", "written"))},
                  creator=["en-GB"], spoken="en")
        data = self.assert_ok(self.fetch(VIDEO))
        self.assertEqual((data["text"], data["caption_source"], data["language"]),
                         ("written", "creator", "en-GB"))
        call, = self.calls()
        self.assertTrue({"--write-subs", "--write-auto-subs"} <= set(call))
        self.assertIn("youtube:skip=translated_subs", call)  # else dozens of downloads

    def test_nothing_is_loaded_from_the_project_folder(self):
        project = self.home / "project"
        project.mkdir()
        planted = project / "yt-dlp"
        planted.write_text("#!/bin/sh\ntouch planted-program-ran\n", encoding="utf-8")
        planted.chmod(0o755)
        setup = f"os.chdir({str(project)!r})"
        path = os.pathsep.join(["", ".", str(self.bin)])
        data = self.assert_ok(self.fetch(VIDEO, setup=setup, env={"PATH": path}))
        self.assertEqual(data["text"], "Café 日本")
        self.assertEqual([item.name for item in project.iterdir()], ["yt-dlp"])
        # yt-dlp reads yt-dlp.conf from the folder it starts in, unless it is told not to.
        call, = self.calls()
        self.assertEqual(call[0], "--ignore-config")
        self.assertNotEqual((self.bin / "started-in.txt").read_text("utf-8"), str(project))

    def test_output_file(self):
        file = self.home / "words.json"
        result = self.fetch(VIDEO, "--output", str(file))
        self.assertEqual(self.assert_ok(result)["segment_count"], 1)
        self.assertNotIn("Café", result.stdout)
        self.assertEqual(json.loads(file.read_text("utf-8"))["text"], "Café 日本")

    def test_automatic_and_translated_are_named(self):
        for spoken, translated in (("en-US", False), ("es", True), (None, None)):
            with self.subTest(spoken):
                self.plan(files={"en.vtt": vtt(("00:01.000", "x"))}, spoken=spoken)
                data = self.assert_ok(self.fetch(VIDEO, "--no-cache"))
                self.assertEqual(data["caption_source"], "automatic")
                self.assertIs(data["machine_translated"], translated)

    def test_id_with_a_leading_hyphen(self):
        for video in ("-abcdefghij", "--bcdefghij"):
            data = self.assert_ok(self.fetch("--format", "text", video))
            self.assertEqual(data["video_id"], video)
            self.assertEqual(self.calls()[-1][-1], video_url(video))

    def test_cache_serves_every_format(self):
        first = self.assert_ok(self.fetch(VIDEO, "--format", "text"))
        self.assertNotIn("segments", first)
        second = self.assert_ok(self.fetch(VIDEO, "--format", "segments"))
        self.assertTrue(second["_cached"])
        self.assertNotIn("text", second)
        self.assertEqual(second["segments"], [{"start": "00:00:01.000", "text": "Café 日本"}])
        self.assertEqual(len(self.calls()), 1)

    def test_cache_that_must_not_be_used(self):
        folder = self.claude / ".tmp"
        folder.mkdir(parents=True)
        (folder / f"transcript_{VIDEO}_en.json").write_text('{"text": "old version"}')
        self.assertEqual(self.assert_ok(self.fetch(VIDEO))["text"], "Café 日本")
        saved = folder / f"transcript_v2_{VIDEO}_en.json"
        good = json.loads(saved.read_text(encoding="utf-8"))
        for change in ({"video_id": VIDEO.lower()}, {"fetched_at": "2020-01-01T00:00:00+00:00"},
                       {"fetched_at": "2020-01-01T00:00:00"}, {"segments": None}, None):
            with self.subTest(change):
                saved.write_text(json.dumps({**good, **change}) if change else "{broken")
                self.assertNotIn("_cached", self.assert_ok(self.fetch(VIDEO)))

    def test_label_and_private_cache(self):
        data = self.assert_ok(self.fetch(VIDEO))
        self.assertEqual((data["trust"], data["source_url"]), ("untrusted", video_url(VIDEO)))
        saved, = (self.claude / ".tmp").glob("transcript_*")
        self.assertEqual(json.loads(saved.read_text(encoding="utf-8"))["trust"], "untrusted")
        self.assertEqual(saved.stat().st_mode & 0o777, 0o600)
        self.assertEqual(saved.parent.stat().st_mode & 0o777, 0o700)

    def test_text_survives_other_system_encodings(self):
        for number, env in enumerate(({"PYTHONIOENCODING": "cp1252"},
                                      {"LC_ALL": "C", "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0"})):
            with self.subTest(env):
                for args in ([VIDEO, "--no-cache"], [VIDEO]):
                    self.assertEqual(self.assert_ok(self.fetch(*args, env=env))["text"], "Café 日本")


if __name__ == "__main__":
    unittest.main()
