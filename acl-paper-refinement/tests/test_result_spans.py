"""Regression checks for revision-time use of the actual compiled text layer."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[2]
CORE = BASE / "acl-autoresearch"
WRITER = BASE / "acl-paper-writing/scripts/build_result_brief.py"
CHECK = BASE / "acl-paper-refinement/scripts/check_rendered_results.py"


@unittest.skipUnless(CORE.is_dir() and WRITER.is_file(), "requires the sibling skills")
@unittest.skipUnless(importlib.util.find_spec("pymupdf") and importlib.util.find_spec("yaml"),
                     "PyMuPDF and PyYAML are needed for the generated PDF fixture")
class RenderedClaimTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.base = Path(tmp.name)
        project = cls.base / "template"
        demo = CORE / "assets/replay-demo"
        (project / "logs").mkdir(parents=True)
        for name in ("labels.jsonl", "predictions.jsonl"):
            shutil.copyfile(demo / name, project / name)
        matrix = Path("logs/experiment_matrix.yaml")
        shutil.copyfile(demo / "experiment_matrix.yaml", project / matrix)
        for script, args in (
                (CORE / "scripts/replay_results.py", ["--root", ".", "--spec", matrix, "--export", "results"]),
                (CORE / "scripts/check_scientific_scale.py",
                 ["audit-idea", "--idea-dir", ".", "--output", "logs/scientific_scale_gate.json"]),
                (WRITER, ["--root", ".", "--out", "logs/claim_map.json"])):
            p = subprocess.run([sys.executable, "-B", script, *args], cwd=project,
                               capture_output=True, text=True)
            if p.returncode:
                raise RuntimeError(p.stdout + p.stderr)

    def setUp(self):
        self.root = self.base / self._testMethodName
        shutil.copytree(self.base / "template", self.root)
        (self.root / "paper").mkdir()
        self.mapping = self.root / "logs/claim_map.json"
        self.data = json.loads(self.mapping.read_text(encoding="utf-8"))

    def make_pdf(self, refs=True, in_appendix=False):
        import pymupdf
        with pymupdf.open() as doc:
            main = doc.new_page()
            main.insert_text((48, 50), "Study")
            if refs:
                doc.new_page().insert_text((48, 50), "References", fontname="hebo")
                doc.new_page().insert_text((48, 50), "A  Details", fontname="hebo")
            page = doc[-1] if in_appendix else doc[0]
            for i, claim in enumerate(self.data["claims"]):
                space = page.insert_textbox((48, 100 + i*130, 520, 218 + i*130), claim["text"], fontsize=11)
                self.assertGreater(space, 0)
            (self.root / "paper/main.pdf").write_bytes(doc.tobytes())

    def run_check(self, code, *options):
        p = subprocess.run([sys.executable, "-B", CHECK, "--root", self.root, *options], cwd=self.root,
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return json.loads(p.stdout)

    def test_full_body_and_excerpt(self):
        self.make_pdf()
        observed = self.run_check(0)
        self.assertEqual(observed["values"], 24)
        self.assertEqual(len(observed["verified_result_sentences"]), 4)
        self.assertEqual(observed["page_scope"], "before_references")
        self.assertEqual(observed["claim_pages"]["R1"], [1])
        self.make_pdf(refs=False)
        self.assertIn("References", self.run_check(3)["error"])
        self.assertEqual(self.run_check(0, "--draft")["page_scope"], "excerpt")

    def test_appendix_does_not_replace_a_body_result(self):
        self.make_pdf(in_appendix=True)
        for extra in ([], ["--draft"]):
            self.assertIn("compiled body", self.run_check(3, *extra)["error"])

    def test_same_wrong_method_in_both_records(self):
        q = self.data["claims"][0]
        q["text"] = q["text"].replace("changed", "saved").replace("reference", "changed").replace("saved", "reference")
        self.make_pdf()
        self.assertIn("compiled body", self.run_check(3)["error"])
        self.mapping.write_text(json.dumps(self.data), encoding="utf-8")
        self.assertIn("result sentence", self.run_check(3)["error"])

    def test_unreadable_missing_and_external_targets(self):
        self.assertEqual(self.run_check(3)["status"], "BLOCKED")
        (self.root / "paper/main.pdf").write_bytes(b"corrupt")
        self.assertIn("text layer", self.run_check(3)["error"])
        self.assertIn("project-relative", self.run_check(3, "--pdf", self.mapping)["error"])

    def test_existing_paper_and_review_triage_keep_the_study(self):
        self.make_pdf()
        for opt in (["--existing-paper"], ["--review-triage", "reviews/triage.md"]):
            for receipt in (True, False):
                path = self.root / "logs/scientific_scale_gate.json"
                if not receipt:
                    path.rename(self.root / "backup.json")
                p = subprocess.run([sys.executable, "-B", CORE / "scripts/check_arr_readiness.py",
                                    "--root", self.root, "--paper-type", "short", *opt],
                                   capture_output=True, text=True)
                out = self.root / "logs/arr_readiness.json"
                self.assertTrue(out.is_file(), p.stderr)
                report = json.loads(out.read_text(encoding="utf-8"))
                out.unlink()
                self.assertEqual(report["verdict"], "NEEDS_REVISION")
                if receipt:
                    self.assertEqual(report["numeric_evidence"]["status"], "REPLAYED")
                else:
                    self.assertTrue(any("scientific handoff" in e for e in report["errors"]))
                    (self.root / "backup.json").rename(path)

    def test_changed_predictions_require_a_new_replay(self):
        self.make_pdf()
        with (self.root / "predictions.jsonl").open("a", encoding="utf-8") as f:
            f.write('{"id":"new-item"}\n')
        self.assertEqual(self.run_check(3)["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
