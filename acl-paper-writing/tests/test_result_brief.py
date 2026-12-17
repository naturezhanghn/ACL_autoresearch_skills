"""Drafting must preserve the absolute effect and interval, even for a failed hypothesis."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
CORE = SKILL.parent / "acl-autoresearch"
sys.path.insert(0, str(SKILL / "scripts"))
from build_result_brief import build, format_pair

if CORE.is_dir():
    sys.path.insert(0, str(CORE / "scripts"))
    from check_claim_map import check_claim_map
    from check_scientific_scale import evaluate_matrix, load_structured
    from replay_results import raw_scores
    from scientific_handoff import delivery_numbers, current_study


@unittest.skipUnless(CORE.is_dir(), "whole collection needed for replayed results")
class ResultBriefTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "logs").mkdir()
        (self.root / "results").mkdir()

    def save(self, path, value):
        (self.root / path).write_text(json.dumps(value) + "\n")

    def test_signed_rates_in_both_languages(self):
        report = dict(method="candidate", comparator="original", run_id="illustration", metric="accuracy",
                      split="test", unit="fraction", scores_path="a.json", intervals_path="b.json")
        values = dict(report, scores=dict(candidate=.8125, original=.8000), deltas=dict(original=.0125))
        self.save("a.json", values)
        self.save("b.json", dict(report, confidence=.95, intervals=dict(sample=[-.001, .026])))
        pair = dict(low=-.001, high=.026, estimate=.0125, n_units=80, n_clusters=80)
        for lang, expected in [("en", "+1.25 pp"), ("zh", "+1.25 个百分点")]:
            claim = format_pair(self.root, report, values, "sample", None, "original", pair, lang, 2)
            self.assertIn(expected, claim["text"])
            self.assertIn("81.25%", claim["text"])
            self.assertTrue(claim["includes_zero"])
            claim["id"] = "A"
            self.assertEqual(check_claim_map({"claims": [claim]}, self.root, True)["verdict"], "PASS")
            claim["text"] = claim["text"].replace(expected, "+1.25%")
            self.assertEqual(check_claim_map({"claims": [claim]}, self.root, True)["verdict"], "BLOCKED")

    def fixture(self):
        fixture = CORE / "assets/replay-demo"
        for f in ("labels.jsonl", "predictions.jsonl"):
            shutil.copyfile(fixture / f, self.root / f)
        matrix = load_structured(fixture / "experiment_matrix.yaml")
        self.save("logs/experiment_matrix.json", matrix)
        for name, doc in raw_scores(self.root, matrix, matrix["result_replay"]).items():
            self.save("results/" + name + ".json", doc)
        self.save("logs/scientific_scale_gate.json", evaluate_matrix(matrix, verify_dir=self.root))
        return current_study(self.root)

    def test_can_check_whole_handoff(self):
        self.fixture()
        result = build(self.root)
        self.assertEqual(len(result["claims"]), 4)
        self.save("logs/claim_map.json", result)
        passage = "\n".join(q["text"] for q in result["claims"])
        self.assertIn("-75.00 pp", passage)
        current = current_study(self.root)
        self.assertEqual(len(delivery_numbers(self.root, current, [passage])["checked_numbers"]), 24)
        with self.assertRaisesRegex(ValueError, "missing from the compiled"):
            delivery_numbers(self.root, current, [passage.replace("-75.00", "+75.00")])
        self.save("logs/experiment_matrix.yml", load_structured(self.root / "logs/experiment_matrix.json"))
        with self.assertRaisesRegex(ValueError, "one active"):
            build(self.root)
        (self.root / "logs/experiment_matrix.yml").unlink()
        self.save("labels.jsonl", {})
        with self.assertRaises(ValueError):
            build(self.root)

    def handoff(self, study, data):
        self.save("logs/claim_map.json", data)
        return delivery_numbers(self.root, study, ["\n".join(q["text"] for q in data["claims"])])

    def test_names_metric_direction_and_condition_survive_joint_edits(self):
        study = self.fixture()
        for lang, metric, direction in (("en", "accuracy", "minus"), ("zh", "准确率", "减去")):
            original = build(self.root, language=lang)
            self.assertEqual(self.handoff(study, original)["verified_result_sentences"], ["R1", "R2", "R3", "R4"])
            for source, replacement in (("fixture", "other"), ("focal", "control"), (metric, "recall"),
                                        (direction, "plus"), ("changed", "reference")):
                with self.subTest(lang=lang, source=source):
                    bad = copy.deepcopy(original)
                    first = bad["claims"][0]
                    self.assertIn(source, first["text"])
                    first["text"] = first["text"].replace(source, replacement)
                    with self.assertRaisesRegex(ValueError, "result sentence"):
                        self.handoff(study, bad)

    def test_interval_flag_population_and_snapshot(self):
        study = self.fixture()
        original = build(self.root)
        for key, value in [("scope", "wrong population"), ("includes_zero", True)]:
            bad = copy.deepcopy(original)
            bad["claims"][0][key] = value
            with self.assertRaisesRegex(ValueError, "result sentence"):
                self.handoff(study, bad)
        for key, value in [("inputs", {}), ("matrix_sha256", "1" * 64), ("registered_decision", {"meets_criterion": True})]:
            with self.assertRaises(ValueError):
                self.handoff(study, dict(original, **{key: value}))

    def test_structured_span_cannot_mix_type_or_sources(self):
        self.fixture()
        original = build(self.root)
        for op in ("remove", "empty", "field", "path", "swap", "other"):
            bad = copy.deepcopy(original)
            claim = bad["claims"][0]
            ev = claim["evidence"]
            if op == "remove":
                claim.pop("result_sentence")
            elif op == "empty":
                claim["result_sentence"] = None
            elif op == "field":
                ev.pop()
            elif op == "path":
                shutil.copyfile(self.root / ev[0]["path"], self.root / "clone.json")
                ev[1]["path"] = "clone.json"
            elif op == "swap":
                ev[0], ev[1] = ev[1], ev[0]
            elif op == "other":
                ev[-1]["condition"] = "control"
            with self.subTest(op=op):
                self.assertEqual(check_claim_map(bad, self.root, True)["verdict"], "BLOCKED")

    def test_custom_text_is_identified_for_semantic_review(self):
        study = self.fixture()
        result = build(self.root)
        custom = {"claims": result["claims"]}
        for claim in custom["claims"]:
            claim.pop("result_sentence")
            claim["text"] = claim["text"].replace("The difference", "The observed change")
        report = self.handoff(study, custom)
        self.assertEqual(report["manual_semantic_review"], ["R1", "R2", "R3", "R4"])
        self.assertFalse(report["verified_result_sentences"])

    def test_noninteger_confidence_and_decimal_model_names(self):
        report = dict(method="system 3.5", comparator="other 2.7", run_id="fine", metric="accuracy",
                      split="test", unit="fraction", scores_path="a.json", intervals_path="b.json")
        values = dict(report, scores={"system 3.5": .801, "other 2.7": .8}, deltas={"other 2.7": .001})
        self.save("a.json", values)
        self.save("b.json", dict(report, confidence=.955, intervals=dict(sample=[-.001, .026])))
        pair = dict(low=-.001, high=.026, estimate=.001, n_units=80, n_clusters=80)
        claim = dict(id="A", **format_pair(self.root, report, values, "sample", None, "other 2.7", pair, "en", 2))
        self.assertIn("95.5% CI", claim["text"])
        report = check_claim_map({"claims": [claim]}, self.root, True)
        self.assertEqual(report["verified_result_sentences"], ["A"])
        self.assertEqual(len(report["checked_numbers"]), 6)
        self.assertEqual(report["verdict"], "PASS")

    def test_wrong_denominator_or_no_snapshot(self):
        with self.assertRaises(ValueError):
            build(self.root)
        report = dict(method="candidate", metric="accuracy", unit="percent")
        with self.assertRaisesRegex(ValueError, "pooled"):
            format_pair(self.root, report, {"deltas": {"b": 1.1}}, "d", None, "b", {"estimate": 1.3}, "en", 2)


if __name__ == "__main__":
    unittest.main()
