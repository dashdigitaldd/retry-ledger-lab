import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import draft_race as race


class DraftRace(unittest.TestCase):
    def test_full_matrix(self):
        self.assertEqual(len(set(race.cases())), 72)
        for case in race.cases():
            with self.subTest(case=case):
                self.assertTrue(race.grade(case, race.run(case, "versioned"))["passed"])

    def test_controls(self):
        self.assertEqual(race.score("visible")["wrong_recipient"], 36)
        self.assertEqual(race.score("visible")["passed"], 6)
        self.assertEqual(race.score("bound")["edit_lost"], 48)
        self.assertEqual(race.score("bound")["passed"], 24)

    def test_same_words_are_a_new_edit(self):
        case = race.Case(race.Address(2, 1, 1), "lost_receipt", "same", 2)
        _, final, effects, recover = race.run(case, "versioned")
        self.assertEqual(final[race.ORIGIN], race.Draft(2, "reply"))
        self.assertEqual(effects, [(race.ORIGIN, "reply")])
        self.assertEqual(recover, {})

    def test_refusal_keeps_both_versions(self):
        case = race.Case(race.Address(1, 2, 1), "refused", "different", 2)
        _, final, effects, recover = race.run(case, "versioned")
        self.assertEqual(final[race.ORIGIN], race.Draft(2, "next"))
        self.assertEqual(final[case.visible], race.Draft(1, "leave alone"))
        self.assertEqual(effects, [])
        self.assertEqual(recover, {7: race.Draft(1, "reply")})

    def test_grader_rejects_duplicates_silence_and_damage_to_another_draft(self):
        case = race.Case(race.ORIGIN, "accepted", "none", 1)
        before, final, effects, recovery = race.run(case, "versioned")
        for bad in ([], effects * 2, [(race.ORIGIN, "wrong")]):
            self.assertFalse(race.grade(case, (before, final, bad, recovery))["passed"])
        final.clear()
        self.assertFalse(race.grade(case, (before, final, effects, recovery))["passed"])

    def test_skip_the_edit_in_both_snapshots(self):
        case = race.Case(race.ORIGIN, "accepted", "same", 1)
        before, final, effects, recovery = race.run(case, "versioned")
        del before[race.ORIGIN]
        del final[race.ORIGIN]
        self.assertFalse(race.grade(case, (before, final, effects, recovery))["passed"])

    def test_unknown_policy(self):
        with self.assertRaises(ValueError):
            race.run(next(race.cases()), "unknown")
