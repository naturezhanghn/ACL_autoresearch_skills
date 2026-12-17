import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "scripts"))
from failure_sensitivity import assess
from replay_results import load_structured, raw_scores


class FailureSensitivity(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        demo = BASE / "assets" / "replay-demo"
        shutil.copyfile(demo / "labels.jsonl", self.root / "labels.jsonl")
        self.spec = load_structured(demo / "experiment_matrix.yaml")
        self.path = self.root / "predictions.jsonl"
        self.rows = [json.loads(s) for s in (demo / self.path.name).read_text().splitlines()]
        (self.root / "results").mkdir()

    def export(self):
        self.path.write_text("".join(json.dumps(r) + "\n" for r in self.rows))
        result = raw_scores(self.root, self.spec, self.spec["result_replay"])
        for key in ("scores", "intervals"):
            (self.root / "results" / (key + ".json")).write_text(json.dumps(result[key]))

    def test_complete_and_stale(self):
        self.export()
        rows = assess(self.root, self.spec)["results"]
        self.assertEqual(len(rows), 3)
        for row in rows:
            for cmp in row["comparisons"].values():
                self.assertEqual(cmp["strict"], cmp["worst"])
                self.assertEqual(cmp["strict"], cmp["best"])
        self.path.write_text(self.path.read_text() + "\n")
        with self.assertRaises(ValueError):
            assess(self.root, self.spec)

    def test_independent_failures(self):
        # One failed treatment, one different failed reference. A double flag counts once.
        self.rows += [dict(r, model="separate") for r in self.rows]
        self.spec["models"].append(dict(self.spec["models"][0], name="separate"))
        cfg = self.spec["result_replay"]
        for name, binding in cfg["predictions"].items():
            binding["model"] = "separate" if name == "reference" else "toy"
        cfg.update(unit="percent", failure_policy="count_wrong")
        self.rows[1].update(output=None, truncated=True, parse_failed=True)
        self.rows[8].update(reference=None, http_filtered=True)
        self.export()
        result = assess(self.root, self.spec)
        self.assertEqual(result["unit"], "fraction")
        all_rows = next(r for r in result["results"] if r["condition"] is None)
        self.assertEqual(all_rows["comparisons"]["reference"],
                         dict(strict=0, worst=-1/8, best=1/8, both_valid=6, includes_zero=True))
        focal = next(r for r in result["results"] if r["condition"] == "focal")
        self.assertEqual(focal["counts"]["reference"]["failed"], 0)
        self.assertEqual(focal["counts"]["changed"]["failed"], 1)
        self.assertEqual(sum(focal["counts"]["changed"]["flag_counts"].values()), 2)
        self.assertEqual(focal["comparisons"]["reference"]["worst"], 0.5)
        self.assertEqual(focal["comparisons"]["reference"]["best"], 0.75)

    def test_shared_row_with_repeated_seeds(self):
        self.rows = [dict(r, seed=s, model=str(s)) for s in (42, 44) for r in self.rows]
        self.spec["models"] = [dict(self.spec["models"][0], name=str(s), seed=s) for s in (42, 44)]
        self.spec["training_evidence"] = {"fixture": True}
        self.spec["result_replay"]["failure_policy"] = "count_wrong"
        self.rows[0]["parse_failed"] = True
        self.export()
        summary = next(r for r in assess(self.root, self.spec)["results"] if r["condition"] is None)
        self.assertEqual((summary["items"], summary["decisions_per_arm"]), (8, 16))
        self.assertEqual(summary["comparisons"]["reference"],
                         dict(strict=1/16, worst=0, best=2/16, both_valid=15, includes_zero=True))

    def test_unsupported_and_fail_closed(self):
        self.rows[2]["http_filtered"] = True
        with self.assertRaises(ValueError):
            self.export()
        for kind in ("sacrebleu", "macro_f1"):
            with self.assertRaisesRegex(ValueError, "exact-label"):
                assess(self.root, {"result_replay": {"kind": kind}})


if __name__ == "__main__":
    unittest.main()
