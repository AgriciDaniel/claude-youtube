"""Facts that were wrong once stay corrected.

Each case names a file, the words that must not come back and the words that must be there.
This holds the wording only: a new sentence beside it that says the opposite would pass.
"""

import private_home  # noqa: F401  first: no test may reach a person's files

import json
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
                    "labels set after a manual review", "\"may offer bonuses\"", "no active Community Guidelines strikes"])


if __name__ == "__main__":
    unittest.main()
