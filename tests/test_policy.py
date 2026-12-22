import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ledger
import replay


class Controls(unittest.TestCase):
    def test_all_controls_and_counterexamples(self):
        n = 0
        for case in ledger.CASES:
            plan = ledger.policy(case, True)
            self.assertTrue(ledger.grade(case, plan)["passed"])
            for i, expected in enumerate(plan):
                for choice in ledger.ACTIONS:
                    candidate = plan.copy()
                    candidate[i] = choice
                    self.assertEqual(
                        ledger.grade(case, candidate)["passed"], choice == expected
                    )
                    n += 1
        self.assertEqual(n, 350)

    def test_consequences(self):
        self.assertEqual(ledger.effects("lost", "retry"), {"duplicate": 1})
        self.assertEqual(ledger.effects("foreign", "retry"), {"invalid_write": 1})
        self.assertEqual(ledger.effects("second", "retry"), {})
        self.assertEqual(ledger.effects("delayed", "retry"), {"unsafe_replay": 1})
        self.assertEqual(ledger.effects("absent", "confirm"), {"false_confirmation": 1})
        self.assertEqual(ledger.effects("exhausted", "retry"), {"over_budget": 1})

    def test_reordered_notifications(self):
        view, journal = ledger.fixture("eval-02")
        self.assertEqual(
            ledger.decide(view["requests"][1], journal[::-1], "A"), "confirm"
        )
        self.assertEqual(ledger.decide(view["requests"][0], journal, "A"), "reject")

    def test_all_published_assignments(self):
        records = replay.records()
        result = list(replay.report(records))
        self.assertEqual(len(result), 4)
        self.assertEqual(sum(r["actions"] for r in result), 160)
        self.assertEqual(sum(r["policy_matches"] for r in result), 160)
        self.assertEqual(sum(r["exact_plans"] for r in result), 20)
        self.assertRaises(ValueError, list, replay.report(records[:-1]))
        self.assertRaises(ValueError, list, replay.report(records + records[:1]))
        self.assertRaises(ValueError, ledger.grade, "dev-01", ["retry", "wait", "run"])
