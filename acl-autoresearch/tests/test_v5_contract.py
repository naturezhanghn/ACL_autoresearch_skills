"""V5 collection and cross-entry-point regression tests."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from pdf_layout import body_page_target, gate_value  # noqa: E402
from check_experiment_scale import inspect_spec  # noqa: E402


ROOT = Path(__file__).resolve().parents[2]


class V5ContractTest(unittest.TestCase):
    def test_central_gate_values_are_loaded(self) -> None:
        self.assertEqual(body_page_target("long"), 8)
        self.assertEqual(body_page_target("short"), 4)
        self.assertEqual(float(gate_value("review", "minimum_mean", 0)), 4.0)
        self.assertGreater(float(gate_value("scientific_scale", "max_truncation_rate_pct", 0)), 0)

    def test_scale_warns_by_default_and_strict_promotes(self) -> None:
        spec = {
            "paper_type": "long",
            "contribution_track": "method",
            "datasets": [{"name": "only-one", "split_total": 10, "evaluated_n": 2, "data_realism": "natural"}],
            "models": [{"name": "classical", "role": "evaluated", "family": "lexical"}],
            "baselines": [{"name": "sanity", "kind": "simple_sanity", "score": 1}],
        }
        advisory = inspect_spec(spec)
        self.assertEqual(advisory["verdict"], "WARN")
        self.assertTrue(advisory["warnings"])
        strict = inspect_spec(spec, strict=True)
        self.assertEqual(strict["verdict"], "BLOCKED")
        self.assertEqual(strict["warnings"], [])

    def test_collection_validator_ignores_review_and_generated_artifacts(self) -> None:
        result = subprocess.run(
            [sys.executable, "-B", str(ROOT / "tools" / "validate_collection.py")],
            capture_output=True,
            text=True, encoding="utf-8", errors="replace",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Validation passed", result.stdout)

    def test_audit_snapshot_uses_shared_pdf_layout(self) -> None:
        source = (ROOT / "acl-autoresearch" / "scripts" / "audit_snapshot.py").read_text(encoding="utf-8")
        self.assertIn("from pdf_layout import body_page_target, inspect_pdf as inspect_pdf_layout", source)
        self.assertIn("inspect_pdf_layout(pdf)", source)
        self.assertNotIn("subprocess.run", source)


if __name__ == "__main__":
    unittest.main()
