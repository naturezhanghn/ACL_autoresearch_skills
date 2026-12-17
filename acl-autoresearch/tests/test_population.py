"""A frozen denominator is checked against the labels and parent groups used for scoring."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import verify_population as gate
from contract_lib import load_structured
from run_state import stage_gate_checks
from check_scientific_scale import evaluate_matrix
from replay_results import raw_scores


class PopulationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "logs").mkdir()
        example = SKILL / "assets/replay-demo"
        for file in ("labels.jsonl", "predictions.jsonl", "terms.md"):
            shutil.copyfile(example / file, self.root / file)
        self.spec = load_structured(example / "experiment_matrix.yaml")
        self.cfg = gate.read(example / "population.json")
        self.save(gate.PLAN, self.cfg)
        self.rows = list(gate.records(self.root / "labels.jsonl"))

    def save(self, path, value):
        (self.root / path).write_text(json.dumps(value) + "\n")

    def lines(self, path, rows):
        (self.root / path).write_text("".join(json.dumps(row) + "\n" for row in rows))

    def call(self, *args):
        with patch.object(sys, "argv", ["audit", "--root", str(self.root), *args]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            gate.main()

    def phase(self, step):
        return stage_gate_checks(dict(root=str(self.root)), step)

    def test_missing_then_valid_and_stale(self):
        for step in ("data_gate", "pilot", "experiment"):
            self.assertTrue(self.phase(step))
        self.call("--freeze")
        self.call()
        with self.assertRaises(SystemExit):
            self.call("--freeze")
        for step in ("data_gate", "pilot", "experiment"):
            self.assertFalse(self.phase(step))
        d = gate.verify_if_registered(self.root, self.spec)
        self.assertIn("Evaluation-only", str(d["limits"]))
        self.assertNotIn(str(self.root), str(d))
        (self.root / "terms.md").write_text("Changed terms")
        self.assertTrue(self.phase("data_gate"))
        with self.assertRaisesRegex(ValueError, "stale"):
            gate.verify_if_registered(self.root)

    def test_matrix_and_real_labels(self):
        (self.root / "results").mkdir()
        for k, v in raw_scores(self.root, self.spec, self.spec["result_replay"]).items():
            self.save("results/" + k + ".json", v)
        self.call("--freeze")
        result = evaluate_matrix(self.spec, verify_dir=self.root)
        self.assertEqual(result["verdict"], "PASS", result)
        self.assertEqual(result["population"]["evaluation"], {"fixture": 8})
        self.spec["datasets"][0]["split_total"] = 9
        bad = evaluate_matrix(self.spec, verify_dir=self.root)
        self.assertEqual(bad["verdict"], "BLOCKED")
        self.assertIn("denominator", str(bad["errors"]))

    def test_no_label_or_condition_swap(self):
        self.call("--freeze")
        self.spec["datasets"][0]["evidence_path"] = "scoring.jsonl"
        for col, value in (("id", 10), ("gold", "0"), ("parent", 1), ("condition", "other")):
            rows = [dict(item) for item in self.rows]
            rows[0][col] = value
            self.lines("scoring.jsonl", rows)
            with self.assertRaisesRegex(ValueError, "scoring IDs"):
                gate.verify_if_registered(self.root, self.spec)

    def test_lineage_and_label_collisions(self):
        self.cfg["columns"].update(text="text", lineage=["source_id"])
        self.save(gate.PLAN, self.cfg)
        for i, row in enumerate(self.rows):
            row.update(source_id=333, text=f"case {i}")
        self.lines("labels.jsonl", self.rows)
        with self.assertRaisesRegex(ValueError, "lineage"):
            gate.inspect(self.root)
        for row in self.rows:
            row["source_id"] = row["parent"]
        self.rows[0]["text"] = "CASE 1"
        self.lines("labels.jsonl", self.rows)
        with self.assertRaises(ValueError):
            gate.inspect(self.root)
        self.cfg["collision_review"] = "decision.md"
        self.save(gate.PLAN, self.cfg)
        (self.root / "decision.md").write_text("Synthetic pair. Labels depend on context. Keep both.")
        value = gate.inspect(self.root)
        self.assertEqual(value["text_audit"]["groups_with_conflicting_labels"], 1)
        self.assertNotIn("review_sha256", value["text_audit"])

    def test_shared_parent_across_train_and_evaluation(self):
        self.cfg.update(evaluation_only=False)
        self.cfg["splits"]["train"] = "train.jsonl"
        self.save(gate.PLAN, self.cfg)
        self.lines("train.jsonl", [dict(self.rows[0], id=100)])
        with self.assertRaisesRegex(ValueError, "cross-split overlap"):
            gate.inspect(self.root)
        self.lines("train.jsonl", [dict(self.rows[0], id=100, parent=150)])
        self.call("--freeze")
        self.assertFalse(self.phase("pilot"))
        self.lines("train.jsonl", [dict(self.rows[0], id=100, parent=151)])
        self.assertTrue(self.phase("experiment"))

    def test_bad_receipt_and_missing_registration(self):
        self.call("--freeze")
        (self.root / gate.PLAN).unlink()
        self.assertTrue(self.phase("data_gate"))
        (self.root / gate.RECEIPT).unlink()
        self.assertIsNone(gate.verify_if_registered(self.root))
        self.assertFalse(self.phase("data_gate"))
        self.cfg["datasets"]["fixture"].update(total=9, excluded={"not eligible": True})
        self.save(gate.PLAN, self.cfg)
        with self.assertRaisesRegex(ValueError, "excluded"):
            gate.inspect(self.root)

    def test_training_requires_same_files(self):
        self.cfg["evaluation_only"] = False
        self.cfg["splits"]["train"] = "train.jsonl"
        self.save(gate.PLAN, self.cfg)
        self.lines("train.jsonl", [dict(self.rows[0], id=100, parent=150)])
        self.call("--freeze")
        self.save("logs/training_plan.json", {"plan": {"data_sha256": "unrelated"}})
        with self.assertRaisesRegex(ValueError, "training snapshot"):
            gate.verify_if_registered(self.root)


if __name__ == "__main__":
    unittest.main()
