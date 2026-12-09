"""Regression tests for verified scientific screening and the cached pilot runner."""
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from experiment_runner import ParallelCachedRunner, check_pilot_health


class ScientificScreeningTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "logs").mkdir()
        self.matrix = self.root / "logs" / "experiment_matrix.json"
        self.spec = {
            "paper_type": "long", "contribution_track": "method", "upstream_only": False,
            "datasets": [{"name": d, "split_total": 3, "evaluated_n": 3, "split_unit": "item",
                          "has_leakage_check": True, "data_realism": "natural", "evidence_path": "units.jsonl"}
                         for d in ("x", "y")],
            "models": [{"name": m, "family": m, "role": "evaluated", "model_tier": "modern_pretrained_llm",
                        "health_evidence_path": "responses.jsonl", "truncation_rate_pct": 0,
                        "api_filter_rate_pct": 0, "parse_fail_rate_pct": 0} for m in ("a", "b", "c")],
            "baselines": [{"name": "base", "score": 2.0, "kind": "simple_sanity"},
                          {"name": "reference", "score": 1.7, "kind": "closest_published"}],
            "proposed_method": {"name": "candidate", "metric": "error", "higher_is_better": False,
                                "primary_score": 1.5, "score_evidence_path": "scores.json"},
            "statistics": {"cluster_unit": "document", "uses_iid_on_clustered_prompts": False,
                           "interval_evidence_path": "intervals.json", "total_domains_or_corpora": 2,
                           "block_or_domain_ci_crosses_zero_count": 0},
        }
        self.units = [{"dataset": d, "id": i} for d in ("x", "y") for i in range(3)]
        self.responses = [dict(row, model=m, output="answer", truncated=False, parse_failed=False, http_filtered=False)
                          for row in self.units for m in ("a", "b", "c")]
        self.write_jsonl("units.jsonl", self.units)
        self.write_jsonl("responses.jsonl", self.responses)
        self.scores = {"metric": "error", "higher_is_better": False, "evaluated_n_by_dataset": {"x": 3, "y": 3},
                       "scores": {"base": 2., "reference": 1.7, "candidate": 1.5}}
        self.write("scores.json", self.scores)
        self.write("intervals.json", {"metric": "error", "cluster_unit": "document", "intervals": {"x": [-2, -1], "y": [-3, -1]}})

    def write(self, name, obj):
        (self.root / name).write_text(json.dumps(obj), encoding="utf-8")

    def write_jsonl(self, name, rows):
        (self.root / name).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    def cli(self, tool, *args):
        res = subprocess.run([sys.executable, str(SCRIPTS / tool), *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        return res.returncode, json.loads(res.stdout)

    def run_gate(self):
        self.write(self.matrix, self.spec)
        return self.cli("check_scientific_scale.py", "audit-idea", "--idea-dir", self.root)

    def test_verified_then_observably_stale(self):
        code, gate = self.run_gate()
        self.assertEqual(code, 0, gate)
        self.assertEqual(gate["summary"]["relative_gain_pct"], 25)
        self.assertEqual(gate["evidence_sha256"]["scores.json"], hashlib.sha256((self.root / "scores.json").read_bytes()).hexdigest())
        self.assertEqual(self.cli("score_acl_rubric.py", "--auto-audit", self.root)[0], 0)
        self.scores["scores"]["candidate"] = 2.4
        self.write("scores.json", self.scores)
        self.assertEqual(self.run_gate()[0], 3)
        code, result = self.cli("score_acl_rubric.py", "--auto-audit", self.root)
        self.assertEqual(code, 3)
        self.assertIsNone(result["scores"])

    def test_missing_project_or_evidence(self):
        self.write(self.matrix, self.spec)
        code, result = self.cli("check_scientific_scale.py", "check", "--spec", self.matrix)
        self.assertEqual((code, result["verdict"]), (3, "DECLARED_ONLY"))
        code, _ = self.cli("check_scientific_scale.py", "check", "--spec", self.matrix, "--verify-dir", self.root / "missing")
        self.assertEqual(code, 3)
        self.matrix.unlink()
        code, result = self.cli("check_scientific_scale.py", "audit-idea", "--idea-dir", self.root)
        self.assertEqual(code, 3)
        self.assertIn("missing", result["errors"][0])
        self.spec["datasets"][0]["evidence_path"] = "../units.jsonl"
        self.assertEqual(self.run_gate()[0], 3)

    def test_long_method_checks_nontrivial_baseline(self):
        self.spec["baselines"].pop()
        self.assertIn("nontrivial", " ".join(self.run_gate()[1]["errors"]))

    def test_import_split_manifest_reports_declared_counts(self):
        for value, expected in [({"eligible": 9, "official_validation": 12}, "root"),
                                ({"corpora": {"fr": {"test_sentences": 12}}}, "root/corpora/fr")]:
            self.write("splits.json", value)
            code, report = self.cli("check_scientific_scale.py", "inspect-splits", "--manifest", self.root / "splits.json")
            self.assertEqual(code, 0)
            self.assertEqual(report["status"], "INVENTORY_ONLY")
            self.assertEqual(report["groups"][0]["group"], expected)

    def test_contradictory_relative_gain(self):
        self.spec["proposed_method"]["relative_improvement_pct"] = 99
        self.assertIn("relative gain", " ".join(self.run_gate()[1]["errors"]))

    def test_dataset_and_model_specific_counts(self):
        self.write_jsonl("units.jsonl", self.units[1:] + [self.units[-1]])
        code, gate = self.run_gate()
        self.assertEqual(code, 3)
        self.assertIn("x records=2", " ".join(gate["errors"]))
        self.assertIn("duplicate", " ".join(gate["errors"]))

    def test_claimed_health_vs_trace(self):
        self.responses[-1]["parse_failed"] = True
        self.write_jsonl("responses.jsonl", self.responses)
        code, result = self.run_gate()
        self.assertEqual(code, 3)
        self.assertIn("parse_fail_rate_pct", " ".join(result["errors"]))

    def test_interval_counts_must_match_endpoints(self):
        self.write("intervals.json", {"metric": "error", "cluster_unit": "document",
                                     "intervals": {"x": [-2, 0], "y": [-3, -1]}})
        self.assertIn("1 intervals include zero", " ".join(self.run_gate()[1]["errors"]))

    def test_compiled_audit_and_stale_sheet(self):
        compiler = SCRIPTS.parents[1] / "acl-data-collection" / "scripts" / "human_audit_kit.py"
        self.write_jsonl("items.jsonl", [dict(id=i, prompt="test prompt", gold="g", output="o") for i in range(3)])
        packet = self.root / "private"
        def invoke(*args):
            return subprocess.run([sys.executable, str(compiler), *map(str, args)], capture_output=True,
                                  text=True, encoding="utf-8", errors="replace", check=True)
        invoke("sample", "--input", self.root / "items.jsonl", "--out-dir", packet)
        for slot in ("A", "B"):
            sheet = packet / f"blind_sheet_annotator_{slot}.csv"
            with sheet.open(encoding="utf-8", newline="") as fh:
                labels = list(csv.DictReader(fh))
            for row in labels:
                row["human_label"] = "ERROR_OR_HALLUCINATION" if row["blind_id"] == "B0001" else "VALID_OR_EQUIVALENT"
            with sheet.open("w", encoding="utf-8", newline="") as fh:
                writer = csv.DictWriter(fh, labels[0].keys())
                writer.writeheader()
                writer.writerows(labels)
        receipt_file = self.root / "logs" / "human_audit.json"
        invoke("compile", "--key", packet / "blind_key_secret.json", "--sheet-a", packet / "blind_sheet_annotator_A.csv",
               "--sheet-b", packet / "blind_sheet_annotator_B.csv", "--rater-a-id", "fixture-a", "--rater-b-id", "fixture-b",
               "--out", receipt_file)
        self.spec["human_or_witness_audit"] = {"executed": True, "sample_size": 3, "double_blind_kappa": 1.,
                                               "receipt_path": "logs/human_audit.json"}
        code, report = self.run_gate()
        self.assertEqual(code, 0, report)
        original = json.loads(receipt_file.read_text())
        self.write(receipt_file, dict(original, disagreement_ids=["invented"]))
        self.assertIn("differs from original", " ".join(self.run_gate()[1]["errors"]))
        self.write(receipt_file, original)
        (packet / "blind_sheet_annotator_A.csv").write_text("updated labels", encoding="utf-8")
        self.assertIn("source digest mismatch", " ".join(self.run_gate()[1]["errors"]))

    def test_diagnostic_null_result(self):
        self.spec.update(paper_type="short", contribution_track="diagnostic_analysis")
        del self.spec["proposed_method"]
        self.spec["primary_result"] = {"metric": "gap", "value": 0, "evidence_path": "diagnostic.json"}
        self.write("diagnostic.json", {"metric": "gap", "value": 0, "evaluated_n_by_dataset": {"x": 3, "y": 3}})
        self.spec["statistics"] = {"cluster_unit": "document", "uses_iid_on_clustered_prompts": False}
        self.assertEqual(self.run_gate()[0], 0)

    def test_unlabeled_audit_key_is_not_a_receipt(self):
        self.spec["human_or_witness_audit"] = {"executed": True, "sample_size": 3, "receipt_path": "key.json"}
        self.write("key.json", {"seed": 42, "n": 3, "items": {"fake": "key value"}})
        self.assertEqual(self.run_gate()[0], 3)


class RunnerTests(unittest.TestCase):
    def test_retry_revision_and_duplicate_requests(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "cache.sqlite"
            runner = ParallelCachedRunner(db, cache_namespace="model-v1")
            bad = runner.run_batch([{"id": 1}], lambda r: {"output": None})
            self.assertEqual(bad["status"], "TRIPPED")
            calls = []
            def good(r):
                calls.append(r)
                time.sleep(.015)
                return {"output": "fixed"}
            result = runner.run_batch([{"id": 1}] * 8, good)
            self.assertEqual(result["status"], "COMPLETED")
            self.assertEqual(len(calls), 1)
            self.assertEqual(ParallelCachedRunner(db, cache_namespace="model-v1").run_batch([{"id": 1}], good)["cache_hits"], 1)
            self.assertEqual(ParallelCachedRunner(db, cache_namespace="model-v2").run_batch([{"id": 1}], good)["executed"], 1)

    def test_postpilot_health(self):
        with tempfile.TemporaryDirectory() as tmp:
            runner = ParallelCachedRunner(Path(tmp) / "cache.sqlite")
            report = runner.run_batch([{"id": i} for i in range(20)], lambda r: {"output": "ok" if not r["id"] else None}, pilot_n=1)
            self.assertTrue(report["pilot_health"]["healthy"])
            self.assertEqual(report["status"], "FAILED_HEALTH")
            self.assertEqual(report["final_health"]["rates"]["empty_rate"], .95)
            with self.assertRaises(ValueError):
                runner.run_batch([], lambda r: {}, pilot_n=0)
            self.assertFalse(check_pilot_health([{"output": None}])["healthy"])
