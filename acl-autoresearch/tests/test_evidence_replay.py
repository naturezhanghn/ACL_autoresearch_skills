"""Falsification, recovery and provenance tests. All examples are software fixtures."""
import copy
import importlib.util
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from check_claim_map import check_claim_map
from check_scientific_scale import evaluate_matrix, digest
from contract_lib import ContractError, load_structured, normalize_contract
from metric_loop import frozen_config, target_status
from replay_results import raw_scores, verify_replay
from review_feedback import panel_mean
from scientific_handoff import current_study, delivery_numbers


class Files(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "logs").mkdir()
        (self.root / "reviews").mkdir()

    def save(self, path, data):
        file = self.root / path
        raw = "".join(json.dumps(x) + "\n" for x in data) if path.endswith("jsonl") else json.dumps(data)
        file.write_text(raw, encoding="utf-8")
        return digest(file)

    def cli(self, script, *args):
        return subprocess.run([sys.executable, "-B", str(SCRIPTS / script), *args], cwd=self.root,
                              capture_output=True, text=True, encoding="utf-8")


class ShippedExample(Files):
    def test_offline_demo_and_compiled_text_binding(self):
        assets = SCRIPTS.parent / "assets"
        demo = assets / "replay-demo"
        for item in demo.glob("*.jsonl"):
            shutil.copyfile(item, self.root / item.name)
        matrix = "logs/experiment_matrix.yaml"
        claims = "logs/claim_map.yaml"
        shutil.copyfile(demo / "experiment_matrix.yaml", self.root / matrix)
        shutil.copyfile(assets / "paper-claim-map.example.yaml", self.root / claims)
        for script, args in (
            ("replay_results.py", ("--root", ".", "--spec", matrix, "--export", "results")),
            ("check_scientific_scale.py", ("audit-idea", "--idea-dir", ".", "--output", "logs/scientific_scale_gate.json")),
            ("check_claim_map.py", ("check", "--root", ".", "--spec", claims, "--strict")),
        ):
            result = self.cli(script, *args)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        data = current_study(self.root)
        self.assertEqual(data["result_replay"]["deltas"]["reference"], 0.)
        quote = load_structured(self.root / claims)["claims"][0]["text"]
        bound = delivery_numbers(self.root, data, [quote])
        self.assertEqual([x["value"] for x in bound["checked_numbers"]], ["75.0", "-75.0"])
        with self.assertRaisesRegex(ValueError, "compiled body"):
            delivery_numbers(self.root, data, [quote.replace("-75.0", "+75.0")])


