"""Offline checks for fair comparisons. No model, accelerator or service required."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from compare_resources import check, load

PLAN = SKILL / "assets/comparison-budget.example.yaml"


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.plan = load(PLAN, PLAN.read_bytes())
        self.report = check(self.plan)
        keys = list(self.plan["common"])
        self.actual = dict(arms={n: {k: a[k] for k in keys} for n, a in self.report["arms"].items()},
                           shared={k: self.report["shared"][k] for k in keys})

    def test_allocation_and_charges(self):
        self.assertEqual(self.report["verdict"], "PASS")
        self.assertEqual(self.report["totals"]["unique_labels"], 56)
        self.assertEqual(self.report["totals"]["gpu_seconds"], 1770)
        self.assertEqual(self.report["totals"]["manual_examples"], 32)
        row = self.report["contrasts"]["clean_direct"]
        self.assertIn("validation", row["differences"])
        self.assertNotIn("pools", row["differences"])
        for arm in self.actual["arms"].values():
            arm["eval_gpu_seconds"] = 50.5
        audited = check(self.plan, self.actual)
        self.assertEqual(audited["verdict"], "PASS")
        self.assertEqual(audited["totals"]["gpu_seconds"], 1722.5)

    def test_pool_identity_and_reused_gold(self):
        self.plan["arms"]["clean_direct"]["train"] = ["seed", "extra", "first_read"]
        report = check(self.plan)
        self.assertEqual(report["arms"]["clean_direct"]["unique_labels"], 56)
        self.assertEqual(report["verdict"], "PASS")
        self.plan["label_pools"]["other"] = 16
        self.plan["arms"]["clean_direct"]["train"] = ["seed", "other"]
        self.plan["limits"]["unique_labels"] = 72
        report = check(self.plan)
        self.assertEqual(report["contrasts"]["clean_direct"]["violations"], ["pools"])
        self.assertEqual(report["verdict"], "BLOCKED")

    def test_missing_arms_and_matches(self):
        del self.plan["comparisons"]["frozen"]
        with self.assertRaises(ValueError):
            check(self.plan)
        self.plan["comparisons"]["frozen"] = dict(match=[" GPU"], purpose="Check the base")
        with self.assertRaises(ValueError):
            check(self.plan)

    def test_more_tuning_or_fewer_steps(self):
        for k in ("tuning_trials", "training_slots", "updates", "expert_minutes", "manual_examples", "evaluation_cases"):
            with self.subTest(k=k):
                s = copy.deepcopy(self.plan)
                s["arms"]["clean_selected"]["costs"][k] = self.plan["common"][k] - 1
                r = check(s)
                self.assertEqual(r["contrasts"]["clean_selected"]["violations"], [k])
                self.assertEqual(r["verdict"], "BLOCKED")
                found = copy.deepcopy(self.actual)
                found["arms"]["shuffled"][k] -= 1
                self.assertEqual(check(self.plan, found)["verdict"], "BLOCKED")

    def test_overheads_and_incomplete_charges(self):
        self.actual["shared"]["prep_gpu_seconds"] += 1
        self.actual["arms"]["frozen"]["eval_gpu_seconds"] -= 1
        self.assertIn("shared exceeds reserved prep_gpu_seconds", check(self.plan, self.actual)["errors"])
        del self.actual["shared"]["api_calls"]
        with self.assertRaises(ValueError):
            check(self.plan, self.actual)
        self.plan["shared"]["prep_gpu_seconds"] += 1
        self.assertIn("study exceeds gpu_seconds limit", check(self.plan)["errors"])

    def test_reject_unknown_duplicate_and_invalid_values(self):
        for x in (-1, float("nan"), float("inf"), True, "8", 0.5):
            with self.subTest(value=x):
                self.plan["common"]["rollouts"] = x
                with self.assertRaises(ValueError):
                    check(self.plan)
        for ext, data in (("json", b'{"x":{"b":1,"b":2}}'), ("yaml", b"a: 1\na: 2")):
            with self.assertRaises(ValueError):
                load(Path("plan." + ext), data)

    def test_label_mismatch_and_bad_pool_reference(self):
        self.plan["arms"]["clean_selected"]["validation"] = []
        self.assertIn("validation", check(self.plan)["contrasts"]["clean_selected"]["violations"])
        for refs in (["extra", "extra"], ["absent"], [None]):
            self.plan["arms"]["clean_selected"]["validation"] = refs
            with self.assertRaises(ValueError):
                check(self.plan)

    def test_cli_pins_hash_and_compares_full_reports(self):
        with tempfile.TemporaryDirectory() as d:
            obs = Path(d) / "costs.json"
            obs.write_text(json.dumps(self.actual))
            cmd = [sys.executable, "-B", str(SKILL / "scripts/compare_resources.py"),
                   "--plan", str(PLAN), "--observed", str(obs)]
            for expected, args in [(3, []), (3, ["--expected-sha256", "a" * 64]),
                                   (0, ["--expected-sha256", hashlib.sha256(PLAN.read_bytes()).hexdigest()])]:
                r = subprocess.run(cmd + args, text=True, capture_output=True)
                self.assertEqual(r.returncode, expected, r.stdout)
                self.assertEqual(json.loads(r.stdout)["verdict"], "PASS" if expected == 0 else "BLOCKED")
                self.assertNotIn(str(obs), r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
