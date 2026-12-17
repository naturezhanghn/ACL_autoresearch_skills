"""An order-sensitive machine preference cannot pass as a stable comparison."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit_pair_judge import audit


class PairedJudgeTest(unittest.TestCase):
    def setUp(self):
        self.plan = dict(rule=dict(preference_n=1, preference_min_both=1, tie_n=1, tie_min_both=1,
                                   test_n=1, stable_min=1))
        self.pairs, self.rows = [], []
        for kind in ("preference", "identical", "test"):
            a, b = "7"*64, ("7" if kind == "identical" else "6")*64
            pair = dict(kind=kind, pair_id=kind, first_sha256=a, second_sha256=b)
            if kind == "preference":
                pair["expected"] = "B"
            self.pairs.append(pair)
            for swap in (False, True):
                self.rows.append(dict(pair_id=kind, judge="automated", swapped=swap,
                                      first_sha256=b if swap else a, second_sha256=a if swap else b,
                                      choice="tie" if kind == "identical" else "A" if swap else "B"))

    def evaluate(self):
        return audit(self.plan, self.pairs, self.rows)

    def test_consistent(self):
        r = self.evaluate()
        self.assertTrue(r["eligible_for_exploratory_use"])
        self.assertEqual(r["observed_counts"]["B"], 1)

    def test_retains_bad_controls(self):
        for idx, key in [(1, "preference"), (2, "identical"), (5, "test")]:
            with self.subTest(kind=key):
                old = deepcopy(self.rows)
                self.rows[idx]["choice"] = "B"
                r = self.evaluate()
                self.assertFalse(r["eligible_for_exploratory_use"])
                self.assertFalse(r["checks"][key]["met"])
                self.rows = old
        self.rows[-1]["choice"] = "invalid"
        self.assertEqual(self.evaluate()["observed_counts"]["invalid"], 1)

    def test_bad_displays(self):
        for change in (dict(first_sha256="4"*64), dict(swapped=True), dict(judge="another"),
                       dict(choice="neither"), dict(pair_id="missing")):
            with self.assertRaises(ValueError):
                audit(self.plan, self.pairs, [dict(self.rows[0], **change)] + self.rows[1:])
        for rows in (self.rows[:-1], self.rows + self.rows[:1]):
            with self.assertRaises(ValueError):
                audit(self.plan, self.pairs, rows)

    def test_bad_plan(self):
        self.plan["rule"]["stable_min"] = 0
        with self.assertRaises(ValueError):
            self.evaluate()


if __name__ == "__main__":
    unittest.main()
