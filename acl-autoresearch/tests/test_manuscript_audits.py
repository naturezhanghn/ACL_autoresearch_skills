"""Independent portable fixtures for the paper checkers, with actual multi-page PDFs."""
import ast
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TREE = Path(__file__).resolve().parents[2]
CORE = TREE / "acl-autoresearch/scripts"
WRITE = TREE / "acl-paper-writing/scripts"
REFINE = TREE / "acl-paper-refinement/scripts"
sys.path.insert(0, str(CORE))
import check_appendix
import check_arr_readiness as arr
from pdf_layout import inspect_pdf

def run(script, *args):
    return subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


class ManuscriptAuditsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.paper = self.root / "paper"
        self.paper.mkdir()
        self.tex = self.paper / "main.tex"
        self.pdf = self.paper / "main.pdf"
        self.reviews = self.root / "reviews"
        self.reviews.mkdir()

    def make_pdf(self, right_lines=30, figure=False):
        # Load the optional rendering backend when rendering this fixture.
        try:
            import pymupdf as fitz
        except ImportError:
            import fitz
        with fitz.open() as doc:
            for n in range(4):
                page = doc.new_page()
                if n == 3:
                    page.insert_text((72, 58), "Limitations", fontname="hebo")
                for x in (72, 310):
                    count = right_lines if n == 3 and x == 310 else 30
                    for j in range(count):
                        page.insert_text((x, 82 + 16 * j), "Matched evaluation supports the reported result.", fontsize=9)
                if figure and n == 3:
                    page.draw_rect(fitz.Rect(315, 145, 520, 370), fill=(.7, .7, .7))
            page = doc.new_page()
            page.insert_text((72, 75), "References", fontname="hebo")
            page.insert_text((72, 96), "A reader-context diagnostic for retrieval.")
            page = doc.new_page()
            page.insert_text((72, 75), "A Novel Approach to Language Modeling")
            page.insert_text((72, 98), "Proceedings of ACL, 2025.")
            page = doc.new_page()
            page.insert_text((72, 70), "202")
            page.insert_text((72, 100), "A   Prompt Templates", fontname="hebo", fontsize=14)
            self.pdf.write_bytes(doc.tobytes())

    def test_all_boundary_consumers_use_one_measurement(self):
        self.make_pdf()
        layout = inspect_pdf(self.pdf)
        self.assertEqual((layout["limitations_page"], layout["references_page"], layout["appendix_start_page"]), (4, 5, 7))
        self.assertFalse(layout["last_body_page_sparse_trailing_column"])
        self.assertEqual(check_appendix.compiled_appendix_pages(self.pdf), (1, None))
        smoke = run(REFINE / "check_paper_smoke.py", "--paper-dir", self.paper, "--expected-body-pages", 4, "--strict")
        self.assertEqual(smoke.returncode, 0, smoke)
        self.assertEqual(ast.literal_eval(smoke.stdout)["facts"]["appendix_start_page"], 7)
        single = run(REFINE / "check_single_pdf.py", "--root", self.root, "--expected-body-pages", 4)
        self.assertEqual(single.returncode, 0, single)
        self.assertIn("appendix start page: 7", single.stdout)
        page = run(CORE / "check_arr_readiness.py", "--root", self.root, "--paper-type", "short", "--page-only")
        self.assertEqual(page.returncode, 0, page)
        data = json.loads(page.stdout)
        self.assertEqual((data["verdict"], data["appendix_start_page"]), ("PAGE_CHECK_PASSED", 7))
        self.assertEqual(data["submission_readiness"], "NOT_ASSESSED")
        quality = run(CORE / "check_acl_quality.py", "--idea-dir", self.root, "--body-pages", 4, "--output", self.root / "quality.json")
        self.assertEqual(quality.returncode, 3, quality)  # no research evidence provided
        self.assertEqual(json.loads(quality.stdout)["pdf"]["appendix_start_page"], 7)

    def test_shared_heading_page_respects_two_column_reading_order(self):
        import pymupdf as fitz
        for reversed_order in (False, True):
            with self.subTest(reversed_order=reversed_order):
                self.make_pdf()
                with fitz.open(self.pdf) as doc:
                    doc[3].add_redact_annot(fitz.Rect(65, 37, 170, 65))
                    doc[3].apply_redactions()
                    doc[4].add_redact_annot(fitz.Rect(65, 50, 200, 80))
                    doc[4].apply_redactions()
                    page = doc[4]
                    # PDF object insertion order deliberately differs from reading order.
                    left, right = ((310, 80), (72, 400)) if reversed_order else ((72, 400), (310, 80))
                    page.insert_text(right, "References", fontname="hebo")
                    page.insert_text(left, "Limitations", fontname="hebo")
                    revised = doc.tobytes()
                self.pdf.write_bytes(revised)
                layout = inspect_pdf(self.pdf)
                self.assertEqual((layout["limitations_page"], layout["references_page"]), (5, 5))
                self.assertEqual(layout["limitations_before_references"], not reversed_order)
                page_check = arr.check(self.root, self.pdf, "short", None, 500, True)
                self.assertEqual(page_check["verdict"], "PAGE_CHECK_FAILED" if reversed_order else "PAGE_CHECK_PASSED")
                smoke = run(REFINE / "check_paper_smoke.py", "--paper-dir", self.paper, "--expected-body-pages", 4, "--strict")
                self.assertEqual(smoke.returncode, 1 if reversed_order else 0)

    def test_sparse_column_and_full_height_figure(self):
        for lines, figure, expected in [(3, False, True), (0, False, True), (30, False, False), (2, True, False)]:
            with self.subTest(right=lines, figure=figure):
                self.make_pdf(lines, figure)
                self.assertEqual(inspect_pdf(self.pdf)["last_body_page_sparse_trailing_column"], expected)

    def test_unreadable_and_backend_without_geometry(self):
        self.pdf.write_bytes(b"damaged document")
        self.assertEqual(inspect_pdf(self.pdf)["status"], "UNREADABLE")
        self.make_pdf()
        if shutil.which("pdftotext") and shutil.which("pdfinfo"):
            with patch.dict(sys.modules, {"pypdf": None, "pymupdf": None, "fitz": None}):
                layout = inspect_pdf(self.pdf)
                self.assertEqual(layout["backend"], "poppler")
                self.assertEqual(layout["references_page"], 5)
                self.assertIsNone(layout["last_body_page_sparse_trailing_column"])
                if shutil.which("pdftohtml"):
                    self.assertEqual(layout["appendix_start_page"], 7)
        try:
            import pypdf
        except ImportError:
            return
        with patch.dict(sys.modules, {"pymupdf": None, "fitz": None}):
            layout = inspect_pdf(self.pdf)
            self.assertEqual(layout["backend"], "pypdf")
            self.assertEqual((layout["references_page"], layout["appendix_start_page"]), (5, 7))

    def test_ready_pending_blocked_and_missing_human_reports(self):
        self.make_pdf()
        self.tex.write_text(r"\begin{document}We cite \cite{study}.\bibliography{sources}\end{document}")
        (self.paper / "sources.bib").write_text("@article{study, title={A study}}")
        (self.reviews / "responsible_nlp_checklist.md").write_text("Licenses checked.")
        (self.reviews / "triage.md").write_text("Resolved sampling concern against revised table.")
        (self.reviews / "citation_audit.csv").write_text(
            "key,title,authors,year,venue,claimed fact,source passage or page,support,url\n"
            "study,A study,Author,2025,ACL,Task definition,p. 2,yes,https://example.org/study\n")
        report = self.reviews / "arr_compliance.md"
        human = "## Human-Only Pre-Upload Declarations (ARR Portal)\n- [ ] Verify profiles\n"
        technical = "Technical Verdict: PASS\n"
        report.write_text(technical + "Submission Verdict: PASS")
        def full_check():
            return arr.check(self.root, self.pdf, "short", None, 500, False, Path("reviews/triage.md"))
        missing = full_check()
        self.assertEqual((missing["verdict"], missing["appendix_check"]["verdict"]), ("NEEDS_REVISION", "BLOCKED"))
        import pymupdf
        original = self.pdf.read_bytes()
        with pymupdf.open(self.pdf) as doc:
            doc.delete_page(-1)
            self.pdf.write_bytes(doc.tobytes())
        without = full_check()
        self.assertEqual((without["verdict"], without["appendix_check"]["verdict"]),
                         ("READY_FOR_ARR_SUBMISSION", "NOT_APPLICABLE"))
        self.pdf.write_bytes(original)
        logs = self.root / "logs"
        logs.mkdir(exist_ok=True)
        appendix = logs / "appendix_map.json"
        appendix.write_text(json.dumps({"body_claims": ["C1"], "sections": [{
            "id": "A", "title": "Prompt Templates", "body_ref": "Method", "pages": 1, "kind": "prompts",
            "supports": ["C1"], "artifacts": ["paper/main.tex"]}]}))
        self.assertEqual(full_check()["appendix_check"]["verdict"], "PASS")
        claims = logs / "claim_map.yaml"
        claims.write_text("claims: [{id: other, type: headline}]")
        self.assertEqual(full_check()["appendix_check"]["verdict"], "BLOCKED")
        claims.write_text("claims: [{id: C1, type: headline}]")
        self.assertIn("claim_map_sha256", full_check()["appendix_check"])

        for content, verdict, code in [
            (technical + "Submission Verdict: PASS", "READY_FOR_ARR_SUBMISSION", 0),
            (human + technical + "Submission Verdict: PENDING_HUMAN_DECLARATIONS", "READY_PENDING_HUMAN_DECLARATIONS", 0),
            (technical + "Submission Verdict: BLOCKED", "NEEDS_REVISION", 3),
            (technical + "Submission Verdict: UNKNOWN", "NEEDS_REVISION", 3),
            (technical + "Submission Verdict: PASS\nSubmission Verdict: BLOCKED", "NEEDS_REVISION", 3),
            (technical, "NEEDS_REVISION", 3),
            (human + technical + "Submission Verdict: PASS", "NEEDS_REVISION", 3),
            ("## Anonymity\n- [ ] Inspect\n" + technical + "Submission Verdict: PENDING_HUMAN_DECLARATIONS", "NEEDS_REVISION", 3),
        ]:
            with self.subTest(content=content):
                report.write_text(content)
                result = run(CORE / "check_arr_readiness.py", "--root", self.root, "--paper-type", "short",
                             "--review-triage", "reviews/triage.md")
                self.assertEqual(result.returncode, code, result)
                self.assertEqual(json.loads(result.stdout)["verdict"], verdict)

    def test_recursive_prose_graphics_and_comment_control(self):
        (self.paper / "parts").mkdir()
        (self.paper / "plots").mkdir()
        self.tex.write_text(r"""\input{preamble}
\graphicspath{{plots/}}
\begin{document}\input{parts/outer}
\end{document}""")
        (self.paper / "preamble.tex").write_text("% Optional settings")
        (self.paper / "parts/outer.tex").write_text(r"\input {parts/body}")
        body = self.paper / "parts/body.tex"
        body.write_text(r"""% \input{not-active}
\begin{abstract}This does not establish a causal effect.\end{abstract}
\section[Intro]{Introduction}This does not isolate the effect.
\section{Measurements}See \Cref{f,t}.
\begin{figure}\includegraphics{calibration.v2}\caption{Calibration}\label{f}\end{figure}
\begin{table}A comparison.\caption{Performance}\label{t}\end{table}
% \includegraphics{commented}
""")
        self.make_pdf()
        shutil.copy(self.pdf, self.paper / "plots/calibration.v2.pdf")
        figures = run(WRITE / "check_figures.py", self.tex)
        self.assertEqual(figures.returncode, 0, figures)
        self.assertNotIn("WARN", figures.stdout)
        prose = run(WRITE / "check_draft.py", self.tex)
        self.assertIn("qualification in the abstract", prose.stdout)
        self.assertIn("qualification in the introduction", prose.stdout)
        self.assertNotIn("template", prose.stdout)
        body.write_text(body.read_text() + r"\includegraphics{missing}")
        self.assertIn("missing graphic: missing", run(WRITE / "check_figures.py", self.tex).stdout)
        for source in (r"\input{missing}", r"\input{main}"):
            body.write_text(source)
            for check in [WRITE / "check_figures.py", WRITE / "check_draft.py", REFINE / "check_paper_coherence.py"]:
                self.assertNotEqual(run(check, self.tex).returncode, 0, (source, check.name))

    def test_coherence_empty_data_rows_and_scope(self):
        self.tex.write_text(r"""\begin{document}
\section{Scope}See \Cref{app:a,app:b}.
\begin{tabular}{lc}\toprule Method & Value \\ \midrule Baseline & 0 \\ \bottomrule\end{tabular}
\appendix
\section{Audit}\label{app:a}We verified the sample.
\section{Results}\label{app:b}We report additional results.
\end{document}""")
        result = run(REFINE / "check_paper_coherence.py", self.tex)
        self.assertEqual(result.returncode, 0, result)
        self.assertEqual(json.loads(result.stdout)["warnings"], [])
        self.tex.write_text(self.tex.read_text().replace("Baseline & 0", "Baseline & --")
                           .replace("We report additional results.", r"\subsection{Missing}"))
        result = run(REFINE / "check_paper_coherence.py", self.tex)
        self.assertEqual(result.returncode, 3, result)
        self.assertIn("blank or placeholder", result.stdout)
        self.assertIn("empty subsection", result.stdout)

    def test_installed_skill_helpers_match(self):
        self.assertEqual((CORE / "pdf_layout.py").read_bytes(), (REFINE / "pdf_layout.py").read_bytes())
        for directory in (WRITE, REFINE):
            self.assertEqual((CORE / "manuscript.py").read_bytes(), (directory / "manuscript.py").read_bytes())


if __name__ == "__main__":
    unittest.main()
