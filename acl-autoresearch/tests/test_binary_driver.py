"""The optional TRL driver should remain testable with no training libraries installed."""
from collections import Counter
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

S = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(S))
from contract_lib import load_structured
import training_plan as tp
import trl_binary as driver


class Tokens:
    pad_token_id, eos_token_id, chat_template = 7, 8, "fixture"

    def encode(self, text, **kwargs):
        return list(map(ord, text))

    def decode(self, ids):
        return "".join(map(chr, ids))

    def apply_chat_template(self, rows, **kwargs):
        return self.encode(rows[0]["content"])


class BinaryDriverTest(unittest.TestCase):
    def test_bind_template_and_require_exact_coverage_budget(self):
        path = S.parent / "assets/trl-binary.example.yaml"
        raw = load_structured(path)
        with self.assertRaises(ValueError):
            tp.validate(raw)
        meta = dict(versions={"trl": "fixture"}, data_sha256="1"*64, base_revision="a"*64,
                    evaluator_sha256="2"*64, driver_sha256="2"*64)
        plan = tp.bind_inputs(raw, meta)
        cost = tp.validate(plan)
        self.assertEqual(cost["fits"], 9)
        for name in ("training_tokens", "optimizer_steps", "gpu_hours", "wall_seconds"):
            self.assertEqual(cost["upper_bounds"][name], plan["budget"]["max_" + name])
        with self.assertRaisesRegex(ValueError, "differs"):
            tp.bind_inputs(plan, dict(meta, data_sha256="9"*64))

    def test_paired_plan_blocks_population_switch_and_opposite_hypothesis(self):
        spec = load_structured(S.parent / "assets/trl-binary.example.yaml")
        meta = dict(versions={"trl": "fixture"}, data_sha256="1"*64, base_revision="a"*64,
                    evaluator_sha256="2"*64, driver_sha256="2"*64)
        plan = tp.bind_inputs(spec, meta)
        for change in (dict(primary_dataset="dev"), dict(comparator="permuted"),
                       dict(max_control_loss_pp=-2), dict(min_primary_gain_pp=True),
                       dict(margin_reason="TODO")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                tp.validate(dict(plan, mapping_study=dict(plan["mapping_study"], **change)))
        duplicate = copy.deepcopy(plan)
        design = duplicate["mapping_study"]["design"]
        design["rival_prediction"] = design["prediction"]
        with self.assertRaisesRegex(ValueError, "different observations"):
            tp.validate(duplicate)

    def test_pilot_input_clipping_can_create_leakage(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "data").mkdir()
            for role, text in zip(driver.SPLITS, ("abcdefg", "dev", "abcdefq")):
                path = driver.source_path(root, role)
                row = dict(id=role, source="fixture", group=role, text=text, dataset="toy", gold=0)
                path.write_text(json.dumps(row))
            cfg = dict(max_length=9, effective_batch=1, updates=1, mappings=["X", "Y"],
                       prompt="{mapping}{text}", gradient_accumulation=1, eval_batch=1, dev_probe=1,
                       overflow="reject")
            with self.assertRaisesRegex(ValueError, "exceeds limit"):
                driver.preflight(root, Tokens(), dict(recipe=cfg))
            cfg["overflow"] = "truncate_input"
            with self.assertRaisesRegex(ValueError, "shared across splits"):
                driver.preflight(root, Tokens(), dict(recipe=cfg))
            path.write_text(json.dumps(dict(row, text="different")))
            report = driver.preflight(root, Tokens(), dict(recipe=cfg))
            self.assertEqual(report["counts"]["train"]["clipped_prompts"], 2)
            self.assertNotIn("abcdef", json.dumps(report))

    def test_adapter_scaling_is_part_of_checkpoint(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "adapter_model.safetensors").write_bytes(b"same tensor")
            config = root / "adapter_config.json"
            config.write_text('{"lora_alpha":4}')
            old = driver.adapter_fingerprint(root)
            config.write_text('{"lora_alpha":16}')
            self.assertNotEqual(old, driver.adapter_fingerprint(root))

    def test_permutation_is_matched_within_strata(self):
        rows = [dict(source=str(i % 3), gold=i % 2) for i in range(120)]
        for seed in (42, 137, 2027):
            fixed, mixed, permuted = [driver.assign(rows, dict(mapping=mode, pairing=pairing), seed)
                for mode, pairing in (("direct", "original"), ("balanced", "original"), ("balanced", "permuted"))]
            self.assertTrue(all(x[0] == 0 for x in fixed))
            self.assertEqual(sum(x[0] for x in mixed), len(rows)//2)
            self.assertEqual([x[0] for x in mixed], [x[0] for x in permuted])
            self.assertNotEqual(mixed, permuted)
            def counts(values):
                return Counter((x["source"], order, y) for x, (order, y) in zip(rows, values))
            self.assertEqual(counts(mixed), counts(permuted))

    def test_split_checks_and_label_types(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "data").mkdir()
            for part in driver.SPLITS:
                path = driver.source_path(root, part)
                row = dict(id="i", source="toy", group=part, text=part, dataset="fixture", gold=0)
                path.write_text(json.dumps(row))
            self.assertEqual(driver.validate_inputs(root)["dev"], 1)
            for bad in (dict(gold=True), dict(text=" TRAIN  "), dict(group="dev"), dict(dataset="")):
                path.write_text(json.dumps(dict(row, **bad)))
                with self.assertRaises(ValueError):
                    driver.validate_inputs(root)
