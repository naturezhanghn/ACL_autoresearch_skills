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

    def test_nonempirical_preflight_and_verified_handoff(self):
        import tempfile
        from check_scientific_scale import evaluate_matrix
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for track, roles in [("formal", ("statement", "derivation", "verification")),
                                 ("qualitative", ("sampling", "observations", "analysis"))]:
                evidence = {}
                for role in roles:
                    (root / role).write_text("bounded test material")
                    evidence[role] = {"path": role, "finding": "fixture finding"}
                spec = dict(paper_type="long", contribution_track=track, research_question="Question?",
                            scope="fixture", validity_criterion="agreement", evidence=evidence)
                self.assertEqual(inspect_spec(spec, strict=True)["verdict"], "DECLARED_ONLY")
                self.assertEqual(evaluate_matrix(spec, verify_dir=root)["verdict"], "PASS")
                del evidence[roles[0]]
                self.assertEqual(inspect_spec(spec)["verdict"], "BLOCKED")
            self.assertEqual(inspect_spec({"paper_type": "long", "contribution_track": "method"})["verdict"], "BLOCKED")

    def test_page_configuration_and_individual_install(self):
        import tempfile
        import pdf_layout
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(pdf_layout, "__file__", str(root / "skill/scripts/pdf_layout.py")):
                self.assertEqual(body_page_target("long"), 8)
                config = root / "gates.yaml"
                config.write_text("body_pages: {long: 7}")
                self.assertEqual(body_page_target("long"), 7)
                config.write_text("body_pages: [")
                with self.assertRaisesRegex(ValueError, "Invalid configuration"):
                    body_page_target("long")
                config.unlink()
                (root / "SKILLS.yaml").touch()
                with self.assertRaisesRegex(ValueError, "Missing collection"):
                    body_page_target("long")

    def test_collection_validator_passes_with_generated_caches(self) -> None:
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
