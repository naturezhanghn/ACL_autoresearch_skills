"""Regression checks for revision of an existing section-based manuscript."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import check_arr_readiness as arr
import acl_orchestrator as router
from acl_orchestrator import PIPELINES, classify_goal
from contextlib import redirect_stdout
from io import StringIO
from review_feedback import review_history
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

        self.assertEqual(PIPELINES["idea-to-paper"], [
            "idea_review", "data_gate", "pilot", "experiment", "analysis", "figures",
            "writing", "paper_gate", "citation_audit", "independent_review", "arr_readiness",
        ])

    def test_full_readiness_uses_review_evidence_and_actual_citations(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "paper").mkdir()
            reviews = root / "reviews"
            reviews.mkdir()
            pdf = root / "paper/main.pdf"
            pdf.write_bytes(b"fixture")
            (pdf.parent / "main.tex").write_text(r"\cite{study}\bibliography{refs}")
            (pdf.parent / "refs.bib").write_text("@article{study, title={A study}}")
            (reviews / "arr_compliance.md").write_text("Verdict: PASS")
            (reviews / "responsible_nlp_checklist.md").write_text("Licenses checked.")
            audit = reviews / "citation_audit.csv"
            audit.write_text("key,title,authors,year,venue,claimed fact,source passage or page,support,url\n"
                             "study,A study,Author,2024,ACL,Task definition,p. 2,yes,https://example.org/study")
            for n in (1, 2):
                (reviews / f"mock_review_round_{n}.md").write_text(f"Round {n}: reviewed the revised task definition.")
                (reviews / f"mock_review_round_{n}.json").write_text(json.dumps({
                    "round": n, "verdict": "PASS", "assessment": "Checked the matched comparison.",
                    "pdf_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(), "findings": [],
                }))
            pages = ["body " * 300] * 7 + ["Limitations\n" + "scope " * 300, "References\n"]
            with patch.object(arr, "pdf_text", return_value=(9, pages, None)):
                def verdict(triage=None, expected=None):
                    return arr.check(root, pdf, "long", expected, 500, False, triage)["verdict"]
                self.assertEqual(verdict(), "READY_FOR_ARR_SUBMISSION")
                self.assertEqual(verdict(expected=7), "NEEDS_REVISION")
                (reviews / "mock_review_round_1.md").unlink()
                self.assertEqual(verdict(), "NEEDS_REVISION")
                for structured_round in reviews.glob("mock_review_round_*.json"):
                    structured_round.unlink()
                record = reviews / "triage.md"
                record.write_text("Concern 1 links to the revised definition and its audited source.")
                self.assertEqual(verdict(record), "READY_FOR_ARR_SUBMISSION")
                audit.write_text(audit.read_text().replace(",yes,", ",no,"))
                self.assertEqual(verdict(record), "NEEDS_REVISION")

    def test_review_reopens_method_and_requires_new_evidence_before_arr(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(StringIO()):
            root = Path(folder)
            state_path = root / "state.json"
            reviews = root / "reviews"
            reviews.mkdir()
            (root / "paper").mkdir()
            pdf = root / "paper/main.pdf"
            pdf.write_bytes(b"initial PDF fixture")
            issue = {"id": "M1", "issue": "Unmatched budget", "criterion": "Recompute at equal budget",
                     "target": "method", "status": "open"}

            def decision(number, verdict, findings):
                (reviews / f"mock_review_round_{number}.md").write_text("Reviewer compared budgets and uncertainty.")
                (reviews / f"mock_review_round_{number}.json").write_text(json.dumps({
                    "round": number, "verdict": verdict, "assessment": "Compared the run budgets.",
                    "pdf_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(), "findings": findings,
                }))

            def invoke(*args):
                with patch.object(sys, "argv", ["acl_orchestrator.py", *args]):
                    return router.main()

            def next_phase():
                return json.loads(state_path.read_text())["current_hop"]

            def record():
                return invoke("record", "--state", str(state_path), "--outcome", "progressed")

            self.assertEqual(invoke("init", "--state", str(state_path), "--idea-dir", str(root),
                                    "--goal", "turn the idea into a paper"), 0)
            for phase in PIPELINES["idea-to-paper"][:PIPELINES["idea-to-paper"].index("independent_review")]:
                self.assertEqual(next_phase(), phase)
                self.assertEqual(record(), 0)
            decision(1, "REVISE", [issue])
            self.assertEqual(record(), 0)
            for phase in ("pilot", "experiment", "analysis", "figures", "writing", "paper_gate", "citation_audit"):
                self.assertEqual(next_phase(), phase)
                self.assertEqual(record(), 0)
            self.assertEqual(next_phase(), "independent_review")
            pdf.write_bytes(b"updated PDF fixture")
            decision(2, "PASS", [])
            with self.assertRaisesRegex(ValueError, "unresolved"):
                review_history(root, pdf)
            (root / "rerun.csv").write_text("method,budget\\na,10\\nb,10")
            closed = dict(issue, status="resolved", evidence="rerun.csv")
            decision(2, "PASS", [closed])
            with self.assertRaisesRegex(ValueError, "verification run ID"):
                review_history(root, pdf)
            decision(2, "PASS", [dict(closed, run_id="matched-budget-rerun")])
            self.assertEqual(record(), 0)
            self.assertEqual(next_phase(), "arr_readiness")
            (root / "paper/main.tex").write_text(r"\cite{study}\bibliography{refs}")
            (root / "paper/refs.bib").write_text("@article{study, title={A study}}")
            (reviews / "citation_audit.csv").write_text(
                "key,title,authors,year,venue,claimed fact,source passage or page,support,url\n"
                "study,A study,Author,2024,ACL,Method definition,p. 2,yes,https://example.org/study")
            (reviews / "arr_compliance.md").write_text("Verdict: PASS")
            (reviews / "responsible_nlp_checklist.md").write_text("Licenses checked.")
            pages = ["body " * 300] * 7 + ["Limitations\n" + "scope " * 300, "References\n"]
            with patch.object(arr, "pdf_text", return_value=(9, pages, None)):
                with patch.object(sys, "argv", ["arr", "--root", str(root)]):
                    self.assertEqual(arr.main(), 0)
            self.assertEqual(record(), 0)
            self.assertEqual(router.next_hop(router.load_state(state_path)), "DONE")
            pdf.write_bytes(b"different PDF fixture")
            with self.assertRaisesRegex(ValueError, "current PDF"):
                review_history(root, pdf)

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
