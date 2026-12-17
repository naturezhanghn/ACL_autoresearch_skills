"""Exercise an actual idea transition, including disagreement and evidence drift."""
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from check_idea_report import check_idea_report, verify_idea_receipt
from literature_records import read_records, read_file
from run_state import stage_gate_checks


class IdeaEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "study"
        self.root.mkdir()
        self.report = yaml.safe_load((SKILL / "tests/fixtures/assets/idea-lab.example.yaml").read_text())
        self.year = datetime.now(timezone.utc).year
        for i, paper in enumerate(self.report["knowledge_matrix"]):
            paper["year"] = self.year - (i // 2)
        self.report["schema_version"] = "1.1"
        self.report["gaps"] = self.report["gaps"][:1]
        self.report["gaps"][0]["kind"] = "measurement"
        self.candidate = self.report["candidates"][0]
        self.candidate["based_on_gaps"] = ["G1"]
        self.experiment = self.candidate["minimal_experiment"]
        self.experiment.update(
            rival_explanation="The extra examples reveal the answer.",
            prediction="Only matched relevant examples close the gap.",
            rival_prediction="Any examples of the same length suffice.",
            held_fixed="Cases, example lengths and decoding",
            inconclusive_if="The external examples differ in difficulty.",
            decision_rule="Continue if removal reverses the effect and the negative control stays in bounds.",
        )
        self.folder = self.root / "logs/idea_lab"

    def cli(self, script, *args):
        return subprocess.run([sys.executable, "-B", str(SKILL / "scripts" / script), *args],
                              capture_output=True, text=True, cwd=self.root)

    def test_single_measured_gap(self):
        self.assertEqual(check_idea_report(self.report, 6)["verdict"], "PASS")
        for field in ("data", "baselines", "rival_explanation", "prediction", "rival_prediction",
                      "held_fixed", "inconclusive_if", "decision_rule"):
            with self.subTest(field=field):
                old = self.experiment.pop(field)
                self.assertEqual(check_idea_report(self.report, 6)["verdict"], "BLOCKED")
                self.experiment[field] = old
        self.experiment["prediction"] = self.experiment["rival_prediction"].lower()
        self.assertEqual(check_idea_report(self.report, 6)["verdict"], "BLOCKED")

    def test_repeated_publication_and_time(self):
        p = dict(paper_id="x", url="https://aclanthology.org/2024.acl-long.1/", year=2024, read_fulltext=True)
        for alias in [{"url": p["url"][:-1] + ".pdf?x=2"}, {"doi": "https://doi.org/10.18653/v1/2024.acl-long.1"},
                      {"paper_id": "2024.acl-long.1"}, {"paper_id": "X"}]:
            with self.subTest(alias=alias):
                total, recent, problems = read_records([p, dict(year=2025, read_fulltext=True, **alias)], year=2025)
                self.assertEqual((total, recent), (1, 1))
                self.assertIn("repeated", problems[0])
        f = self.root / "literature.jsonl"
        for year in (self.year + 1, False, None, "in press", 3.5):
            f.write_text(json.dumps(dict(p, year=year)) + "\n[]\ninvalid\n")
            total, recent, problems = read_file(f)
            self.assertEqual((total, recent, len(problems)), (0, 0, 3))
        self.report["knowledge_matrix"][0]["year"] = self.year - 2
        self.assertEqual(check_idea_report(self.report, 6)["verdict"], "BLOCKED")

    def test_invalid_selection_and_conflicting_reviews(self):
        tests = [
            lambda r: r.update(decision={}),
            lambda r: r.update(decision="PASS"),
            lambda r: r["gaps"][0].update(closest_read=["unread"]),
            lambda r: r["candidates"][0].update(decision_if_refuted=self.candidate["decision_if_supported"]),
            lambda r: r["novelty_reviews"].append(dict(idea_id="I1", status="blocked", reviewer_kind="human")),
            lambda r: r["novelty_reviews"][0].update(reviewer_kind=["human"]),
            lambda r: r["candidates"][0].update(idea_id={}),
            lambda r: r["candidates"][0]["agenda_warrant"].update(estimated_gpu_hours=float("inf")),
            lambda r: r["knowledge_matrix"][0].update(read_fulltext="true"),
            lambda r: r["gaps"][0].update(page_refs=[{}]),
        ]
        for modify in tests:
            row = copy.deepcopy(self.report)
            modify(row)
            self.assertEqual(check_idea_report(row, 6)["verdict"], "BLOCKED")

    def test_initialize_save_and_check(self):
        self.assertEqual(self.cli("init_idea_run.py", "--idea-dir", ".").returncode, 0)
        self.folder.mkdir()
        receipt = self.folder / "idea_gate.json"
        path = self.folder / "idea-lab.json"
        args = ["check_idea_report.py", "check", "--report", str(path), "--output", str(receipt)]
        path.write_text(json.dumps(self.report))
        receipt.write_text('{"verdict": "PASS"}')
        state = {"root": str(self.root)}
        self.assertTrue(stage_gate_checks(state, "idea_review"))
        self.assertNotEqual(self.cli(*args, "--min-fulltexts", "1").returncode, 0)
        result = self.cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(stage_gate_checks(state, "idea_review"), [])
        changed = json.loads(receipt.read_text())
        changed.update(selected_idea="other")
        with self.assertRaisesRegex(ValueError, "selected_idea"):
            verify_idea_receipt(self.root, changed)
        path.write_text(path.read_text() + "\n")
        self.assertIn("changed", " ".join(stage_gate_checks(state, "idea_review")))
        self.assertEqual(self.cli("init_idea_run.py", "--idea-dir", ".").returncode, 0)
        self.assertTrue((self.root / "logs/idea_policy.json").is_file())
