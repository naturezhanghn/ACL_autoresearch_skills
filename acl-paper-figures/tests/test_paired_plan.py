"""Cross-check the prospective paired test by enumerating the trinomial outcomes."""
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/plan_paired_accuracy.py"
EXAMPLE = ROOT / "assets/paired-accuracy.example.json"
sys.path.insert(0, str(SCRIPT.parent))
AVAILABLE = importlib.util.find_spec("scipy") and importlib.util.find_spec("numpy")
if AVAILABLE:
    import plan_paired_accuracy as plan


def exact(n, q, d, alpha):
    total = 0
    for w in range(n + 1):
        for l in range(n - w + 1):
            if w <= l:
                continue
            m = w + l
            p = 2 * sum(math.comb(m, k) for k in range(l + 1)) / (2 ** m)
            if p <= alpha:
                total += (math.comb(n, w) * math.comb(n - w, l) *
                          ((q+d)/2)**w * ((q-d)/2)**l * (1-q)**(n-w-l))
    return total


@unittest.skipUnless(AVAILABLE, "optional NumPy and SciPy")
class Power(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads(EXAMPLE.read_text())

    def test_small_exact_and_discrete_boundary(self):
        for alpha in (.05, .01, .125):
            k = plan.critical_wins(plan.np.arange(30), alpha/2)
            for n in (1, 5, 9, 16, 29):
                for q, d in ((.12, .12), (.6, .03), (1., .5), (1., 1.), (.7, 0)):
                    self.assertAlmostEqual(plan.positive_power(n, q, d, k),
                                           exact(n, q, d, alpha), places=12)

    def test_report_joint_power_and_shared_predictions(self):
        r = plan.design(self.spec)
        self.assertEqual(r["smallest_feasible_grid_n"], 3000)
        self.assertEqual(r["alpha_per_two_sided_test"], .025)
        t = r["grid"][4]
        self.assertEqual(t["costs"]["predictions"], 9300)
        self.assertAlmostEqual(t["joint_lower_bound"], .8408078428844924, places=9)
        self.assertEqual(r["grid"][-1]["over"], ["annotations", "gpu_seconds", "predictions"])

    def test_impossible_design_is_explicit(self):
        self.spec["caps"]["annotations"] = 2000
        r = plan.design(self.spec)
        self.assertEqual(r["status"], "NO_GRID_OPTION")
        self.assertIsNone(r["smallest_feasible_grid_n"])

    def test_reject_invalid_estimand_and_probabilities(self):
        for key, value in (("estimand", "macro_f1"), ("alpha", True), ("grid", [100, 100]),
                           ("unit", " "), ("target_joint_power", 1)):
            with self.assertRaises(ValueError):
                plan.design(dict(self.spec, **{key: value}))
        for value in ([.01], [0], [True], [1.2], [float("nan")], [], ["0.25"]):
            self.spec["comparisons"][0]["discordance"] = value
            with self.assertRaises(ValueError):
                plan.design(self.spec)

    def test_reject_missing_cost_and_invalid_cli(self):
        del self.spec["fixed"]["predictions"]
        with self.assertRaises(ValueError):
            plan.design(self.spec)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "case.json"
            f.write_text('{"alpha":0.1,"alpha":0.2}')
            done = subprocess.run([sys.executable, "-B", str(SCRIPT), "--plan", str(f)],
                                  capture_output=True, text=True)
            self.assertEqual(done.returncode, 2)
            self.assertEqual(json.loads(done.stdout)["status"], "INVALID")


if __name__ == "__main__":
    unittest.main()
