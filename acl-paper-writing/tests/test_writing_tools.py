"""Small regression fixtures for the writing-skill entry points."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_draft.py"


class WritingToolsTest(unittest.TestCase):
    def test_monolithic_and_split_file_checks_agree(self) -> None:
        text = r"""\begin{document}
\begin{abstract}This analysis does not establish the claimed effect.\end{abstract}
\section{Introduction}We study the problem briefly.\section{Method}Body text.
\end{document}
"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            main = root / "main.tex"
            intro = root / "intro.tex"
            main.write_text(text, encoding="utf-8")
            intro.write_text(text, encoding="utf-8")
            outputs = []
            for path in (main, intro):
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), str(path)],
                    capture_output=True,
                    text=True, encoding="utf-8", errors="replace",
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("qualification in the abstract", result.stdout)
                self.assertIn("introduction has", result.stdout)
                outputs.append(result.stdout.replace(str(path), "<tex>"))
            self.assertEqual(outputs[0], outputs[1])


if __name__ == "__main__":
    unittest.main()
