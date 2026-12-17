"""Exercise real subprocess order, reservations, crash protection and identity checks without GPUs."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

S = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(S))
from contract_lib import load_structured
from run_state import stage_gate_checks
import training_plan as tp
import training_run as run

DRIVER = """
import argparse, json, hashlib, os
from pathlib import Path
p = argparse.ArgumentParser()
p.add_argument("--request", type=Path)
p.add_argument("--trace", type=Path)
a = p.parse_args()
v = json.loads(a.request.read_text())
v.update(peak_memory_mib=32, api_calls=0)
if v["stage"] == "pilot":
    if os.getenv('TEST_CRASH') == 'yes':
        raise SystemExit(12)
    v.update(healthy=True, reload_verified=True, updates=4, training_tokens=20)
if v["stage"] == "fit":
    v.update(updates=48, training_tokens=400, input_order_sha256="b"*64,
             checkpoint_sha256="c"*64, initial_state_sha256="d"*64)
    if os.getenv("TEST_DRIFT") == v["arm"]:
        v["input_order_sha256"] = "e"*64
if v["stage"] == "evaluation":
    Path("pred.jsonl").write_text("{}")
    v.update(predictions="pred.jsonl", predictions_sha256=hashlib.sha256(b"{}").hexdigest())
a.trace.write_text(json.dumps(v))
"""


class ScheduleTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / "logs").mkdir()
        self.driver = self.root / "driver.py"
        self.driver.write_text(DRIVER)
        self.p = load_structured(S.parent / "assets/training-plan.example.yaml")
        self.p.update(execution=dict(driver_sha256=tp.sha(self.driver), pilot_timeout_seconds=30,
                                     evaluation_timeout_seconds=60), seeds=[4, 7])
        self.path = self.root / run.FROZEN
        self.summary = tp.snapshot(self.p, self.path)
        self.env = patch.dict(os.environ, CUDA_VISIBLE_DEVICES="GPU-test")
        self.env.start()
        self.addCleanup(self.env.stop)

    def execute(self, stage="all"):
        return run.run(self.root, stage, self.driver)

    def test_order_resume_and_replay(self):
        task = self.execute("schedule")
        self.assertEqual([x["stage"] for x in task["tasks"]], ["pilot"] + ["fit"]*4 + ["evaluation"])
        self.assertEqual([x["arm"] for x in task["tasks"][1:-1]], ["aligned", "shuffled", "shuffled", "aligned"])
        self.assertFalse((self.root / run.JOBS).exists())
        state = {"root": str(self.root)}
        self.assertTrue(stage_gate_checks(state, "pilot"))
        with self.assertRaisesRegex(ValueError, "complete pilot"):
            self.execute("fit")
        self.execute("pilot")
        self.assertFalse(stage_gate_checks(state, "pilot"))
        with self.assertRaisesRegex(ValueError, "complete fit"):
            self.execute("evaluation")
        self.assertEqual(self.execute("fit")["fits"], 4)
        report = self.execute("evaluation")
        self.assertEqual(report["usage"]["optimizer_steps"], 4 * 48 + 4)
        self.assertEqual(report["usage"]["training_tokens"], 4 * 400 + 20)
        self.assertEqual(self.execute(), report)
        self.assertFalse(stage_gate_checks(state, "experiment"))
        (self.root / "pred.jsonl").write_text("changed")
        self.assertTrue(stage_gate_checks(state, "experiment"))
        with self.assertRaisesRegex(ValueError, "predictions changed"):
            self.execute()

    def test_no_hidden_retry(self):
        with patch.dict(os.environ, TEST_CRASH="yes"), self.assertRaisesRegex(ValueError, "failed"):
            self.execute()
        receipt = self.root / run.JOBS / "job-000/receipt.json"
        self.assertEqual(load_structured(receipt)["exit_code"], 12)
        self.assertGreater(load_structured(receipt)["seconds"], 0)
        with self.assertRaisesRegex(ValueError, "failed"):
            self.execute()
        self.assertFalse((self.root / run.JOBS / "job-001").exists())
        self.assertFalse((self.root / run.LEDGER).exists())

    def test_freeze_ceiling_and_identity(self):
        self.assertEqual(self.summary["upper_bounds"]["optimizer_steps"], 4 * 48 + 8)
        for change in ({"max_optimizer_steps": 192}, {"max_training_tokens": 192*16*128}, {"max_api_calls": 1}):
            with self.assertRaises(ValueError):
                tp.validate(dict(self.p, budget=dict(self.p["budget"], **change)))
        with patch.dict(os.environ, CUDA_VISIBLE_DEVICES="0,1"), self.assertRaisesRegex(ValueError, "GPU"):
            self.execute()
        self.driver.write_text(DRIVER + "\n")
        with self.assertRaisesRegex(ValueError, "driver"):
            self.execute()
        self.assertFalse((self.root / run.JOBS).exists())

    def test_pair_mismatch_stops_before_next_seed(self):
        with patch.dict(os.environ, TEST_DRIFT="shuffled"), self.assertRaisesRegex(ValueError, "different"):
            self.execute()
        self.assertFalse((self.root / run.JOBS / "job-003").exists())
        self.assertFalse((self.root / run.LEDGER).exists())

    @unittest.skipUnless(os.name == "posix", "POSIX timeout")
    def test_timeout_receipt(self):
        self.driver.write_text("import time\ntime.sleep(600)\n")
        p = dict(self.p, execution=dict(self.p["execution"], pilot_timeout_seconds=1, driver_sha256=tp.sha(self.driver)))
        tp.snapshot(p, self.root / "other.json")
        (self.root / "other.json").replace(self.path)
        with self.assertRaisesRegex(ValueError, "failed"):
            self.execute()
        status = load_structured(self.root / run.JOBS / "job-000/receipt.json")
        self.assertEqual(status["exit_code"], 124)
        self.assertLess(status["seconds"], 10)
