"""Regression fixtures for the refinement PDF entry points."""

from __future__ import annotations

import ast
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class PdfToolsTest(unittest.TestCase):
    def test_short_paper_entry_points_share_boundaries(self) -> None:
        try:
            import pymupdf
        except ImportError:
            self.skipTest("PyMuPDF is unavailable")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            paper = root / "paper"
            paper.mkdir()
            with pymupdf.open() as doc:
                for _ in range(4):
                    page = doc.new_page()
                    for x in (72, 310):
                        for row in range(30):
                            page.insert_text(
                                (x, 82 + 16 * row),
                                "Matched evaluation supports the reported result.",
                                fontsize=9,
                            )
                refs = doc.new_page()
                refs.insert_text((72, 75), "References", fontname="hebo")
                appendix = doc.new_page()
                appendix.insert_text((72, 75), "A   Prompt Templates", fontname="hebo")
                (paper / "main.pdf").write_bytes(doc.tobytes())

            smoke = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "check_paper_smoke.py"),
                    "--paper-dir",
                    str(paper),
                    "--paper-type",
                    "short",
                ],
                capture_output=True,
                text=True, encoding="utf-8", errors="replace",
            )
            self.assertEqual(smoke.returncode, 0, smoke.stdout + smoke.stderr)
            facts = ast.literal_eval(smoke.stdout)
            self.assertEqual(
                (facts["facts"]["body_pages"], facts["facts"]["references_start_page"], facts["facts"]["appendix_start_page"]),
                (4, 5, 6),
            )

            single = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "check_single_pdf.py"),
                    "--root",
                    str(root),
                    "--paper-type",
                    "short",
                ],
                capture_output=True,
                text=True, encoding="utf-8", errors="replace",
            )
            self.assertEqual(single.returncode, 0, single.stdout + single.stderr)
            self.assertIn("body pages before references: 4", single.stdout)
            self.assertIn("appendix start page: 6", single.stdout)


if __name__ == "__main__":
    unittest.main()
