"""Regression checks for revision of an existing section-based manuscript."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import check_arr_readiness as arr
from acl_orchestrator import classify_goal
from manuscript import bibliography_files, manuscript_text


class ManuscriptHandoffTest(unittest.TestCase):
    def test_new_idea_and_existing_paper_enter_different_phases(self):
        self.assertEqual(classify_goal("turn the calibration idea into an ACL long paper"), "idea-to-paper")
        self.assertEqual(classify_goal("review an existing manuscript"), "paper-ready")
        self.assertEqual(classify_goal("narrow an existing draft"), "paper-ready")

    def test_bilingual_readme_invocations_start_the_full_pipeline(self):
        root = SCRIPTS.parents[1]
        for filename, start in (("README.md", "请安装并使用"), ("README.en.md", "Please install and use")):
            with self.subTest(filename=filename):
                lines = (root / filename).read_text().splitlines()
                prompt = next(line for line in lines if line.startswith(start))
                self.assertEqual(classify_goal(prompt), "idea-to-paper")

    def test_nested_sources_and_active_bibliography(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            main = root / "main.tex"
            main.write_text("%\\input{old}\n\\input{opening}\n\\bibliography{current,extra}")
            (root / "opening.tex").write_text("\\input{measurements}")
            (root / "measurements.tex").write_text("Observed decrease.")
            source = manuscript_text(main)
            self.assertIn("Observed decrease.", source)
            self.assertEqual(bibliography_files(main, source), [root / "current.bib", root / "extra.bib"])
            (root / "measurements.tex").write_text("\\input{opening}")
            with self.assertRaisesRegex(ValueError, "Circular"):
                manuscript_text(main)

    def test_partial_check_preserves_full_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "paper").mkdir()
            pdf = root / "paper/main.pdf"
            pdf.write_bytes(b"fixture")
            (root / "logs").mkdir()
            receipt = root / "logs/arr_readiness.json"
            receipt.write_text("previous full report")
            pages = ["body " * 300] * 7 + ["Limitations\n" + "scope " * 300, "References\n"]
            with patch.object(arr, "pdf_text", return_value=(9, pages, None)):
                with patch.object(sys, "argv", ["check", "--root", str(root), "--page-only"]):
                    self.assertEqual(arr.main(), 0)
            result = json.loads((root / "logs/page_check.json").read_text())
            self.assertEqual(result["verdict"], "PAGE_CHECK_PASSED")
            self.assertEqual(receipt.read_text(), "previous full report")

    def test_unresolved_compliance_item_blocks_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "review.md"
            for value in ("Verdict: PASS\nVerdict: BLOCKED", "- [ ] authors still to confirm\nVerdict: PASS"):
                report.write_text(value)
                self.assertFalse(arr.read_arr_report(report)[0])
            report.write_text("- [x] author confirmed\nVerdict: PASS")
            self.assertTrue(arr.read_arr_report(report)[0])
