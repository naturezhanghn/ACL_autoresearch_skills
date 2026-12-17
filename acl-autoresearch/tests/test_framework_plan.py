"""Offline tests. No external model, trainer, credentials or GPU required."""
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import provider_probe
from budget_guard import check_budget
from contract_lib import load_structured
from resource_probe import inventory
import training_plan as plans


class Resources(unittest.TestCase):
    def test_environment_only_probe_does_not_echo_endpoint_secrets_or_replies(self):
        client = dict(type="openai_compatible_chat", name="candidate", base_url_env="STUDY_URL",
                      api_key_env="STUDY_TOKEN", model_env="STUDY_MODEL", requires=["chat", "json"])
        env = dict(STUDY_URL="https://service.invalid/test", STUDY_TOKEN="private-marker", STUDY_MODEL="private-model")
        body = dict(model="private-model", choices=[{"message": {"content": '{"ok":true,"other":"private-note"}'}}],
                    usage=dict(total_tokens=10, extra="private-info"))
        with patch.dict(os.environ, env), patch.object(provider_probe, "post_json", return_value=body) as call:
            self.assertEqual(provider_probe.probe_provider(client, False)["verdict"], "PASS")
            call.assert_not_called()
            report = provider_probe.probe_provider(client, True)
            self.assertEqual(report["verdict"], "PASS")
            self.assertEqual(report["usage"], {"total_tokens": 10})
            self.assertNotIn("private", json.dumps(report))
            self.assertNotIn("service.invalid", json.dumps(report))
            call.side_effect = RuntimeError("private-debug")
            failure = provider_probe.probe_provider(client, True)
            self.assertNotIn("private", json.dumps(failure))
            self.assertEqual(failure["verdict"], "BLOCKED")
            call.reset_mock()
            for value in ("http://service.invalid", "https://user@service.invalid", "https://service.invalid/?a=b"):
                with patch.dict(os.environ, STUDY_URL=value):
                    self.assertEqual(provider_probe.probe_provider(client, True)["verdict"], "BLOCKED")
            call.assert_not_called()
            with self.assertRaises(ValueError):
                provider_probe.probe_provider(dict(client, model="ambiguous"), False)

    def test_offline_checkpoint_inventory_and_missing_shard(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, STUDY_CKPT=tmp):
            root = Path(tmp)
            (root / "config.json").write_text('{"model_type":"fixture","auto_map":{"code":"never import"}}')
            index = root / "model.safetensors.index.json"
            index.write_text('{"weight_map":{"a":"part.safetensors"}}')
            with self.assertRaisesRegex(ValueError, "shard"):
                inventory(["toy=STUDY_CKPT"], [])
            shard = root / "part.safetensors"
            shard.write_text("LFS pointer instead of weights")
            with self.assertRaisesRegex(ValueError, "header"):
                inventory(["toy=STUDY_CKPT"], [])
            shard.write_bytes((2).to_bytes(8, "little") + b"{}")
            result = inventory(["toy=STUDY_CKPT"], [])
            self.assertTrue(result["checkpoints"]["toy"]["custom_loader_declared"])
            self.assertNotIn(tmp, json.dumps(result))
            index.write_text('{"weight_map":{"a":"../part.safetensors"}}')
            with self.assertRaises(ValueError):
                inventory(["toy=STUDY_CKPT"], [])

    def test_reserve_next_job_uses_sum_and_peak(self):
        budget = dict(max_gpu_hours=1, max_peak_memory_mib=50, max_api_calls=0)
        used = dict(gpu_hours=.5, peak_memory_mib=32, api_calls=0)
        self.assertEqual(check_budget(budget, used)["verdict"], "PASS")
        self.assertEqual(check_budget(budget, used, reserve=used)["verdict"], "WARN")
        for field, value in (("gpu_hours", .6), ("peak_memory_mib", 51), ("api_calls", 1)):
            report = check_budget(budget, used, reserve=dict(used, **{field: value}))
            self.assertEqual(report["verdict"], "BLOCKED")
        for b in ({}, {"max_gp_hours": 1}, dict(budget, max_cost=100)):
            with self.assertRaises(ValueError):
                check_budget(b, used)
        with self.assertRaises(ValueError):
            check_budget(budget, used, reserve={})


