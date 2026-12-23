import unittest

from freeze_packs import family
from review import shortlist


class Protocol(unittest.TestCase):
    def setUp(self):
        self.cards = [
            dict(item=str(i), word=str(i), valid_pos="N") for i in range(1000)
        ]
        self.panel = {
            c["item"]: dict(current=4, gpt=3, qwen=4, muse=3) for c in self.cards
        }

    def test_skip_small_and_keep_consensus_against_current(self):
        self.assertEqual(shortlist(self.cards, self.panel), [])
        self.panel["8"].update(gpt=2, qwen=2, muse=2)
        self.panel["9"].update(gpt=1, muse=5)
        self.assertEqual(
            {r["item"] for r in shortlist(self.cards, self.panel)}, {"8", "9"}
        )

    def test_cap_blind_and_order_independent(self):
        for row in self.panel.values():
            row.update(gpt=2)
        self.panel["99"].update(gpt=1, muse=5)
        result = shortlist(self.cards, self.panel)
        self.assertEqual(len(result), 100)
        self.assertIn(self.cards[99], result)
        self.assertEqual(
            result,
            shortlist(self.cards[::-1], dict(reversed(list(self.panel.items())))),
        )
        self.assertTrue(all(set(r) == {"item", "word", "valid_pos"} for r in result))

    def test_reject_holdout_missing_votes_or_leaks(self):
        with self.assertRaises(ValueError):
            shortlist(self.cards[:500], self.panel)
        self.cards[0]["level"] = 4
        with self.assertRaises(ValueError):
            shortlist(self.cards, self.panel)
        del self.cards[0]["level"]
        del self.panel["8"]["muse"]
        with self.assertRaises(ValueError):
            shortlist(self.cards, self.panel)

    def test_orthography(self):
        self.assertEqual(family("ață"), family("ATA"))
        self.assertEqual(family("ţară"), family("t\u0326ara"))