class ReplayTest(Files):
    def setUp(self):
        super().setUp()
        gold = [dict(dataset="x", id=i, split="test", gold=i % 2, doc=i // 3) for i in range(8)]
        sha = self.save("items.jsonl", gold)
        self.pred = [dict(dataset="x", id=i, model=m, output=i % 2 if i < n else 1 - i % 2,
                          split="test", run_id="r1", truncated=False, parse_failed=False, http_filtered=False)
                     for m, n in (("A", 6), ("B", 4)) for i in range(8)]
        self.save("responses.jsonl", self.pred)
        self.cfg = dict(kind="exact_label", unit="fraction", comparator="ref", cluster_field="doc",
                        run_id="r1", split="test", predictions={
                            "new": dict(model="A", field="output"), "ref": dict(model="B", field="output")})
        self.spec = dict(
            paper_type="short", contribution_track="method", upstream_only=False, result_replay=self.cfg,
            datasets=[dict(name="x", evaluated_n=8, split_total=8, split_unit="item", has_leakage_check=True,
                           data_realism="synthetic", evidence_path="items.jsonl", evidence_sha256=sha)],
            models=[dict(name=m, role="evaluated", family=m, model_tier="statistical",
                         health_evidence_path="responses.jsonl", truncation_rate_pct=0, parse_fail_rate_pct=0,
                         api_filter_rate_pct=0) for m in ("A", "B")],
            proposed_method=dict(name="new", metric="accuracy", higher_is_better=True,
                                 score_evidence_path="scores.json", primary_score=.75),
            baselines=[dict(name="ref", kind="simple_sanity", score=.5)],
            statistics=dict(cluster_unit="document", uses_iid_on_clustered_prompts=False,
                            total_domains_or_corpora=1, block_or_domain_ci_crosses_zero_count=1,
                            interval_evidence_path="intervals.json"))
        self.raw = raw_scores(self.root, self.spec, self.cfg)
        for key in ("scores", "intervals"):
            self.save(key + ".json", self.raw[key])
        self.save("logs/experiment_matrix.json", self.spec)
        self.ev = dict(kind="experiment", metric="accuracy", method="new", run_id="r1", split="test",
                       path="scores.json", json_path="scores.new", display=dict(unit="percent", decimals=1))
        self.gain = dict(self.ev, comparator="ref", json_path="deltas.ref",
                         display=dict(unit="percentage_points", decimals=1))
        self.claim = dict(id="C", text="Accuracy reached 75.0%, up 25.0 percentage points.",
                          scope="one corpus", type="headline", wording_strength="single_setting",
                          status="supported", evidence=[self.ev, self.gain])

    def test_cluster_effect_and_current_study(self):
        gate = evaluate_matrix(self.spec, verify_dir=self.root)
        self.assertEqual(gate["verdict"], "PASS", gate["errors"])
        self.save("logs/scientific_scale_gate.json", gate)
        self.assertEqual(current_study(self.root)["result_replay"]["status"], "REPLAYED")
        delta = self.raw["paired"][0]
        self.assertEqual((delta["estimate"], delta["n_units"], delta["n_clusters"]), (.25, 8, 3))
        self.assertEqual((delta["wins"], delta["losses"], delta["ties"]), (2, 0, 6))
        self.assertEqual(delta["low"], 0)
        self.assertAlmostEqual(delta["high"], 2/3)
        self.pred[0]["output"] = 1
        self.save("responses.jsonl", self.pred)
        with self.assertRaisesRegex(ValueError, "measured records"):
            current_study(self.root)

    def test_export_preserves_existing_artifacts(self):
        args = ("--root", ".", "--spec", "logs/experiment_matrix.json", "--export", "out")
        run = self.cli("replay_results.py", *args)
        self.assertEqual(run.returncode, 0, run.stdout)
        self.assertEqual(json.loads(run.stdout), self.raw)
        self.assertEqual(self.cli("replay_results.py", *args).returncode, 3)

    def test_run_coverage_flags_and_failures(self):
        for change in [dict(split="dev"), dict(run_id="different"), dict(id=1), dict(output=True),
                       dict(output="0"), dict(parse_failed=True), dict(truncated=0)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.save("responses.jsonl", [dict(self.pred[0], **change), *self.pred[1:]])
                raw_scores(self.root, self.spec, self.cfg)
        self.save("responses.jsonl", self.pred[1:])
        with self.assertRaisesRegex(ValueError, "missing predictions"):
            raw_scores(self.root, self.spec, self.cfg)
        self.save("responses.jsonl", [dict(self.pred[0], parse_failed=True), *self.pred[1:]])
        cfg = dict(self.cfg, failure_policy="count_wrong", unit="percent")
        replay = raw_scores(self.root, dict(self.spec, result_replay=cfg), cfg)
        self.assertEqual(replay["scores"]["scores"]["new"], 62.5)

    def test_cluster_and_comparator_must_exist(self):
        for change in [dict(cluster_field="id"), dict(comparator="new"), dict(unit="unknown"),
                       dict(predictions={"new": self.cfg["predictions"]["new"]})]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                cfg = dict(self.cfg, **change)
                raw_scores(self.root, dict(self.spec, result_replay=cfg), cfg)
        with self.assertRaisesRegex(ValueError, "configuration"):
            raw_scores(self.root, self.spec, dict(self.cfg, unit="percent"))
        self.spec["datasets"][0]["evidence_sha256"] = "changed"
        with self.assertRaisesRegex(ValueError, "freeze"):
            raw_scores(self.root, self.spec, self.cfg)

    def test_recompute_macro_f1_not_mean_per_item(self):
        self.cfg.update(kind="macro_f1", labels=[0, 1])
        self.spec["proposed_method"]["metric"] = "macro_f1"
        for row in self.pred:
            if row["model"] == "A":
                row["output"] = int(row["id"] == 1)
        self.save("responses.jsonl", self.pred)
        result = raw_scores(self.root, self.spec, self.cfg)
        score = (2/5 + 8/11) / 2
        self.assertAlmostEqual(result["scores"]["scores"]["new"], score)
        self.assertAlmostEqual(result["paired"][0]["estimate"], score - .5)
        self.assertNotIn("wins", result["paired"][0])
        self.cfg.update(labels=[0, 1, 2])
        extra = raw_scores(self.root, self.spec, self.cfg)
        self.assertAlmostEqual(extra["scores"]["scores"]["new"], score * 2/3)
        self.cfg.update(labels=[0, 2])
        with self.assertRaisesRegex(ValueError, "inventory"):
            raw_scores(self.root, self.spec, self.cfg)

    def diagnostic(self):
        # Same model family, two interventions and a placebo. Each document supplies
        # a focal and a control item. A pooled result alone would hide both effects.
        items = [dict(dataset="x", id=i, split="test", gold=i % 2, doc=i // 2,
                      condition="target" if i % 2 else "guard") for i in range(8)]
        self.spec["datasets"][0]["evidence_sha256"] = self.save("items.jsonl", items)
        self.spec["models"].append(dict(self.spec["models"][0], name="C"))
        for model in self.spec["models"]:
            model["family"] = "same"
        pred = [dict(r, output=int(r["model"] == "A")) for r in self.pred]
        pred.extend(dict(r, model="C", output=r["id"] // 4) for r in self.pred[:8])
        self.save("responses.jsonl", pred)
        self.cfg["predictions"]["placebo"] = dict(model="C", field="output")
        self.spec["baselines"].append(dict(name="placebo", kind="control", score=.5))
        self.spec["proposed_method"]["primary_score"] = .5
        self.spec.update(paper_type="long", contribution_track="diagnostic_analysis", upstream_only=True,
                         diagnostic_design=dict(
                             scope="frozen classifier", boundary="no claim about other families",
                             generalization="named_systems_only", condition_field="condition",
                             primary_condition="target", control_condition="guard", sensitivity_comparator="placebo",
                             rival_explanation="response bias", prediction="only targets improve",
                             rival_prediction="guards degrade as targets improve", held_fixed="same input pairs",
                             inconclusive_if="both condition differences are imprecise"))
        raw = raw_scores(self.root, self.spec, self.cfg)
        for key in ("scores", "intervals"):
            self.save(key + ".json", raw[key])
        return raw

    def test_scoped_long_diagnostic_requires_measured_conditions_and_sensitivity(self):
        raw = self.diagnostic()
        gate = evaluate_matrix(self.spec, verify_dir=self.root)
        self.assertEqual(gate["verdict"], "PASS", gate["errors"])
        self.assertIn("opposite signs", str(gate["warnings"]))
        self.assertEqual(raw["paired"][0]["estimate"], 0)
        cells = raw["scores"]["conditions"]["x"]
        self.assertEqual(cells["target"]["deltas"], dict(ref=1., placebo=.5))
        self.assertEqual(cells["guard"]["paired"]["ref"]["estimate"], -1.)
        design = self.spec["diagnostic_design"]
        for changes in [dict(sensitivity_comparator=None), dict(sensitivity_comparator="ref"),
                        dict(generalization="all"), dict(control_condition="target"),
                        dict(held_fixed=""), dict(rival_prediction=design["prediction"]),
                        dict(control_condition="absent"), dict(condition_field="gold")]:
            bad = dict(self.spec, diagnostic_design=dict(design, **changes))
            self.assertEqual(evaluate_matrix(bad, verify_dir=self.root)["verdict"], "BLOCKED", changes)
        for changes in [dict(result_replay=None), dict(contribution_track="method"),
                        dict(contribution_track="formal"), dict(diagnostic_design=None)]:
            self.assertEqual(evaluate_matrix(dict(self.spec, **changes), verify_dir=self.root)["verdict"], "BLOCKED")
        design.pop("sensitivity_comparator")
        self.spec["paper_type"] = "short"
        self.assertEqual(evaluate_matrix(self.spec, verify_dir=self.root)["verdict"], "BLOCKED")  # stale receipt
        raw = raw_scores(self.root, self.spec, self.cfg)
        for key in ("scores", "intervals"):
            self.save(key + ".json", raw[key])
        self.assertEqual(evaluate_matrix(self.spec, verify_dir=self.root)["verdict"], "PASS")

    def test_delivery_needs_both_measured_directions(self):
        self.diagnostic()
        study = dict(result_replay=verify_replay(self.root, self.spec))
        gain = dict(self.gain, dataset="x", condition="target")
        guard = dict(gain, condition="guard")
        headline = dict(self.claim, text="Target +100.0 pp, guard −100.0 pp.", evidence=[gain, guard])
        both = dict(claims=[headline])
        self.save("logs/claim_map.json", both)
        check = delivery_numbers(self.root, study, [headline["text"]])
        self.assertEqual([k["condition"] for k in check["checked_numbers"]], ["target", "guard"])
        for first in (guard, self.gain, dict(gain, dataset="absent"), dict(gain, condition=""),
                      dict(gain, comparator="placebo")):
            bad = dict(claims=[dict(headline, evidence=[first, guard])])
            self.assertEqual(check_claim_map(bad, self.root, strict=True)["verdict"], "BLOCKED")
        ci = [dict(guard, json_path="paired." + k) for k in ("low", "high")]
        c = dict(headline, text="Guard interval [−100.0, −100.0] pp.", evidence=ci)
        self.assertEqual(check_claim_map(dict(claims=[c]), self.root, strict=True)["verdict"], "PASS")
        for text, item in (("Pooled 0.0 pp.", self.gain), ("Target +100.0 pp.", gain)):
            self.save("logs/claim_map.json", dict(claims=[dict(headline, text=text, evidence=[item])]))
            with self.assertRaisesRegex(ValueError, "control conditions"):
                delivery_numbers(self.root, study, [text])

    @unittest.skipUnless(importlib.util.find_spec("sacrebleu"), "optional sacrebleu package")
    def test_corpus_bleu_replays_signature_and_resamples_whole_clusters(self):
        from sacrebleu.metrics import BLEU
        refs = ["The sky is blue.", "Go home.", "Rain is coming in the hills."] * 2 + ["X U V", "A B C D E F G"]
        out = ["The sky is blue.", "Go back.", "The rain will come."] * 2 + ["X U V", "A B C D E F G"]
        # Use unique fixture IDs even when text repeats within the same source cluster.
        items = [dict(id=i, dataset="x", split="test", doc=i % 3, gold=x) for i, x in enumerate(refs)]
        self.spec["datasets"][0]["evidence_sha256"] = self.save("items.jsonl", items)
        for row in self.pred:
            row["output"] = out[row["id"]] if row["model"] == "A" else "A very different line."
        self.save("responses.jsonl", self.pred)
        bleu = BLEU(tokenize="13a")
        observed = bleu.corpus_score(out, [refs]).score
        self.cfg.update(kind="sacrebleu", unit="decimal", tokenizer="13a", signature=str(bleu.get_signature()))
        self.spec["proposed_method"]["metric"] = "BLEU"
        replay = raw_scores(self.root, self.spec, self.cfg)
        self.assertAlmostEqual(replay["scores"]["scores"]["new"], observed)
        self.assertEqual(replay["paired"][0]["n_clusters"], 3)
        self.assertEqual(replay["scores"]["scorer"]["signature"], str(bleu.get_signature()))
        self.cfg["tokenizer"] = "none"
        with self.assertRaisesRegex(ValueError, "signature"):
            raw_scores(self.root, self.spec, self.cfg)

    def test_adapter_provenance_interval_and_duplicate_json(self):
        for name, field, new in [("scores", "adapter_sha256", "bogus"), ("intervals", "intervals", {"x": [0, .5]})]:
            self.save(name + ".json", dict(self.raw[name], **{field: new}))
            with self.assertRaisesRegex(ValueError, "measured records"):
                verify_replay(self.root, self.spec)
            self.save(name + ".json", self.raw[name])
        path = self.root / "scores.json"
        path.write_text('{"scores": {}, ' + path.read_text()[1:])
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            verify_replay(self.root, self.spec)

    def test_legacy_wide_rescore_and_unsupported(self):
        self.spec.pop("result_replay")
        rows = [dict(r, output=(r["id"] % 2 if r["id"] < 6 else 1 - r["id"] % 2),
                     ref=(r["id"] % 2 if r["id"] < 4 else 1 - r["id"] % 2)) for r in self.pred]
        self.save("responses.jsonl", rows)
        self.assertEqual(verify_replay(self.root, self.spec)["status"], "SCORES_ONLY")
        rows[0]["output"] = 1
        self.save("responses.jsonl", rows)
        with self.assertRaisesRegex(ValueError, "recomputed accuracy"):
            verify_replay(self.root, self.spec)
        self.spec["proposed_method"]["metric"] = "BLEU"
        self.assertEqual(verify_replay(self.root, self.spec)["status"], "UNVERIFIED")

    def test_rounding_and_rendering(self):
        def check(c):
            return check_claim_map(dict(claims=[c]), self.root, strict=True)["verdict"]
        self.assertEqual(check(self.claim), "PASS")
        self.assertEqual(check(dict(self.claim, text="准确率为75.0％，提高25.0个百分点。")), "PASS")
        for text in ["75.1%, up 25.0 pp", "75.0%, up 25.0%", "75%, up 25.0 pp", "75.0%, up 25.0 pp or 99%"]:
            self.assertEqual(check(dict(self.claim, text=text)), "BLOCKED")
        self.assertEqual(check(dict(self.claim, evidence=[{"path": "scores.json"}])), "BLOCKED")
        self.assertEqual(check(dict(self.claim, evidence=[self.gain, self.ev])), "BLOCKED")
        for change in [dict(split="dev"), dict(method="ref"), dict(json_path="scores.ref"), dict(run_id="r2")]:
            self.assertEqual(check(dict(self.claim, evidence=[dict(self.ev, **change), self.gain])), "BLOCKED")

    def test_pdf_support_and_independent_file(self):
        study = dict(result_replay=verify_replay(self.root, self.spec))
        self.save("logs/claim_map.json", dict(claims=[self.claim]))
        pages = ["Abstract", "Accuracy reached 75.0%, up 25.0 per-\ncentage points."]
        result = delivery_numbers(self.root, study, pages)
        self.assertEqual(result["matched_body_pages"], {"C": [2]})
        with self.assertRaisesRegex(ValueError, "compiled body"):
            delivery_numbers(self.root, study, ["Accuracy reached 79.0%, up 25.0 percentage points."])
        self.save("other.json", dict(self.raw["scores"], run_id="r2"))
        self.claim["evidence"] = [dict(item, run_id="r2", path="other.json") for item in self.claim["evidence"]]
        self.save("logs/claim_map.json", dict(claims=[self.claim]))
        with self.assertRaisesRegex(ValueError, "confirmed run"):
            delivery_numbers(self.root, study, pages)

    def test_external_check_needs_matching_evidence_and_report(self):
        sha = self.save("logs/claim_map.json", dict(claims=[self.claim]))
        study = dict(result_replay={"status": "SCORES_ONLY"}, matrix_sha256="m", evidence_sha256={"items": "a"})
        pages = [self.claim["text"]]
        with self.assertRaises(ValueError):
            delivery_numbers(self.root, study, pages)
        report = self.root / "reviews/check.md"
        report.write_text("Test fixture only")
        self.save("reviews/numeric_recheck.json", dict(reviewer="test", report="reviews/check.md", procedure="recompute",
                  run_id="r1", matrix_sha256="m", evidence_sha256=study["evidence_sha256"], verdict="CONSISTENT",
                  report_sha256=digest(report), claim_map_sha256=sha))
        self.assertEqual(delivery_numbers(self.root, study, pages)["status"], "EXTERNAL_RECORD")
        report.write_text("Changed")
        with self.assertRaisesRegex(ValueError, "changed independent"):
            delivery_numbers(self.root, study, pages)


class AcceptanceTest(Files):
    def test_holdout_comparison_freeze_and_manual_predicate(self):
        config = load_structured(SCRIPTS.parent / "assets/experiment-contract.example.yaml")
        for op, expected in [("<", "NOT_MET"), (">", "NOT_MET"), (">=", "MET"), ("<=", "MET")]:
            test = normalize_contract(dict(config, holdout_target={"operator": op, "value": 0}))
            self.assertEqual(target_status(test, 0), expected)
        self.assertEqual(target_status({"success_predicate": "needs adjudication"}, 4), "REQUIRES_REVIEW")
        for bad in [{"operator": ">", "value": False}, {"operator": "=", "value": 1},
                    {"operator": "<=", "value": float("inf")}, ">= 0"]:
            with self.assertRaises(ContractError):
                normalize_contract(dict(config, holdout_target=bad))
        sha = self.save("config_snapshot.json", config)
        self.assertEqual(frozen_config(self.root, dict(config_sha256=sha)), config)
        self.save("config_snapshot.json", {})
        with self.assertRaises(RuntimeError):
            frozen_config(self.root, dict(config_sha256=sha))

    def test_automatic_gating_for_initialized_project(self):
        self.save("logs/stats_location.json", {})
        cmd = "acl_orchestrator.py"
        state = ("--state", "state.json")
        res = self.cli(cmd, "init", *state, "--idea-dir", ".", "--goal", "把一个想法变成论文")
        self.assertEqual(res.returncode, 0, res.stderr)
        record = (cmd, "record", *state, "--outcome", "progressed")
        self.assertIn("missing gate receipt", self.cli(*record).stderr)
        self.assertEqual(load_structured(self.root / "state.json")["current_hop"], "idea_review")
        (self.root / "logs/idea_lab").mkdir()
        self.save("logs/idea_lab/idea_gate.json", {"verdict": "PASS"})
        self.assertEqual(self.cli(*record).returncode, 0)
        self.assertEqual(load_structured(self.root / "state.json")["current_hop"], "data_gate")

    def test_panel_requires_distinct_reports_and_sources(self):
        directory = self.root / "reviews"
        policy = dict(reviewers=2, minimum_mean=4, scale_max=5, require_sources=True)
        decision = dict(round=2, verdict="PASS", pdf_sha256="a"*64, panel=[])
        notes = ["Check the split", "Check the baseline"]
        for i, note in enumerate(notes):
            report = directory / f"report-{i}.md"
            report.write_text(f"{note}\nPDF: " + decision["pdf_sha256"] + "\nScore: 4/5\n")
            decision["panel"].append(dict(report=report.name, report_sha256=digest(report), reviewer=f"r{i}",
                                          score=4, session_id=f"s{i}", source="model", model_family="test"))
        self.assertEqual(panel_mean(policy, decision, directory), 4)
        b = decision["panel"][1]
        for change in [dict(session_id="s0"), dict(reviewer="R0"), dict(model_family="")]:
            invalid = copy.deepcopy(decision)
            invalid["panel"][1].update(change)
            with self.assertRaises(ValueError):
                panel_mean(policy, invalid, directory)
        other = directory / b["report"]
        other.write_text((directory / "report-0.md").read_text().replace("Check", "  CHECK "))
        b["report_sha256"] = digest(other)
        with self.assertRaisesRegex(ValueError, "duplicate reviewer"):
            panel_mean(policy, decision, directory)
