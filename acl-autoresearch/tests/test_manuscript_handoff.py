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
import first_delivery
import check_arr_readiness as arr
import acl_orchestrator as router
from acl_orchestrator import PIPELINES, classify_goal
from contextlib import redirect_stdout
from io import StringIO
from review_feedback import review_history
from manuscript import bibliography_files, manuscript_text


class ManuscriptHandoffTest(unittest.TestCase):
    def add_scored_reports(self, root):
        """Create distinct offline test reports for the two mock rounds already on disk."""
        policy = dict(reviewers=5, minimum_mean=4.0, scale_max=5, require_sources=True)
        (root / "logs/review_policy.json").write_text(json.dumps(policy))
        reports = root / "reviews"
        for decision in reports.glob("mock_review_round_*.json"):
            data = json.loads(decision.read_text())
            data["panel"] = []
            for i, focus in enumerate(("validity", "sampling", "scope", "comparison", "derivation")):
                session = f"fixture-{data['round']}-{i}"
                path = reports / f"{session}.md"
                path.write_text(f"Synthetic test for {focus}. Round {data['round']}\nPDF: {data['pdf_sha256']}\nScore: 4/5\n")
                data["panel"].append(dict(reviewer=focus, source="model", model_family="fixture",
                                          session_id=session, score=4, report=path.name,
                                          report_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
            decision.write_text(json.dumps(data))

    def make_study(self, root):
        from check_scientific_scale import evaluate_matrix
        logs = root / "logs"
        logs.mkdir(exist_ok=True)
        matrix = {"paper_type": "long", "contribution_track": "formal",
                  "research_question": "Which budget optimizes the bound?", "scope": "Finite test instance",
                  "validity_criterion": "Exact enumeration matches the analytic bound.", "evidence": {}}
        for role, finding in (("statement", "At most two flips."), ("derivation", "Both terms are binary."),
                              ("verification", "Enumeration gives two.")):
            name = role + ".txt"
            (root / name).write_text(finding)
            matrix["evidence"][role] = {"path": name, "finding": finding}
        (logs / "experiment_matrix.json").write_text(json.dumps(matrix))
        (logs / "scientific_scale_gate.json").write_text(json.dumps(evaluate_matrix(matrix, verify_dir=root)))

    def test_scientific_handoff_rechecks_current_evidence(self):
        from scientific_handoff import current_study
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaises(ValueError):
                current_study(root)
            self.make_study(root)
            self.assertEqual(current_study(root, "long")["contribution_track"], "formal")
            with self.assertRaisesRegex(ValueError, "paper type"):
                current_study(root, "short")
            (root / "verification.txt").write_text("Observed counterexample")
            with self.assertRaisesRegex(ValueError, "stale receipt"):
                current_study(root)

    def editorial_record(self, root, pdf):
        record = first_delivery.snapshot(root, pdf)
        record.update(motivation="Identify the correct comparison.", page_eight_inspection="Both columns end with study limitations.")
        for unit in record["units"]:
            unit["rationale"] = "Defines the matched comparison underlying the question."
            if unit["kind"] == "table":
                unit["evidence"] = "paper/refs.bib"
            else:
                unit["sentence_notes"] = ["Specifies the scope of inference." for _ in unit["sentences"]]
        (root / first_delivery.RECORD).write_text(json.dumps(record))
        return record

    def test_panel_mean_binds_five_distinct_reports_to_reviewed_pdf(self):
        from review_feedback import panel_mean
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            policy = {"reviewers": 5, "minimum_mean": 4.0, "scale_max": 5}
            sha = hashlib.sha256(b"frozen PDF").hexdigest()
            decision = {"round": 1, "verdict": "PASS", "panel": [], "pdf_sha256": sha}
            for n in range(5):
                path = directory / f"reader-{n}.md"
                path.write_text(f"Review from {n} on {sha}\nScore: 4/5\n")
                decision["panel"].append({"reviewer": f"reader-{n}", "score": 4, "report": path.name,
                                          "report_sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
            self.assertEqual(panel_mean(policy, decision, directory), 4)
            path.write_text(f"Review on {sha}\nScore: 3.5/5\n")
            with self.assertRaisesRegex(ValueError, "changed"):
                panel_mean(policy, decision, directory)
            decision["panel"][-1].update(score=3.5, report_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            with self.assertRaisesRegex(ValueError, "3.9"):
                panel_mean(policy, decision, directory)
            decision["panel"][-1]["reviewer"] = "reader-0"
            with self.assertRaisesRegex(ValueError, "repeated"):
                panel_mean(policy, decision, directory)

    def test_new_idea_and_existing_paper_enter_different_phases(self):
        self.assertEqual(classify_goal("turn the calibration idea into an ACL long paper"), "idea-to-paper")
        self.assertEqual(classify_goal("review an existing manuscript"), "paper-ready")
        self.assertEqual(classify_goal("narrow an existing draft"), "paper-ready")
        self.assertEqual(classify_goal("研究方向是问答。先做小试，跑实验、图表，完成 ACL 稿件与复审。"), "idea-to-paper")
        self.assertEqual(classify_goal("只需核查现有论文的引用，不用完成稿件"), "citation-audit")
        self.assertEqual(classify_goal("研究问题还没定，只做小试，不写成论文"), "pilot")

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
            (pdf.parent / "main.tex").write_text(r"\begin{document}An inference \cite{study}.\bibliography{refs}\end{document}")
            (pdf.parent / "refs.bib").write_text("@article{study, title={A study}}")
            self.make_study(root)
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
            with patch.object(arr, "pdf_text", return_value=(9, pages, None)), patch.object(first_delivery, "occupied_depths", return_value=[.95, .96]):
                def verdict(triage=None, expected=None):
                    return arr.check(root, pdf, "long", expected, 500, False, triage)["verdict"]
                self.assertEqual(verdict(), "NEEDS_REVISION")
                self.editorial_record(root, pdf)
                self.assertEqual(verdict(), "NEEDS_REVISION")
                self.add_scored_reports(root)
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
            self.make_study(root)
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
            (root / "paper/main.tex").write_text(r"\begin{document}An inference \cite{study}.\bibliography{refs}\end{document}")
            (root / "paper/refs.bib").write_text("@article{study, title={A study}}")
            (reviews / "citation_audit.csv").write_text(
                "key,title,authors,year,venue,claimed fact,source passage or page,support,url\n"
                "study,A study,Author,2024,ACL,Method definition,p. 2,yes,https://example.org/study")
            (reviews / "arr_compliance.md").write_text("Verdict: PASS")
            (reviews / "responsible_nlp_checklist.md").write_text("Licenses checked.")
            pages = ["body " * 300] * 7 + ["Limitations\n" + "scope " * 300, "References\n"]
            with patch.object(arr, "pdf_text", return_value=(9, pages, None)), patch.object(first_delivery, "occupied_depths", return_value=[.95, .96]):
                self.editorial_record(root, pdf)
                self.add_scored_reports(root)
                with patch.object(sys, "argv", ["arr", "--root", str(root)]):
                    self.assertEqual(arr.main(), 0)
            self.assertEqual(record(), 0)
            self.assertEqual(router.next_hop(router.load_state(state_path)), "DONE")
            pdf.write_bytes(b"different PDF fixture")
            with self.assertRaisesRegex(ValueError, "current PDF"):
                review_history(root, pdf)

    def test_first_delivery_uses_rendered_columns_and_current_editorial_units(self):
        import fitz
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "paper").mkdir()
            (root / "reviews").mkdir()
            pdf = root / "paper/main.pdf"
            source = root / "paper/main.tex"
            source.write_text(r"\begin{document}\input{body}\end{document}")
            section = root / "paper/body.tex"
            section.write_text("One question. Two answers.\n\n" + r"\begin{table*}An example.\end{table*}")
            (root / "paper/refs.bib").write_text("Saved comparison.")
            def render(short_right):
                with fitz.open() as doc:
                    for n in range(9):
                        page = doc.new_page(width=595, height=842)
                        if n == 8:
                            page.insert_text((72, 90), "References")
                            continue
                        if n == 7:
                            page.insert_text((72, 88), "Limitations")
                        for x in (76, 316):
                            end = 300 if short_right and x == 316 and n == 7 else 766
                            for y in range(112, end, 14):
                                page.insert_text((x, y), "Recorded analysis with evidence.")
                    pdf.write_bytes(doc.tobytes())
            def errors():
                return arr.check(root, pdf, "long", None, 500, True, first_only=True)["errors"]
            render(True)
            self.editorial_record(root, pdf)
            self.assertIn("column depths", " ".join(errors()))
            render(False)
            self.assertIn("stale", " ".join(errors()))
            record = self.editorial_record(root, pdf)
            self.assertEqual(errors(), [])
            self.assertEqual([row["kind"] for row in record["units"]], ["passage", "table"])
            record["units"][0]["sentence_notes"].pop()
            ledger = root / first_delivery.RECORD
            ledger.write_text(json.dumps(record))
            self.assertIn("sentence", " ".join(errors()))
            record = self.editorial_record(root, pdf)
            record["units"][1]["evidence"] = "absent.csv"
            ledger.write_text(json.dumps(record))
            self.assertIn("table evidence", " ".join(errors()))
            self.editorial_record(root, pdf)
            section.write_text(section.read_text() + "\n\nA changed conclusion.")
            self.assertIn("stale", " ".join(errors()))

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
            with patch.object(arr, "pdf_text", return_value=(9, pages, None)), patch.object(first_delivery, "occupied_depths", return_value=[.95, .96]):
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