class MatchedTraining(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.plan = load_structured(SCRIPTS.parent / "assets/training-plan.example.yaml")
        self.out = self.root / "snapshot.json"
        self.registered = plans.snapshot(self.plan, self.out)
        self.frozen = load_structured(self.out)
        fits = []
        for seed in self.plan["seeds"]:
            for arm, pairing in (("aligned", "original"), ("shuffled", "within_source_permutation")):
                fits.append(dict(arm=arm, seed=seed, updates=48, training_tokens=80000, wall_seconds=100,
                                 peak_memory_mib=14000, recipe=copy.deepcopy(self.plan["recipe"]),
                                 factors=dict(pairing=pairing), input_order_sha256=plans.digest(seed),
                                 initial_state_sha256=plans.digest(["model", seed]), checkpoint_sha256=plans.digest([seed, arm]),
                                 **self.trace(f"fit-{seed}-{arm}")))
        self.ledger = dict(plan_sha256=self.registered["plan_sha256"], data_sha256=self.plan["data_sha256"],
                           evaluator_sha256=self.plan["evaluator_sha256"], reference="frozen", fits=fits,
                           pilot=dict(healthy=True, reload_verified=True, updates=4, **self.trace("pilot")),
                           evaluation=dict(seeds=self.plan["seeds"], arms=["frozen", "aligned", "shuffled"],
                                           predictions_sha256=plans.digest("test outputs"), **self.trace("eval")),
                           overhead=dict(wall_seconds=300, gpu_hours=300/3600, peak_memory_mib=13000, api_calls=0))

    def trace(self, name):
        f = self.root / name
        f.write_text("synthetic trace " + name)
        return dict(trace=name, trace_sha256=plans.sha(f))

    def test_bounds_include_all_replicates_and_overhead(self):
        self.assertEqual(self.registered["fits"], 6)
        bounds = self.registered["upper_bounds"]
        self.assertEqual(bounds["gpu_hours"], 1.5)
        self.assertEqual(bounds["training_tokens"], 589824)
        with self.assertRaises(FileExistsError):
            plans.snapshot(self.plan, self.out)
        result = plans.audit(self.frozen, self.ledger, self.root)
        self.assertAlmostEqual(result["usage"]["gpu_hours"], .25)
        self.assertEqual(result["usage"]["optimizer_steps"], 288)

    def test_invalid_preflight(self):
        for change in (dict(seeds=[1, 1]), dict(ablations=[]), dict(reference="aligned"),
                       dict(ablations=[dict(self.plan["ablations"][0], value="original")]),
                       dict(budget=dict(self.plan["budget"], max_training_tokens=589823)),
                       dict(recipe=dict(self.plan["recipe"], gpus=2))):
            with self.assertRaises(ValueError):
                plans.validate(dict(self.plan, **change))

    def test_stale_snapshot_or_changed_input_fails(self):
        for change in (dict(seeds=[1]), dict(reference="unplanned")):
            bad = dict(self.frozen, plan=dict(self.plan, **change))
            with self.assertRaisesRegex(ValueError, "plan changed"):
                plans.audit(bad, self.ledger, self.root)
        for key in ("data_sha256", "plan_sha256", "evaluator_sha256"):
            with self.assertRaises(ValueError):
                plans.audit(self.frozen, dict(self.ledger, **{key: "f"*64}), self.root)
        (self.root / "eval").write_text("altered")
        with self.assertRaisesRegex(ValueError, "trace"):
            plans.audit(self.frozen, self.ledger, self.root)

    def test_missing_comparisons_and_unmatched_fits(self):
        for key, value in (("arm", "extra"), ("seed", 0), ("updates", 47), ("wall_seconds", 610),
                           ("initial_state_sha256", "1"*64), ("input_order_sha256", "2"*64),
                           ("recipe", {}), ("factors", {}), ("training_tokens", 98305),
                           ("trace", "../data"), ("peak_memory_mib", 65536)):
            bad = copy.deepcopy(self.ledger)
            bad["fits"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                plans.audit(self.frozen, bad, self.root)
        for change in (dict(fits=self.ledger["fits"][:-1]),
                       dict(pilot=dict(self.ledger["pilot"], reload_verified=False)),
                       dict(evaluation=dict(self.ledger["evaluation"], seeds=[42])),
                       dict(overhead=dict(self.ledger["overhead"], api_calls=1))):
            with self.assertRaises(ValueError):
                plans.audit(self.frozen, dict(self.ledger, **change), self.root)
