import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import repair


class Repairs(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(len(repair.TASKS), 10)
        for task in repair.TASKS:
            witness, hidden, reference = repair.split(task)
            self.assertNotIn(witness, hidden)
            self.assertEqual(len(hidden), 2 ** len(task.names.split()) - 1)
            self.assertNotEqual(reference(witness), repair.parse(task.broken, witness)(witness))
            self.assertIn("0", repair.grade(task, task.broken))
            self.assertEqual(repair.grade(task, task.reference), "1" * len(hidden))
            plain = repair.prompt(task, False)
            self.assertEqual(repair.prompt(task, True).split("\nReproduced failure:")[0], plain)
            self.assertNotIn(task.reference, plain)

    def test_rejects_untrusted_input(self):
        for text in ("x()", "x.y", "x[0]", "x + x", "True", "y", "1", "x" * 513):
            with self.assertRaises(ValueError):
                repair.parse(text, ["x"])

    def test_scoring(self):
        rows = [(c, i, a, repair.grade(t, t.reference if a else t.broken))
                for c in ("codex", "claude") for i, t in enumerate(repair.TASKS) for a in (0, 1)]
        self.assertEqual(repair.summary(rows)["codex"]["improved"], 10)
        with self.assertRaises(ValueError):
            repair.summary(rows[:-1])

    def test_missing_outcomes_do_not_count_as_wins(self):
        rows = [[c, i, a, repair.grade(t, t.reference)]
                for c in ("codex", "claude") for i, t in enumerate(repair.TASKS) for a in (0, 1)]
        rows[0][-1] = None
        result = repair.summary(rows)["codex"]
        self.assertEqual((result["paired"], result["improved"], result["unscored"]), (9, 0, 1))
        with self.assertRaises(ValueError):
            repair.parse("x and", ["x"])

    def test_archived_score(self):
        import json
        data = json.loads(Path(repair.__file__).with_name("repair-results.json").read_text())
        self.assertEqual(data["cases"], repair.fingerprint())
        result = repair.summary(data["rows"])
        self.assertEqual(result["codex"], dict(paired=10, plain=10, assisted=10, improved=0, regressed=0, unscored=0))
        self.assertEqual((result["claude"]["paired"], result["claude"]["unscored"]), (0, 16))
