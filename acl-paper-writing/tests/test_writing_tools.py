"""Small regression fixtures for the writing-skill entry points."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_draft.py"


class WritingToolsTest(unittest.TestCase):
    def test_factual_prose_and_draft_markers_are_distinct(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "abstract.tex"
            def inspect(text, kind="short"):
                p.write_text(text, encoding="utf-8")
                return subprocess.run([sys.executable, str(SCRIPT), "--paper-type", kind, str(p)],
                                      text=True, capture_output=True)
            for text in ("We compare a placeholder token with an empty string.",
                         "The Placeholder method fails on inflected words.",
                         "Walking → walked is one test of entailment.",
                         "The treatment — a single extra label — had no effect.",
                         "The observed effect is zero. % TODO: internal comment"):
                self.assertEqual(inspect(text).returncode, 0, text)
            for text in ("[TODO: result]", r"\todo{insert baseline}", "[placeholder]",
                         "Our result is TBD.", "PLACEHOLDER", "[fixme]", "TODO → run experiments"):
                self.assertEqual(inspect(text).returncode, 1, text)
            # A short paper does not inherit the introduction or abstract length of an eight-page one.
            self.assertNotIn("abstract has", inspect("A focused result.").stdout)
            self.assertIn("abstract has", inspect("A focused result.", "long").stdout)

    def test_intake_and_style_metrics(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            form, brief = root / "intake.json", root / "brief.md"
            form.write_text(json.dumps({"meta": {"one_line": "Measure a gap."}, "required": {
                "task": "Classification", "failure": "Uncertain labels",
                "method": [{"name": "Audit", "mechanism": "group votes"}],
                "results": [{"benchmark": "Fixture", "metric": "rate", "ours": 0}]}}))
            cmd = [sys.executable, str(SCRIPT.with_name("intake_to_brief.py")), str(form), "--out", str(brief)]
            subprocess.run(cmd, check=True)
            self.assertIn("ours 0", brief.read_text())
            brief.unlink()
            form.write_text("{}")
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
            sample = root / "intro.tex"
            sample.write_text("We may improve. Clearly 2 cases differ.")
            summary = subprocess.check_output([sys.executable, str(SCRIPT.with_name("style_metrics.py")),
                                               "--json", str(sample)])
            stats = json.loads(summary)[str(sample)]
            self.assertEqual([stats[k] for k in ("sentences", "hedges", "boosters", "numbers")], [2, 1, 1, 1])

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
