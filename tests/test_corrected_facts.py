"""Facts that were wrong once stay corrected.

Each case names a file, the words that must not come back and the words that must be there.
This holds the wording only: a new sentence beside it that says the opposite would pass.
"""

import private_home  # noqa: F401  first: no test may reach a person's files

import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILL = REPO / "skills" / "youtube"
HELP = "https://support.google.com/youtube/answer/"


def facts():
    return json.loads((REPO / "docs" / "facts.json").read_text("utf-8"))


class CorrectedFacts(unittest.TestCase):

    def check(self, name, gone=(), there=()):
        text = " ".join((SKILL / name).read_text("utf-8").split())
        with self.subTest(name):
            for words in gone:
                self.assertNotIn(words, text)
            for words in there:
                self.assertIn(words, text)

    def test_claimed_shorts_over_one_minute(self):
        self.check("references/monetization-guide.md", ["disagree", "not settled", "seen in a search index on 2026-12-22, not opened) are"],
                   ["**A claim on a Short over one minute blocks it.**", "any type, including manual claims", "music or footage"])
        self.check("references/shorts-playbook.md", ["disagree", "is safe either way"],
                   ["is blocked worldwide until the claim is resolved", "can still block", "no active claim on music or footage"])
        self.check("sub-skills/shorts.md", there=["any active claim, on music or footage"])
        quotes = {entry["url"]: entry for entry in facts() if "will be blocked globally on YouTube" in entry["claim"]}
        self.assertEqual(set(quotes), {HELP + "15424877", HELP + "15424877?hl=en-GB"})
        self.assertEqual({(entry["source"], entry["read"] >= "2026-12-23") for entry in quotes.values()}, {("primary", True)})

    def test_pay_rules(self):
        self.check("sub-skills/monetize.md", ["compare the pace: the threshold divided by 12"],
                   ["Shorts views count over 90 days, so divide that threshold by 3"])
        self.check("references/monetization-guide.md",
                   ["Share not stated on the pages read", "not opened", "Channels set as made for kids are excluded"],
                   ["For Shorts, 45% of the part allocated to creators", "or ones with a copyright claim",
                    "have a verified AdSense account", "have music claims", "on Jewels and all Supers together",
                    "labels set after a manual review", "no active Community Guidelines strikes"])

    def test_shorts_incentive_programs_are_quoted_exactly(self):
        line = ("\"may offer bonuses for YouTube Shopping, production credits for brand deals, "
                "and earnings boosts for cultural trend activations\"")
        self.check("references/monetization-guide.md", ["\"may offer bonuses\""], [line])
        self.assertEqual([entry["url"] for entry in facts() if line in entry["claim"]], [HELP + "12843009"])

    def test_thumbnails_notifications_and_hype(self):
        self.check("references/thumbnail-ctr-guide.md", ["titles matter as well", "and the details: [Net Influencer]"],
                   ["you want to test titles alone", "with a title of its own", HELP + "18997321",
                    "Stopping does not bring thumbnail 1 back"])
        self.check("references/algorithm-guide.md", there=[
            "keeps that video out of the Subscriptions feed", "cannot be turned off for a public live stream",
            "must turn on \"Hype with Jewels\"", HELP + "15333704", HELP + "16089387), read 2026-12-23"])

    def test_links_podcasts_and_labels(self):
        self.check("references/repurposing-guide.md",
                   ["comments, posts, channel profile links", "External links there need advanced features", "not opened"],
                   ["external links need the Partner Program", "\"cannot contain advertisements\"", "are public, unless",
                    "turns private", HELP + "14106258", "Japanese or Korean character counts 2", "Needs a verified account"])
        self.check("references/shorts-playbook.md",
                   there=["\"will likely see less distribution within the Shorts feed\"", "/youtube/thread/470890423/"])
        self.check("references/monetization-guide.md", there=["limit the video by age and country"])
        self.check("sub-skills/metadata.md", there=["an age or country limit"])
        self.check("references/seo-playbook.md", there=[
            "From January 2027 such videos also show", "enforcement began in India", "must apply for advanced features",
            "Official Artist Channels"])
        self.check("references/analytics-guide.md", there=["\"Returning viewers\" still exists"])

    def test_analytics_reports(self):
        self.check("references/analytics-guide.md", there=[
            "`SHORTS_CONTENT_LINKS`", "city report needs `sort` and `maxResults` of 250 or less",
            "detail reports of 25 or less", "`province` works only with the filter `country==US`",
            "`month` needs a start date and an end date that are both the first day of a month"])
        self.check("references/shorts-playbook.md", ["Compare the long video's traffic before and after."],
                   ["`SHORTS_CONTENT_LINKS`"])
        self.check("sub-skills/shorts.md", there=["`SHORTS_CONTENT_LINKS`"])
        self.check("sub-skills/analyze.md", ["run a second, longer range and subtract", "The range always ends three days ago"],
                   ["--start", "--end", "--channel"])
        self.check("sub-skills/audit.md", ["It covers only the videos you name"], ["--channel"])

    def test_the_newest_day_may_be_missing(self):
        line = "only includes data up until the last day for which all requested metrics are fully processed"
        self.check("references/analytics-guide.md", there=[line, "analytics/reference/reports/query), read", "each query by its own metrics"])
        held = {entry["file"].rsplit("/", 1)[1] for entry in facts() if line in entry["claim"]
                and entry["url"].endswith("/analytics/data_model") and entry["read"] >= "2026-12-23"}
        self.assertEqual(held, {"fetch_video_analytics.py", "analytics-guide.md"})

    def test_moved_periods_are_checked_again_and_named(self):
        self.check("sub-skills/analyze.md", ["If its row is missing in the daily report"],
                   ["`last_day`", "move the first and the last day of both periods one day earlier", "Do this only once",
                    "repeat step 1 with the new dates", "the dates asked for, the dates used and the reason",
                    "compared with both periods as they were used"])

    def test_tags_that_are_dropped(self):
        self.check("references/seo-playbook.md", there=["\"silently dropped\""])
        self.check("sub-skills/metadata.md", there=["`times_to_check_by_hand`", "`dropped_by_youtube`"])

    def test_one_rule_for_the_age_of_facts(self):
        """The skill opens a link again after some months. The weekly check must ask for it by then."""
        skill = (SKILL / "SKILL.md").read_text("utf-8")
        rule = re.search(r"read more than (\d+) months ago, or more than (\d+) months ago for anything in "
                         r"`(monetization-guide\.md)` or `(dataforseo-integration\.md)`", skill)
        self.assertTrue(rule, "SKILL.md does not say when to open a link again")
        sooner = {"skills/youtube/references/" + rule[3], "skills/youtube/references/" + rule[4], "docs/dataforseo.md"}
        self.assertLessEqual(sooner, {entry["file"] for entry in facts()})
        for entry in facts():
            year, month, day = map(int, entry["read"].split("-"))
            years, month = divmod(month - 1 + int(rule[2] if entry["file"] in sooner else rule[1]), 12)
            with self.subTest(entry["claim"]):
                self.assertLessEqual(entry["recheck"], f"{year + years}-{month + 1:02}-{day:02}")


if __name__ == "__main__":
    unittest.main()
