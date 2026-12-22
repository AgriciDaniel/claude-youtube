"""Channel and search results: saved results, further pages, cost, and what is missing."""

import private_home  # noqa: F401  first: no test may reach a person's files

import json
import os
import time
import unittest

from helpers import CHANNEL_ID, HAS_GOOGLE, NEEDS_GOOGLE, ScriptCase, api_error

CHANNEL = ("/channels", 200, {"items": [{
    "id": CHANNEL_ID, "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]})


def ids(start, count):
    return [f"v{number:010d}" for number in range(start, start + count)]


def uploads(names, next_page=None):
    return {"items": [{"contentDetails": {"videoId": name}} for name in names],
            **({"nextPageToken": next_page} if next_page else {})}


def videos(names):
    return {"items": [{"id": name, "statistics": {"viewCount": "5"}} for name in names]}


def found(names, next_page=None):
    return {"items": [{"id": {"videoId": name}, "snippet": {"channelId": "c", "title": "Café"}}
                      for name in names], **({"nextPageToken": next_page} if next_page else {})}


@unittest.skipUnless(HAS_GOOGLE, NEEDS_GOOGLE)
class ChannelTest(ScriptCase, unittest.TestCase):

    def fetch(self, *args, answers=()):
        return self.run_script("fetch_channel_data.py", *args, answers=answers)

    def pages(self, first, total, more=None):
        """Answers for a channel whose first page holds `first` videos out of `total`."""
        names = ids(0, total)
        return [CHANNEL, ("pageToken=P2", 200, uploads(names[first:], more)),
                ("/playlistItems", 200, uploads(names[:first], "P2" if total > first else more)),
                (names[first] if total > first else "nothing", 200, videos(names[first:])),
                ("/videos", 200, videos(names[:first]))]

    def test_refused_input(self):
        for raw in ("", "https://example.com/@someone", "https://youtube.com/watch?v=abc", "a b", "@../x",
                    "https://youtube.com/channel/short"):
            with self.subTest(raw):
                self.assert_failed(self.fetch(raw), code=2)
        self.assertEqual(self.requests(), [])

    def test_unknown_channel(self):
        error = self.assert_failed(self.fetch("@nobody", answers=[("/channels", 200, {})]))
        self.assertIn("No channel", error["error"])

    def test_addresses(self):
        for raw, field, value in (("https://www.youtube.com/@Some.One/videos", "forHandle", "Some.One"),
                                  ("youtube.com/@%D0%9C%D0%B8%D1%80", "forHandle", "Мир"),
                                  ("@हिन्दी", "forHandle", "हिन्दी"),
                                  ("https://youtube.com/user/Someone", "forUsername", "Someone")):
            with self.subTest(raw):
                self.log.unlink(missing_ok=True)
                self.assert_ok(self.fetch(raw, answers=[CHANNEL, ("/playlistItems", 200, uploads([]))]))
                self.assertEqual(self.requests("/channels")[0][field], [value])

    def test_more_videos_than_saved(self):
        small = self.assert_ok(self.fetch(CHANNEL_ID, "--videos", "2", answers=self.pages(2, 2, "MORE")))
        self.assertEqual((small["requested"], small["returned"], small["truncated"], small["more_available"]),
                         (2, 2, False, True))
        big = self.assert_ok(self.fetch(CHANNEL_ID, "--videos", "20", answers=self.pages(20, 20, "MORE")))
        self.assertEqual((big["returned"], big.get("_cached")), (20, None))
        again = self.assert_ok(self.fetch(CHANNEL_ID, "--videos", "5"))
        self.assertEqual((again["requested"], again["returned"], len(again["videos"]), again["_cached"],
                          again["more_available"], again["quota_consumed"]), (5, 5, 5, True, True, 0))

    def test_channel_with_fewer_videos(self):
        data = self.assert_ok(self.fetch(CHANNEL_ID, "--videos", "9", answers=self.pages(3, 3)))
        self.assertEqual((data["requested"], data["returned"], data["truncated"]), (9, 3, True))
        self.assertIn("no more", data["truncated_reason"])
        self.assertTrue(self.assert_ok(self.fetch(CHANNEL_ID, "--videos", "30"))["_cached"])

    def test_private_videos_are_reported(self):
        answers = [CHANNEL, ("/playlistItems", 200, uploads(ids(0, 5), "MORE")),
                   ("/videos", 200, videos(ids(0, 4)))]
        data = self.assert_ok(self.fetch(CHANNEL_ID, "--videos", "5", answers=answers))
        self.assertEqual((data["returned"], data["truncated"]), (4, True))
        self.assertIn("private", data["truncated_reason"])

    def test_cost_is_one_unit_per_request(self):
        data = self.assert_ok(self.fetch("@someone", "--videos", "60", answers=self.pages(50, 60)))
        self.assertEqual((data["returned"], len(self.requests())), (60, 6))
        self.assertEqual((data["quota_consumed"], data["search_calls_used"]), (6, 0))
        counters = self.assert_ok(self.run_script("utils/quota_tracker.py", "--check"))["counters"]
        self.assertEqual((counters["units"]["used"], counters["search"]["used"]), (6, 0))

    def test_old_saved_results_are_deleted_and_nothing_else(self):
        folder = self.claude / ".tmp"
        folder.mkdir(parents=True)
        ours = ["channel_v2_handle_a_2026-01-01.json", "transcript_v2_dQw4w9WgXcQ_en.json"]
        others = ["youtube_oauth_token.json", "channel_someone.json", "transcript_v2_notes.txt", "my_channel_v2_x.json"]
        for name in ours + others + ["channel_v2_id_new.json"]:
            (folder / name).write_text("{}")
            if name != "channel_v2_id_new.json":
                os.utime(folder / name, (time.time() - 31 * 86400,) * 2)
        self.assert_ok(self.fetch(CHANNEL_ID, answers=self.pages(1, 1)))
        left = {path.name for path in folder.iterdir()}
        self.assertFalse(left & set(ours))
        self.assertLessEqual({*others, "channel_v2_id_new.json"}, left)

    def test_label_and_private_file(self):
        data = self.assert_ok(self.fetch(CHANNEL_ID, answers=self.pages(3, 3)))
        self.assertEqual(data["trust"], "untrusted")
        self.assertTrue(data["source_url"].endswith(CHANNEL_ID))
        saved, = (self.claude / ".tmp").glob("channel_*")
        self.assertEqual(json.loads(saved.read_text(encoding="utf-8"))["trust"], "untrusted")
        if os.name != "nt":
            self.assertEqual(saved.stat().st_mode & 0o777, 0o600)


@unittest.skipUnless(HAS_GOOGLE, NEEDS_GOOGLE)
class SearchTest(ScriptCase, unittest.TestCase):

    def search(self, *args, answers=()):
        return self.run_script("search_competitor_videos.py", *args, answers=answers)

    def two_pages(self, second=(200, None)):
        names = ids(0, 80)
        status, body = second
        return [("pageToken=P2", status, body or found(names[50:])), ("/search", 200, found(names[:50], "P2")),
                (names[50], 200, videos(names[50:])), ("/videos", 200, videos(names[:50]))]

    def test_refused_arguments(self):
        for args in ([], ["  "], ["x", "--max-results", "0"], ["x", "--days", "-1"], ["x", "--days", "99999999"],
                     ["--channel-id", "@someone"], ["x", "--query-file", "missing.txt"]):
            with self.subTest(args):
                self.assert_failed(self.search(*args), code=2)
        self.assertEqual(self.requests(), [])

    def test_query_file(self):
        file = self.home / "query.txt"
        text = '$(touch PWNED) "Café" -日本'
        file.write_text("\ufeff" + text + "\r\n", encoding="utf-8")
        answers = [("/search", 200, found(["a"])), ("/videos", 200, videos(["a"]))]
        data = self.assert_ok(self.search("--query-file", str(file), answers=answers))
        self.assertEqual(data["query"], text)
        self.assertEqual(self.requests("/search")[0]["q"], [text])
        self.assert_failed(self.search("other", "--query-file", str(file)), code=2)
        file.write_bytes(b"\xff\xfe\xfa")
        self.assert_failed(self.search("--query-file", str(file)), code=2)
        file.write_text("\n")
        self.assert_failed(self.search("--query-file", str(file)), code=2)

    def test_second_page(self):
        result = self.search("cooking", "--max-results", "80", answers=self.two_pages())
        data = self.assert_ok(result)
        self.assertEqual((data["requested"], data["returned"], data["truncated"]), (80, 80, False))
        self.assertEqual((data["search_calls_used"], data["quota_consumed"]), (2, 2))
        self.assertIn("up to 2 of the 100 searches", json.loads(result.stderr)["notice"])

    def test_fewer_results_than_asked(self):
        data = self.assert_ok(self.search("cooking", "--max-results", "200", answers=self.two_pages()))
        self.assertEqual((data["returned"], data["truncated"], data["search_calls_used"]), (80, True, 2))
        self.assertIn("no more results", data["truncated_reason"])

    def test_failed_second_page_keeps_the_first(self):
        result = self.search("cooking", "--max-results", "80",
                             answers=self.two_pages((403, api_error(403, "quotaExceeded"))))
        self.assertIn("midnight Pacific", self.assert_failed(result)["next_step"])
        data = json.loads(result.stdout)
        self.assertEqual((data["returned"], data["truncated"]), (50, True))

    def test_not_enough_searches_left(self):
        self.assert_ok(self.run_script("utils/quota_tracker.py", "--consume", "search.list", "--count", "99"))
        self.assert_failed(self.search("cooking", "--max-results", "80"))
        self.assertEqual(self.requests(), [])

    def test_output_file_keeps_the_text_out_of_the_conversation(self):
        file = self.home / "found.json"
        result = self.search("cooking", "--max-results", "50", "--output", str(file), answers=self.two_pages())
        short = self.assert_ok(result)
        self.assertEqual((short["saved_to"], short["returned"]), (str(file.resolve()), 50))
        self.assertEqual(short["videos"][0]["video_id"], "v0000000000")
        saved = json.loads(file.read_text("utf-8"))
        self.assertEqual((saved["trust"], saved["videos"][0]["title"]), ("untrusted", "Café"))
        self.assertNotIn("Café", result.stdout + result.stderr)
        self.assertNotIn("title", result.stdout)
        if os.name != "nt":
            self.assertEqual(file.stat().st_mode & 0o777, 0o600)

    def test_output_never_replaces_a_file(self):
        mine = self.home / "mine.json"
        mine.write_text("mine")
        for name in (mine, self.home / "notes.txt", self.home / "no such folder" / "a.json"):
            with self.subTest(name):
                self.assert_failed(self.search("cooking", "--output", str(name)), code=2)
        self.assertEqual(mine.read_text(), "mine")
        self.assertEqual(self.requests(), [])

    def test_codes_in_search_titles_are_read(self):
        answers = [("/search", 200, {"items": [{"id": {"videoId": "a"}, "snippet": {
            "channelId": "c", "title": "Don&#39;t &amp; do", "channelTitle": "A &amp; B"}}]}), ("/videos", 200, videos(["a"]))]
        [video] = self.assert_ok(self.search("cooking", answers=answers))["videos"]
        self.assertEqual((video["title"], video["channel_title"]), ("Don't & do", "A & B"))

    def test_labels(self):
        data = self.assert_ok(self.search("cooking", "--max-results", "50", answers=self.two_pages()))
        self.assertEqual(data["trust"], "untrusted")
        self.assertEqual(data["videos"][0]["source_url"], "https://www.youtube.com/watch?v=v0000000000")
        self.assertEqual(data["videos"][0]["title"], "Café")


if __name__ == "__main__":
    unittest.main()
