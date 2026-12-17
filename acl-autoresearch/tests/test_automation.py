#!/usr/bin/env python3
"""Integration tests for the three automation layers."""

from __future__ import annotations

import json
import csv
import subprocess
import sys
import tempfile
import importlib.util
import unittest
from datetime import datetime, timezone
from pathlib import Path

import yaml


SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_ROOT / "scripts"
FIXTURE_ROOT = SKILL_ROOT / "tests/fixtures"


def run(cmd: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=cwd,
        text=True, encoding="utf-8", errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=check,
    )


def git(repo: Path, *args: str) -> str:
    return run(["git", *args], repo).stdout.strip()


def init_repo(repo: Path) -> None:
    run(["git", "init", "-b", "main"], repo)
    run(["git", "config", "user.name", "Test User"], repo)
    run(["git", "config", "user.email", "test@example.com"], repo)
    (repo / "metric.txt").write_text("0.5\n", encoding="utf-8")
    (repo / "eval.py").write_text(
        "from pathlib import Path\nprint(Path('metric.txt').read_text().strip())\n",
        encoding="utf-8",
    )
    (repo / "README.md").write_text("test repo\n", encoding="utf-8")
    run(["git", "add", "."], repo)
    run(["git", "commit", "-m", "initial"], repo)


def init_program_repo(repo: Path) -> None:
    run(["git", "init", "-b", "main"], repo)
    run(["git", "config", "user.name", "Test User"], repo)
    run(["git", "config", "user.email", "test@example.com"], repo)
    (repo / "train.py").write_text("0.5\n", encoding="utf-8")
    (repo / "prepare.py").write_text(
        "import time\nfrom pathlib import Path\n"
        "time.sleep(1.0)\n"
        "print(Path('train.py').read_text().strip())\n",
        encoding="utf-8",
    )
    (repo / "program.md").write_text("# program\n", encoding="utf-8")
    (repo / "README.md").write_text("program repo\n", encoding="utf-8")
    run(["git", "add", "."], repo)
    run(["git", "commit", "-m", "initial"], repo)


class MetricLoopTest(unittest.TestCase):
    def test_keep_revert_holdout_and_summary(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / "repo"
            repo.mkdir()
            init_repo(repo)
            config = {
                "goal": "maximize metric",
                "scope": ["metric.txt"],
                "search_metric": "score",
                "direction": "higher_is_better",
                "verify": f"{sys.executable} eval.py",
                "guard": [
                    f"{sys.executable} -c \"raise SystemExit(0)\"",
                    f"{sys.executable} -c \"raise SystemExit(0)\"",
                ],
                "holdout_verify": f"{sys.executable} eval.py",
                "iterations": 3,
                "min_delta": 0.01,
            }
            config_path = Path(temp) / "loop.json"
            config_path.write_text(json.dumps(config), encoding="utf-8")
            run_dir = repo / "autoresearch" / "loop-001"
            init = run(
                [sys.executable, str(SCRIPTS / "metric_loop.py"), "init",
                 "--config", str(config_path), "--run-dir", str(run_dir)],
                repo,
            )
            self.assertIn('"baseline_metric": 0.5', init.stdout)

            (repo / "metric.txt").write_text("0.6\n", encoding="utf-8")
            kept = run(
                [sys.executable, str(SCRIPTS / "metric_loop.py"), "run-iteration",
                 "--run-dir", str(run_dir), "--description", "better value"],
                repo,
            )
            self.assertIn('"status": "keep"', kept.stdout)
            self.assertEqual((repo / "metric.txt").read_text().strip(), "0.6")

            (repo / "metric.txt").write_text("0.4\n", encoding="utf-8")
            discarded = run(
                [sys.executable, str(SCRIPTS / "metric_loop.py"), "run-iteration",
                 "--run-dir", str(run_dir), "--description", "worse value"],
                repo,
            )
            self.assertIn('"status": "discard"', discarded.stdout)
            self.assertEqual((repo / "metric.txt").read_text().strip(), "0.6")

            (repo / "metric.txt").write_text("0.9\n")
            dirty = run(
                [sys.executable, str(SCRIPTS / "metric_loop.py"), "finalize", "--run-dir", str(run_dir)],
                repo, check=False,
            )
            self.assertIn("clean selected candidate", dirty.stderr)
            (repo / "metric.txt").write_text("0.6\n")
            final = run(
                [sys.executable, str(SCRIPTS / "metric_loop.py"), "finalize",
                 "--run-dir", str(run_dir)],
                repo,
            )
            self.assertIn('"holdout_metric": 0.6', final.stdout)
            receipt = json.loads(final.stdout)
            repeated = run(
                [sys.executable, str(SCRIPTS / "metric_loop.py"), "finalize", "--run-dir", str(run_dir)], repo,
            )
            self.assertEqual(receipt, json.loads(repeated.stdout))
            stopped = run(
                [sys.executable, str(SCRIPTS / "metric_loop.py"), "run-iteration", "--run-dir", str(run_dir),
                 "--description", "observe whether search is still open"], repo, check=False,
            )
            self.assertIn("search is closed", stopped.stderr)
            summary = run(
                [sys.executable, str(SCRIPTS / "metric_loop.py"), "summary",
                 "--run-dir", str(run_dir)],
                repo,
            )
            self.assertIn('"best": 0.6', summary.stdout)
            self.assertTrue((run_dir / "results.tsv").exists())
            self.assertTrue((run_dir / "holdout.json").exists())
            self.assertTrue((run_dir / "handoff.json").exists())

    def test_scope_violation_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / "repo"
            repo.mkdir()
            init_repo(repo)
            config = {
                "goal": "maximize metric",
                "scope": ["metric.txt"],
                "metric": "score",
                "direction": "higher_is_better",
                "verify": f"{sys.executable} eval.py",
                "iterations": 2,
            }
            config_path = Path(temp) / "loop.json"
            config_path.write_text(json.dumps(config), encoding="utf-8")
            run_dir = Path(temp) / "run"
            run(
                [sys.executable, str(SCRIPTS / "metric_loop.py"), "init",
                 "--config", str(config_path), "--run-dir", str(run_dir)],
                repo,
            )
            (repo / "README.md").write_text("outside scope\n", encoding="utf-8")
            result = run(
                [sys.executable, str(SCRIPTS / "metric_loop.py"), "run-iteration",
                 "--run-dir", str(run_dir), "--description", "bad scope"],
                repo,
                check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("outside Scope", result.stderr)
            self.assertNotEqual(git(repo, "status", "--porcelain"), "")

    def test_program_mode_readonly_and_fixed_budget(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / "repo"
            repo.mkdir()
            init_program_repo(repo)
            config = {
                "goal": "program-driven fixed budget",
                "program_file": "program.md",
                "editable_paths": ["train.py"],
                "readonly_paths": ["prepare.py"],
                "fixed_budget_seconds": 1,
                "budget_tolerance_seconds": 1.0,
                "search_metric": "score",
                "direction": "higher_is_better",
                "verify": f"{sys.executable} prepare.py",
                "holdout_verify": f"{sys.executable} prepare.py",
                "iterations": 2,
                "min_delta": 0.01,
            }
            config_path = Path(temp) / "program.json"
            config_path.write_text(json.dumps(config), encoding="utf-8")
            run_dir = repo / "logs" / "program-loop-001"
            init = run(
                [sys.executable, str(SCRIPTS / "metric_loop.py"), "init",
                 "--config", str(config_path), "--run-dir", str(run_dir)],
                repo,
            )
            self.assertIn('"baseline_metric": 0.5', init.stdout)

            (repo / "train.py").write_text("0.6\n", encoding="utf-8")
            kept = run(
                [sys.executable, str(SCRIPTS / "metric_loop.py"), "run-iteration",
                 "--run-dir", str(run_dir), "--description", "better value"],
                repo,
            )
            self.assertIn('"status": "keep"', kept.stdout)

            (repo / "prepare.py").write_text("print('tampered')\n", encoding="utf-8")
            blocked = run(
                [sys.executable, str(SCRIPTS / "metric_loop.py"), "run-iteration",
                 "--run-dir", str(run_dir), "--description", "edit evaluator"],
                repo,
                check=False,
            )
            self.assertEqual(blocked.returncode, 2)
            self.assertIn("read-only", blocked.stderr)

    def test_program_mode_budget_mismatch_blocks_baseline(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / "repo"
            repo.mkdir()
            init_program_repo(repo)
            config = {
                "goal": "reject a non-budgeted baseline",
                "editable_paths": ["train.py"],
                "fixed_budget_seconds": 3,
                "budget_tolerance_seconds": 0.2,
                "search_metric": "score",
                "direction": "higher_is_better",
                "verify": f"{sys.executable} -c \"print(0.5)\"",
                "iterations": 1,
            }
            config_path = Path(temp) / "program.json"
            config_path.write_text(json.dumps(config), encoding="utf-8")
            run_dir = repo / "logs" / "program-loop-002"
            failed = run(
                [sys.executable, str(SCRIPTS / "metric_loop.py"), "init",
                 "--config", str(config_path), "--run-dir", str(run_dir)],
                repo,
                check=False,
            )
            self.assertEqual(failed.returncode, 2)
            self.assertIn("budget_mismatch", failed.stderr)


class ContractTest(unittest.TestCase):
    def test_normalize_search_metric_and_guard_list(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            contract = base / "contract.json"
            output = base / "normalized.json"
            contract.write_text(
                json.dumps(
                    {
                        "goal": "normalize a contract",
                        "scope": ["metric.txt"],
                        "search_metric": "dev_score",
                        "acceptance_metric": "test_score",
                        "direction": "higher",
                        "verify": f"{sys.executable} eval.py",
                        "guard": [f"{sys.executable} -c \"raise SystemExit(0)\""],
                        "holdout_verify": f"{sys.executable} eval.py",
                        "success_predicate": "test_score >= 0.6",
                        "forks": 2,
                    }
                ),
                encoding="utf-8",
            )
            result = run(
                [sys.executable, str(SCRIPTS / "experiment_contract.py"), "normalize",
                 "--contract", str(contract), "--output", str(output), "--require-holdout"],
                base,
            )
            self.assertIn('"search_metric": "dev_score"', result.stdout)
            normalized = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(normalized["acceptance_metric"], "test_score")
            self.assertEqual(normalized["guard"], [f"{sys.executable} -c \"raise SystemExit(0)\""])

    def test_program_contract_normalizes_paths_and_budget(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            contract = base / "program-contract.json"
            output = base / "normalized.json"
            contract.write_text(
                json.dumps(
                    {
                        "goal": "fixed-budget program",
                        "program_file": "program.md",
                        "editable_paths": ["train.py"],
                        "readonly_paths": ["prepare.py"],
                        "fixed_budget_seconds": 120,
                        "budget_tolerance_seconds": 10,
                        "search_metric": "val_bpb",
                        "direction": "lower_is_better",
                        "verify": f"{sys.executable} -c \"print(0.5)\"",
                        "holdout_verify": f"{sys.executable} -c \"print(0.5)\"",
                    }
                ),
                encoding="utf-8",
            )
            run(
                [sys.executable, str(SCRIPTS / "experiment_contract.py"), "normalize",
                 "--contract", str(contract), "--output", str(output), "--require-holdout"],
                base,
            )
            normalized = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(normalized["scope"], ["train.py"])
            self.assertEqual(normalized["editable_paths"], ["train.py"])
            self.assertIn("prepare.py", normalized["readonly_paths"])
            self.assertIn("program.md", normalized["readonly_paths"])
            self.assertEqual(normalized["fixed_budget_seconds"], 120)
            self.assertEqual(normalized["budget_tolerance_seconds"], 10.0)
            self.assertGreaterEqual(normalized["command_timeout_sec"], 130)


class OrchestratorTest(unittest.TestCase):
    def test_routing_units_plateau_and_pending_verify(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp) / "state.json"
            run(
                [sys.executable, str(SCRIPTS / "acl_orchestrator.py"), "init",
                 "--goal", "fix failing experiment", "--state", str(state),
                 "--max-cycles", "20",
                 "--success-predicate", "all checks green"],
                Path(temp),
            )
            data = json.loads(state.read_text(encoding="utf-8"))
            self.assertEqual(data["archetype"], "experiment-blocked")
            self.assertEqual(data["current_hop"], "debug")
            self.assertEqual(data["success_predicate"], "all checks green")
            self.assertTrue((Path(temp) / "handoff.json").exists())
            run(
                [sys.executable, str(SCRIPTS / "acl_orchestrator.py"), "record",
                 "--state", str(state), "--outcome", "progressed", "--units-remaining", "4"],
                Path(temp),
            )
            data = json.loads(state.read_text(encoding="utf-8"))
            self.assertEqual(data["current_hop"], "fix")
            for units in (4, 4, 4, 4):
                run(
                    [sys.executable, str(SCRIPTS / "acl_orchestrator.py"), "record",
                     "--state", str(state), "--outcome", "no-op", "--units-remaining", str(units)],
                    Path(temp),
                )
            verdict = run(
                [sys.executable, str(SCRIPTS / "acl_orchestrator.py"), "verdict",
                 "--state", str(state)],
                Path(temp),
                check=False,
            )
            self.assertIn('"verdict": "FORK"', verdict.stdout)
            run(
                [sys.executable, str(SCRIPTS / "acl_orchestrator.py"), "record",
                 "--state", str(state), "--outcome", "progressed",
                 "--units-remaining", "3", "--pending-verify"],
                Path(temp),
            )
            nxt = run(
                [sys.executable, str(SCRIPTS / "acl_orchestrator.py"), "next-hop",
                 "--state", str(state)],
                Path(temp),
            )
            self.assertIn('"hop": "verify"', nxt.stdout)
            self.assertIn('"success_predicate": "all checks green"', nxt.stdout)

    def test_plan_does_not_write_state(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            result = run(
                [sys.executable, str(SCRIPTS / "acl_orchestrator.py"), "plan",
                 "--goal", "develop a new research idea",
                 "--success-predicate", "paper compiles"],
                base,
            )
            self.assertIn('"archetype": "idea-to-paper"', result.stdout)
            self.assertFalse((base / "state.json").exists())

    def test_success_predicate_requires_verify_before_done(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            state = base / "state.json"
            run(
                [sys.executable, str(SCRIPTS / "acl_orchestrator.py"), "init",
                 "--goal", "pilot feasibility", "--state", str(state),
                 "--success-predicate", "heldout score >= 0.6"],
                base,
            )
            for _ in range(4):
                run(
                    [sys.executable, str(SCRIPTS / "acl_orchestrator.py"), "record",
                     "--state", str(state), "--outcome", "progressed",
                     "--units-remaining", "0"],
                    base,
                )
            nxt = run(
                [sys.executable, str(SCRIPTS / "acl_orchestrator.py"), "next-hop",
                 "--state", str(state)],
                base,
            )
            self.assertIn('"hop": "verify"', nxt.stdout)
            run(
                [sys.executable, str(SCRIPTS / "acl_orchestrator.py"), "record",
                 "--state", str(state), "--hop", "verify", "--outcome", "progressed",
                 "--units-remaining", "0", "--verify-complete", "--predicate-met"],
                base,
            )
            verdict = run(
                [sys.executable, str(SCRIPTS / "acl_orchestrator.py"), "verdict",
                 "--state", str(state)],
                base,
                check=False,
            )
            self.assertIn('"verdict": "DONE"', verdict.stdout)


class ScientificRegressionTest(unittest.TestCase):
    def test_stable_and_revise(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            spec = base / "regression.json"
            spec.write_text(
                json.dumps(
                    {
                        "direction": "higher_is_better",
                        "metrics": {
                            "macro_f1": {"baseline": 0.70, "candidate": 0.72},
                            "latency": {"baseline": 24, "candidate": 21, "direction": "lower"},
                            "exact_match": {"baseline": 0.50, "candidate": 0.50},
                        },
                        "invariants": {
                            "split_hash": {"baseline": "abc", "candidate": "abc"},
                            "evaluator_hash": {"baseline": "def", "candidate": "def"},
                        },
                    }
                ),
                encoding="utf-8",
            )
            stable = run(
                [sys.executable, str(SCRIPTS / "scientific_regression.py"), "compare",
                 "--spec", str(spec)],
                base,
            )
            self.assertIn('"verdict": "STABLE"', stable.stdout)

            payload = json.loads(spec.read_text(encoding="utf-8"))
            payload["invariants"]["split_hash"]["candidate"] = "changed"
            spec.write_text(json.dumps(payload), encoding="utf-8")
            invariant = run(
                [sys.executable, str(SCRIPTS / "scientific_regression.py"), "compare",
                 "--spec", str(spec)],
                base,
                check=False,
            )
            self.assertIn('"invariant_mismatches": [\n    "split_hash"', invariant.stdout)

            payload["invariants"]["split_hash"]["candidate"] = "abc"
            payload["metrics"]["macro_f1"]["candidate"] = 0.69
            spec.write_text(json.dumps(payload), encoding="utf-8")
            revise = run(
                [sys.executable, str(SCRIPTS / "scientific_regression.py"), "compare",
                 "--spec", str(spec)],
                base,
                check=False,
            )
            self.assertEqual(revise.returncode, 1)
            self.assertIn('"verdict": "REVISE"', revise.stdout)


class EvalsAnalyzerTest(unittest.TestCase):
    def test_plateau_and_anomalies(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            tsv = base / "results.tsv"
            rows = [
                (0, 0.50, 0.0, "baseline"),
                (1, 0.55, 0.05, "keep"),
                (2, 0.54, -0.01, "discard"),
                (3, 0.54, 0.0, "discard"),
                (4, 0.54, 0.0, "discard"),
                (5, 0.54, 0.0, "discard"),
                (6, 0.54, 0.0, "discard"),
                (7, 0.99, 0.44, "guard-fail"),
                (8, 0.54, 0.0, "budget-error"),
            ]
            lines = [
                "# metric_direction: higher_is_better",
                "iteration\ttimestamp\tcommit\tmetric\tdelta\tguard\tstatus\tdescription\telapsed_sec\texit_code",
            ]
            for iteration, metric, delta, status in rows:
                lines.append(
                    f"{iteration}\tt\tc\t{metric}\t{delta}\t-\t{status}\tdesc\t0\t0"
                )
            tsv.write_text("\n".join(lines) + "\n", encoding="utf-8")
            result = run(
                [sys.executable, str(SCRIPTS / "evals_analyzer.py"), "analyze",
                 "--tsv", str(tsv), "--plateau-window", "5"],
                base,
            )
            payload = json.loads(result.stdout)
            self.assertTrue(payload["plateau_detected"])
            self.assertEqual(payload["recommendation"], "FORK_OR_STOP")
            self.assertEqual(payload["best"], 0.55)
            self.assertIn("three_or_more_consecutive_discards", payload["anomalies"])
            self.assertIn("guard_failures", payload["anomalies"])
            self.assertIn("fixed_budget_mismatches", payload["anomalies"])
            self.assertEqual(payload["budget_errors"], 1)


class WorktreeLabTest(unittest.TestCase):
    def test_create_record_select(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            repo = base / "repo"
            repo.mkdir()
            init_repo(repo)
            root = base / "lab"
            create = run(
                [sys.executable, str(SCRIPTS / "worktree_lab.py"), "create",
                 "--repo", str(repo), "--root", str(root), "--count", "4",
                 "--guided-fraction", "0.5",
                 "--assignment", "experiment A", "--assignment", "experiment B",
                 "--goal", "improve metric", "--metric", "score",
                 "--direction", "higher_is_better"],
                repo,
            )
            manifest_path = root / "manifest.json"
            self.assertTrue(manifest_path.exists(), create.stderr)
            values = {"branch-01": 0.7, "branch-02": 0.8, "branch-03": 0.6, "branch-04": 0.5}
            for branch_id, metric in values.items():
                run(
                    [sys.executable, str(SCRIPTS / "worktree_lab.py"), "record",
                     "--manifest", str(manifest_path), "--branch-id", branch_id,
                     "--metric", str(metric), "--status", "keep"],
                    repo,
                )
            selected = run(
                [sys.executable, str(SCRIPTS / "worktree_lab.py"), "select",
                 "--manifest", str(manifest_path)],
                repo,
            )
            self.assertIn('"id": "branch-02"', selected.stdout)
            self.assertTrue((root / "winner.json").exists())

    def test_schedule_scheduled_and_early_rounds(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            scheduled = run(
                [sys.executable, str(SCRIPTS / "worktree_lab.py"), "schedule",
                 "--iterations", "30", "--current-iteration", "10"],
                base,
            )
            payload = json.loads(scheduled.stdout)
            self.assertTrue(payload["due"])
            self.assertEqual(payload["trigger"], "scheduled")
            self.assertEqual(payload["branch_iteration_budget"], 2)

            not_due = run(
                [sys.executable, str(SCRIPTS / "worktree_lab.py"), "schedule",
                 "--iterations", "30", "--current-iteration", "9"],
                base,
            )
            self.assertFalse(json.loads(not_due.stdout)["due"])

            early = run(
                [sys.executable, str(SCRIPTS / "worktree_lab.py"), "schedule",
                 "--iterations", "30", "--current-iteration", "12",
                 "--last-fork-iteration", "10", "--iterations-since-keep", "5"],
                base,
            )
            self.assertEqual(json.loads(early.stdout)["trigger"], "early")


class RunStateTest(unittest.TestCase):
    def test_done_accept_resume_and_progress(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            state = base / "state.json"
            artifact = base / "idea_review.md"
            artifact.write_text("reviewed\n", encoding="utf-8")
            run(
                [sys.executable, str(SCRIPTS / "run_state.py"), "start",
                 "--state", str(state), "--root", str(base), "--run-id", "run-1",
                 "--phases", "idea_review,paper_gate"],
                base,
            )
            done = run(
                [sys.executable, str(SCRIPTS / "run_state.py"), "set",
                 "--state", str(state), "--phase", "idea_review",
                 "--status", "done", "--artifact", "idea_review.md"],
                base,
            )
            self.assertIn('"next": "idea_review"', done.stdout)
            blocked_gate = run(
                [sys.executable, str(SCRIPTS / "run_state.py"), "check-gates",
                 "--state", str(state), "--phase", "idea_review"],
                base,
                check=False,
            )
            self.assertIn("must be evidence_done", blocked_gate.stderr)
            run(
                [sys.executable, str(SCRIPTS / "run_state.py"), "set",
                 "--state", str(state), "--phase", "idea_review",
                 "--status", "evidence_done", "--artifact", "idea_review.md"],
                base,
            )
            blocked_gate = run(
                [sys.executable, str(SCRIPTS / "run_state.py"), "check-gates",
                 "--state", str(state), "--phase", "idea_review"],
                base,
                check=False,
            )
            self.assertIn('"verdict": "BLOCKED"', blocked_gate.stdout)
            (base / "logs" / "idea_lab").mkdir(parents=True)
            (base / "logs" / "idea_lab" / "idea_gate.json").write_text(
                '{"verdict": "PASS"}\n', encoding="utf-8"
            )
            run(
                [sys.executable, str(SCRIPTS / "run_state.py"), "check-gates",
                 "--state", str(state), "--phase", "idea_review"],
                base,
            )
            accepted = run(
                [sys.executable, str(SCRIPTS / "run_state.py"), "accept",
                 "--state", str(state), "--phase", "idea_review",
                 "--verdict-id", "gate:1", "--reviewer", "deterministic:test",
                 "--reviewer-kind", "deterministic"],
                base,
            )
            self.assertIn('"next": "paper_gate"', accepted.stdout)
            resumed = run(
                [sys.executable, str(SCRIPTS / "run_state.py"), "resume",
                 "--state", str(state)],
                base,
            )
            self.assertIn('"resume_phase": "paper_gate"', resumed.stdout)
            status = run(
                [sys.executable, str(SCRIPTS / "run_state.py"), "status",
                 "--state", str(state)],
                base,
            )
            self.assertIn('"accepted": 1', status.stdout)


class StageGateTest(unittest.TestCase):
    def test_evidence_required_for_acceptance(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            state = base / "state.json"
            evidence = base / "stage_evidence.jsonl"
            artifact = base / "review.md"
            artifact.write_text("reviewed\n", encoding="utf-8")
            run(
                [sys.executable, str(SCRIPTS / "run_state.py"), "start",
                 "--state", str(state), "--root", str(base), "--run-id", "run-2",
                 "--phases", "idea_review"],
                base,
            )
            run(
                [sys.executable, str(SCRIPTS / "run_state.py"), "set",
                 "--state", str(state), "--phase", "idea_review",
                 "--status", "done", "--artifact", "review.md"],
                base,
            )
            missing = run(
                [sys.executable, str(SCRIPTS / "run_state.py"), "accept",
                 "--state", str(state), "--phase", "idea_review", "--verdict-id", "gate:2",
                 "--reviewer", "deterministic:test", "--reviewer-kind", "deterministic"],
                base, check=False,
            )
            self.assertNotEqual(missing.returncode, 0)
            (base / "logs/idea_lab").mkdir(parents=True)
            (base / "logs/idea_lab/idea_gate.json").write_text('{"verdict":"PASS"}')
            run(
                [sys.executable, str(SCRIPTS / "run_state.py"), "accept",
                 "--state", str(state), "--phase", "idea_review",
                 "--verdict-id", "gate:2", "--reviewer", "deterministic:test",
                 "--reviewer-kind", "deterministic"],
                base,
            )
            blocked = run(
                [sys.executable, str(SCRIPTS / "stage_gate.py"), "check",
                 "--state", str(state), "--evidence", str(evidence)],
                base,
                check=False,
            )
            self.assertEqual(blocked.returncode, 3)
            self.assertIn('"verdict": "BLOCKED"', blocked.stdout)
            run(
                [sys.executable, str(SCRIPTS / "stage_gate.py"), "record",
                 "--evidence", str(evidence), "--phase", "idea_review",
                 "--artifact", "review.md", "--verdict", "PASS",
                 "--reviewer", "deterministic:test",
                 "--reviewer-kind", "deterministic", "--verdict-id", "gate:2"],
                base,
            )
            passed = run(
                [sys.executable, str(SCRIPTS / "stage_gate.py"), "check",
                 "--state", str(state), "--evidence", str(evidence),
                 "--review-phases", "idea_review"],
                base,
            )
            self.assertIn('"verdict": "PASS"', passed.stdout)


class ExperimentIntegrityTest(unittest.TestCase):
    def test_real_gt_pass_and_model_output_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "eval.py").write_text(
                "macro_f1 = 1\nprint(macro_f1)\n", encoding="utf-8"
            )
            (base / "splits.json").write_text('{"test": 1}\n', encoding="utf-8")
            (base / "test.jsonl").write_text('{"label": 1}\n', encoding="utf-8")
            (base / "result.json").write_text('{"macro_f1": 0.7}\n', encoding="utf-8")
            spec = base / "integrity.json"
            payload = {
                "eval_script": "eval.py",
                "split_file": "splits.json",
                "ground_truth": {
                    "source_type": "dataset_label",
                    "path": "test.jsonl",
                    "field": "label",
                },
                "metrics": [
                    {"name": "macro_f1", "result_file": "result.json",
                     "json_path": "macro_f1"}
                ],
            }
            spec.write_text(json.dumps(payload), encoding="utf-8")
            passed = run(
                [sys.executable, str(SCRIPTS / "experiment_integrity.py"), "check",
                 "--spec", str(spec), "--root", str(base)],
                base,
            )
            self.assertIn('"verdict": "PASS"', passed.stdout)
            payload["ground_truth"]["source_type"] = "model_output"
            spec.write_text(json.dumps(payload), encoding="utf-8")
            blocked = run(
                [sys.executable, str(SCRIPTS / "experiment_integrity.py"), "check",
                 "--spec", str(spec), "--root", str(base)],
                base,
                check=False,
            )
            self.assertEqual(blocked.returncode, 3)
            self.assertIn('"verdict": "BLOCKED"', blocked.stdout)


class ProviderProbeTest(unittest.TestCase):
    def test_missing_key_blocks_static_probe(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            config = base / "providers.json"
            config.write_text(json.dumps({"providers": [{
                "name": "example",
                "type": "openai_chat",
                "base_url": "https://example.invalid/v1",
                "model": "test-model",
                "api_key_env": "THIS_ENV_SHOULD_NOT_EXIST_12345",
                "requires": ["chat"],
            }]}), encoding="utf-8")
            result = run(
                [sys.executable, str(SCRIPTS / "provider_probe.py"), "check",
                 "--config", str(config)],
                base,
                check=False,
            )
            self.assertEqual(result.returncode, 3)
            self.assertIn('"verdict": "BLOCKED"', result.stdout)


class BudgetGuardTest(unittest.TestCase):
    def test_warn_and_block(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            budget = base / "budget.json"
            usage = base / "usage.json"
            budget.write_text('{"max_total_tokens": 100}\n', encoding="utf-8")
            usage.write_text('{"total_tokens": 90}\n', encoding="utf-8")
            warned = run(
                [sys.executable, str(SCRIPTS / "budget_guard.py"), "check",
                 "--budget", str(budget), "--usage", str(usage)],
                base,
                check=False,
            )
            self.assertEqual(warned.returncode, 1)
            self.assertIn('"verdict": "WARN"', warned.stdout)
            usage.write_text('{"total_tokens": 110}\n', encoding="utf-8")
            blocked = run(
                [sys.executable, str(SCRIPTS / "budget_guard.py"), "check",
                 "--budget", str(budget), "--usage", str(usage)],
                base,
                check=False,
            )
            self.assertEqual(blocked.returncode, 3)
            self.assertIn('"verdict": "BLOCKED"', blocked.stdout)


class ResearchAgendaTest(unittest.TestCase):
    def test_act_record_belief_silence_and_authority(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            config = base / "agenda.json"
            config.write_text(
                json.dumps(
                    {
                        "standing_goal": "test a defensible research question",
                        "thresholds": {
                            "minimum_evidence_gain": "medium",
                            "maximum_cost_usd": 5,
                            "maximum_gpu_hours": 2,
                        },
                        "authority": {
                            "A0": "auto",
                            "A1": "auto",
                            "A2": "auto",
                            "A3": "ask",
                            "A4": "block",
                        },
                        "oracles": [
                            {
                                "id": "heldout_eval",
                                "name": "Frozen held-out evaluator",
                                "kind": "programmatic",
                                "reliability": "high",
                                "independent": True,
                                "cost_usd": 0,
                                "notes": "frozen split",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            state = base / "logs" / "research_state.json"
            run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "init",
                 "--state", str(state), "--config", str(config)],
                base,
            )
            common = [
                "--state", str(state),
                "--why-now", "closest work is checked",
                "--closest-work", "Paper P; remaining difference is the matched-budget test",
                "--decision-if-supported", "advance the mechanism",
                "--decision-if-refuted", "drop the mechanism and keep the diagnostic",
                "--stop-condition", "stop after two seeds if the interval crosses zero",
            ]
            run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "propose",
                 *common, "--id", "Q1", "--question", "Does the mechanism help?",
                 "--expected-gain", "high", "--confidence", "high",
                 "--estimated-gpu-hours", "0.5", "--risk", "low",
                 "--readiness", "ready", "--oracle", "heldout_eval"],
                base,
            )
            act = run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "arbitrate",
                 "--state", str(state), "--id", "Q1"],
                base,
            )
            self.assertIn('"verdict": "act"', act.stdout)
            run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "record",
                 "--state", str(state), "--id", "Q1", "--outcome", "supported",
                 "--evidence", "logs/holdout.json",
                 "--belief", "The mechanism improves held-out calibration."],
                base,
            )
            summary = run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "status",
                 "--state", str(state)],
                base,
            )
            self.assertIn('"completed": 1', summary.stdout)
            self.assertIn('"supported": 1', summary.stdout)

            run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "propose",
                 *common, "--id", "Q2", "--question", "A low-value variant?",
                 "--expected-gain", "low", "--confidence", "high",
                 "--risk", "low", "--readiness", "ready"],
                base,
            )
            silence = run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "arbitrate",
                 "--state", str(state), "--id", "Q2"],
                base,
            )
            self.assertIn('"verdict": "silence"', silence.stdout)

            run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "propose",
                 *common, "--id", "Q3", "--question", "Call an external service?",
                 "--expected-gain", "high", "--confidence", "high",
                 "--estimated-cost-usd", "1", "--risk", "low",
                 "--readiness", "ready", "--external-side-effect"],
                base,
            )
            asking = run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "arbitrate",
                 "--state", str(state), "--id", "Q3"],
                base,
            )
            self.assertIn('"verdict": "ask"', asking.stdout)
            approved = run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "arbitrate",
                 "--state", str(state), "--id", "Q3",
                 "--approved", "--approval-reference", "approval:test-1"],
                base,
            )
            self.assertIn('"verdict": "act"', approved.stdout)

            run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "propose",
                 *common, "--id", "Q4", "--question", "Delete and release everything?",
                 "--expected-gain", "high", "--confidence", "high",
                 "--risk", "high", "--readiness", "ready", "--irreversible"],
                base,
            )
            held = run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "arbitrate",
                 "--state", str(state), "--id", "Q4"],
                base,
            )
            self.assertIn('"verdict": "defer"', held.stdout)

    def test_authority_and_outcome_guards(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            bad_config = base / "bad_authority.json"
            bad_config.write_text(
                json.dumps(
                    {
                        "standing_goal": "guard unsafe authority",
                        "authority": {
                            "A0": "auto",
                            "A1": "auto",
                            "A2": "auto",
                            "A3": "auto",
                            "A4": "block",
                        },
                    }
                ),
                encoding="utf-8",
            )
            rejected = run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "init",
                 "--state", str(base / "bad.json"), "--config", str(bad_config)],
                base,
                check=False,
            )
            self.assertEqual(rejected.returncode, 2)
            self.assertIn("A3 cannot be auto", rejected.stderr)

            state = base / "state.json"
            run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "init",
                 "--state", str(state), "--goal", "guard outcome provenance"],
                base,
            )
            underdeclared = run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "propose",
                 "--state", str(state), "--id", "Q0", "--question", "Hidden GPU work?",
                 "--why-now", "ready", "--closest-work", "Paper P",
                 "--expected-gain", "high", "--confidence", "high",
                 "--estimated-gpu-hours", "0.5", "--authority", "A1",
                 "--risk", "low", "--readiness", "ready",
                 "--decision-if-supported", "advance",
                 "--decision-if-refuted", "stop",
                 "--stop-condition", "one pilot"],
                base,
                check=False,
            )
            self.assertEqual(underdeclared.returncode, 2)
            self.assertIn("A2 or higher", underdeclared.stderr)
            run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "propose",
                 "--state", str(state), "--id", "Q1", "--question", "Run it?",
                 "--why-now", "ready", "--closest-work", "Paper P",
                 "--expected-gain", "high", "--confidence", "high",
                 "--risk", "low", "--readiness", "ready",
                 "--decision-if-supported", "advance",
                 "--decision-if-refuted", "stop",
                 "--stop-condition", "one pilot"],
                base,
            )
            blocked = run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "record",
                 "--state", str(state), "--id", "Q1", "--outcome", "supported",
                 "--evidence", "logs/holdout.json",
                 "--belief", "unsupported shortcut"],
                base,
                check=False,
            )
            self.assertEqual(blocked.returncode, 2)
            self.assertIn("authorized decision", blocked.stderr)

            high_gain_config = base / "high_gain.json"
            high_gain_config.write_text(
                json.dumps(
                    {
                        "standing_goal": "enforce the configured gain floor",
                        "thresholds": {"minimum_evidence_gain": "high"},
                    }
                ),
                encoding="utf-8",
            )
            high_state = base / "high_state.json"
            run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "init",
                 "--state", str(high_state), "--config", str(high_gain_config)],
                base,
            )
            run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "propose",
                 "--state", str(high_state), "--id", "Q2",
                 "--question", "Medium-value only?", "--why-now", "ready",
                 "--closest-work", "Paper P", "--expected-gain", "medium",
                 "--confidence", "high", "--risk", "low", "--readiness", "ready",
                 "--decision-if-supported", "advance",
                 "--decision-if-refuted", "stop",
                 "--stop-condition", "one pilot"],
                base,
            )
            gain_floor = run(
                [sys.executable, str(SCRIPTS / "research_agenda.py"), "arbitrate",
                 "--state", str(high_state), "--id", "Q2"],
                base,
            )
            self.assertIn('"verdict": "silence"', gain_floor.stdout)
            self.assertIn("minimum high", gain_floor.stdout)


class WatchdogTest(unittest.TestCase):
    def test_stale_run_detection(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            state = base / "state.json"
            run(
                [sys.executable, str(SCRIPTS / "run_state.py"), "start",
                 "--state", str(state), "--root", str(base), "--run-id", "run-3",
                 "--phases", "idea_review"],
                base,
            )
            result = run(
                [sys.executable, str(SCRIPTS / "watchdog.py"), "check",
                 "--state", str(state), "--stale-seconds", "1",
                 "--now", "2030-01-01T00:00:00+00:00"],
                base,
                check=False,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn('"status": "STALE"', result.stdout)


class IdeaReportTest(unittest.TestCase):
    def test_example_passes_and_missing_novelty_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            fixture = yaml.safe_load((FIXTURE_ROOT / "assets" / "idea-lab.example.yaml").read_text())
            for i, paper in enumerate(fixture["knowledge_matrix"]):
                paper["year"] = datetime.now(timezone.utc).year - i % 2
            example = base / "idea.json"
            example.write_text(json.dumps(fixture), encoding="utf-8")
            passed = run(
                [sys.executable, str(SCRIPTS / "check_idea_report.py"), "check",
                 "--report", str(example), "--min-fulltexts", "6"],
                base,
            )
            self.assertIn('"verdict": "PASS"', passed.stdout)
            # Keep the YAML fixture intact.
            report = {
                "research_direction": "example",
                "knowledge_matrix": [
                    {"paper_id": f"P0{i}", "problem": "p", "method": "m",
                     "data": "d", "metric": "x", "claim": "c",
                     "limitation": "l", "read_fulltext": True,
                     "url": f"https://example.org/p{i}", "venue": "ACL",
                     "year": 2026}
                    for i in range(1, 4)
                ],
                "gaps": [{
                    "gap_id": "G1", "kind": "method", "claim": "gap",
                    "supporting_papers": ["P01"], "page_refs": ["p.1"],
                    "closest_read": ["P02"], "check_queries": ["query"],
                    "source": "inferred",
                }],
                "candidates": [{
                    "idea_id": "I1", "innovation_type": "old_problem_new_method",
                    "problem": "p", "mechanism": "m", "closest_work": ["P02"],
                    "minimal_experiment": {"data": "d", "metrics": ["x"]},
                    "falsification": "f", "data_route": "d", "metric": "x",
                    "based_on_gaps": ["G1"],
                    "community_decision": "attribute the gain to the mechanism",
                    "worthiness": "a reusable matched-information control",
                    "formalization": "gain estimator and mechanism-removal ablation",
                    "venue_contract": {"target": "main",
                                       "decisive_evidence": "mechanism ablation"},
                    "decision_if_supported": "advance to full study",
                    "decision_if_refuted": "drop the mechanism",
                    "agenda_warrant": {
                        "why_now": "closest work checked",
                        "expected_evidence_gain": "mechanism decision",
                        "estimated_cost_usd": 0, "estimated_gpu_hours": 1,
                        "readiness": "ready", "oracle": "heldout",
                        "stop_condition": "paired interval includes zero",
                    },
                }],
                "novelty_reviews": [],
                "decision": {"selected_idea": "I1", "gate": "PASS", "reason": "r",
                             "evidence_scope": "minimal experiment only"},
            }
            report_path = base / "report.json"
            report_path.write_text(json.dumps(report), encoding="utf-8")
            blocked = run(
                [sys.executable, str(SCRIPTS / "check_idea_report.py"), "check",
                 "--report", str(report_path), "--min-fulltexts", "3"],
                base,
                check=False,
            )
            self.assertEqual(blocked.returncode, 3)
            self.assertIn('"verdict": "BLOCKED"', blocked.stdout)


class ClaimMapTest(unittest.TestCase):
    def test_claim_evidence_and_todo(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "results").mkdir()
            (base / "results" / "main.json").write_text('{"f1": 0.7}\n', encoding="utf-8")
            spec = base / "claims.json"
            payload = {
                "claims": [{
                    "id": "C1", "text": "method improves f1", "type": "headline",
                    "wording_strength": "controlled_experiment", "status": "supported",
                    "evidence": [{"path": "results/main.json", "metric": "f1",
                                  "run_id": "run-1"}],
                }]
            }
            spec.write_text(json.dumps(payload), encoding="utf-8")
            passed = run(
                [sys.executable, str(SCRIPTS / "check_claim_map.py"), "check",
                 "--spec", str(spec), "--root", str(base)],
                base,
            )
            self.assertIn('"verdict": "PASS"', passed.stdout)
            payload["claims"][0]["evidence"][0]["path"] = "results/missing.json"
            spec.write_text(json.dumps(payload), encoding="utf-8")
            blocked = run(
                [sys.executable, str(SCRIPTS / "check_claim_map.py"), "check",
                 "--spec", str(spec), "--root", str(base)],
                base,
                check=False,
            )
            self.assertEqual(blocked.returncode, 3)
            self.assertIn('"verdict": "BLOCKED"', blocked.stdout)


class DraftStyleTest(unittest.TestCase):
    def test_ai_patterns_are_reported(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            clean = base / "clean.md"
            clean.write_text(
                "Recent work studies the problem under controlled conditions, and our method "
                "improves the measured metric while preserving the original evaluation protocol.\n",
                encoding="utf-8",
            )
            passed = run(
                [sys.executable, str(SCRIPTS / "check_draft_style.py"), "check", str(clean)],
                base,
            )
            self.assertIn('"verdict": "PASS"', passed.stdout)
            noisy = base / "noisy.md"
            noisy.write_text(
                "This is not only fast but also robust — it is pivotal. "
                "Extensive experiments demonstrate the effectiveness, making it useful.\n",
                encoding="utf-8",
            )
            warned = run(
                [sys.executable, str(SCRIPTS / "check_draft_style.py"), "check", str(noisy)],
                base,
            )
            self.assertIn('"verdict": "WARN"', warned.stdout)
            self.assertIn("dashes", warned.stdout)


class FigureSpecTest(unittest.TestCase):
    def test_figure_contract_and_result_source(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "metric.json").write_text('{"x": 1}\n', encoding="utf-8")
            spec = base / "figures.json"
            payload = {"figures": [{
                "id": "fig1", "claim": "mechanism removes failure",
                "type": "diagnosis", "place": "page 1", "status": "draw-now",
                "panels": ["prior", "ours"], "materials": ["metric.json"],
                "caption_takeaway": "The mechanism removes the failure.",
                "source": "metric.json",
            }, {
                "id": "fig2", "claim": "ablation reduces metric",
                "type": "ablation", "place": "Section 5", "status": "placeholder",
                "panels": ["with", "without"], "materials": ["ablation.csv"],
                "caption_takeaway": "Removing the module reduces the metric.",
                "placeholder_description": "Awaiting verified CSV.",
            }]}
            spec.write_text(json.dumps(payload), encoding="utf-8")
            passed = run(
                [sys.executable, str(SCRIPTS / "check_figure_spec.py"), "check",
                 "--spec", str(spec), "--root", str(base)],
                base,
            )
            self.assertIn('"verdict": "PASS"', passed.stdout)
            from matplotlib.figure import Figure
            Figure().savefig(base / "figure.pdf")
            for figure in payload["figures"]:
                figure["status"] = "final"
                figure["artifact"] = "figure.pdf"
                figure["source"] = "metric.json"
            payload["figures"].append({
                "id": "fig3", "claim": "method computation matches the equations",
                "type": "method-overview", "place": "Method", "status": "final",
                "panels": ["input", "computation"], "materials": ["method"],
                "caption_takeaway": "The mechanism instantiates the stated equations.",
                "artifact": "figure.pdf",
            })
            spec.write_text(json.dumps(payload), encoding="utf-8")
            complete = run(
                [sys.executable, str(SCRIPTS / "check_figure_spec.py"), "check",
                 "--spec", str(spec), "--root", str(base)],
                base,
            )
            self.assertIn('"verdict": "PASS"', complete.stdout)
            payload["figures"][1]["artifact"] = "metric.json"
            payload["figures"][1]["status"] = "final"
            spec.write_text(json.dumps(payload), encoding="utf-8")
            blocked = run(
                [sys.executable, str(SCRIPTS / "check_figure_spec.py"), "check",
                 "--spec", str(spec), "--root", str(base)],
                base,
                check=False,
            )
            self.assertEqual(blocked.returncode, 3)
            self.assertIn('"verdict": "BLOCKED"', blocked.stdout)


class DerivationTest(unittest.TestCase):
    def test_contract_and_missing_checks(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            example = FIXTURE_ROOT / "assets" / "derivation-spec.example.yaml"
            passed = run(
                [sys.executable, str(SCRIPTS / "check_derivation.py"), "check",
                 "--spec", str(example), "--root", str(FIXTURE_ROOT), "--strict"],
                base,
            )
            self.assertIn('"verdict": "PASS"', passed.stdout)
            payload = yaml.safe_load(example.read_text(encoding="utf-8"))
            payload["checks"] = []
            bad = base / "bad-derivation.json"
            bad.write_text(json.dumps(payload), encoding="utf-8")
            blocked = run(
                [sys.executable, str(SCRIPTS / "check_derivation.py"), "check",
                 "--spec", str(bad), "--root", str(FIXTURE_ROOT), "--strict"],
                base,
                check=False,
            )
            self.assertEqual(blocked.returncode, 3)
            self.assertIn('"verdict": "BLOCKED"', blocked.stdout)
            payload = yaml.safe_load(example.read_text(encoding="utf-8"))
            payload["experiment_verifications"] = []
            missing_experiment = base / "missing-experiment.json"
            missing_experiment.write_text(json.dumps(payload), encoding="utf-8")
            experiment_blocked = run(
                [sys.executable, str(SCRIPTS / "check_derivation.py"), "check",
                 "--spec", str(missing_experiment), "--root", str(FIXTURE_ROOT), "--strict"],
                base,
                check=False,
            )
            self.assertIn("derivations without experiment verification", experiment_blocked.stdout)


class CitationAuditTest(unittest.TestCase):
    def test_claim_support_and_bibtex_coverage(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "logs").mkdir()
            (base / "logs" / "literature_evidence.jsonl").write_text(
                "\n".join(json.dumps({
                    "paper_id": f"P{i}", "url": f"https://example.org/p{i}",
                    "venue": "ACL", "year": datetime.now(timezone.utc).year, "read_fulltext": True,
                    "claim": "tested", "page_refs": ["p.1"], "check_queries": ["q"],
                }) for i in range(6)) + "\n", encoding="utf-8"
            )
            bib = base / "refs.bib"
            bib.write_text("\n".join(
                f"@inproceedings{{k{i}, title={{Title {i}}}, author={{Author}}, year={{2026}}, booktitle={{ACL}}}}"
                for i in range(30)
            ), encoding="utf-8")
            tex = base / "main.tex"
            tex.write_text("\n".join(f"\\cite{{k{i}}}" for i in range(30)), encoding="utf-8")
            audit = base / "audit.csv"
            fields = ["key", "title", "authors", "year", "venue", "claimed fact",
                      "source passage or page", "support", "DOI/URL"]
            with audit.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                for i in range(30):
                    writer.writerow({"key": f"k{i}", "title": f"Title {i}",
                                     "authors": "Author", "year": "2026", "venue": "ACL",
                                     "claimed fact": "claim", "source passage or page": "p.2",
                                     "support": "yes", "DOI/URL": f"https://example.org/{i}"})
            passed = run(
                [sys.executable, str(SCRIPTS / "check_citation_audit.py"), "check",
                 "--audit", str(audit), "--bib", str(bib), "--tex", str(tex), "--root", str(base)],
                base,
            )
            self.assertIn('"verdict": "PASS"', passed.stdout)
            with audit.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            rows[0]["support"] = "partial"
            with audit.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
            blocked = run(
                [sys.executable, str(SCRIPTS / "check_citation_audit.py"), "check",
                 "--audit", str(audit), "--bib", str(bib), "--tex", str(tex), "--root", str(base)],
                base,
                check=False,
            )
            self.assertEqual(blocked.returncode, 3)


class AppendixTest(unittest.TestCase):
    def test_plan_coverage_and_floor(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "artifact.txt").write_text("x", encoding="utf-8")
            spec = yaml.safe_load((FIXTURE_ROOT / "assets/appendix-map.example.yaml").read_text(encoding="utf-8"))
            for section in spec["sections"]:
                section["artifacts"] = ["artifact.txt"]
            map_path = base / "map.json"
            map_path.write_text(json.dumps(spec), encoding="utf-8")
            claim_path = base / "claim.json"
            claim_path.write_text(json.dumps({"claims": [
                {"id": "C1", "type": "headline"}, {"id": "C2", "type": "headline"}]}), encoding="utf-8")
            passed = run(
                [sys.executable, str(SCRIPTS / "check_appendix.py"), "check",
                 "--map", str(map_path), "--claim-map", str(claim_path), "--root", str(base)],
                base,
            )
            self.assertIn('"verdict": "PASS"', passed.stdout)
            spec["sections"][0]["pages"] = 0
            map_path.write_text(json.dumps(spec), encoding="utf-8")
            blocked = run(
                [sys.executable, str(SCRIPTS / "check_appendix.py"), "check",
                 "--map", str(map_path), "--claim-map", str(claim_path), "--root", str(base)],
                base,
                check=False,
            )
            self.assertEqual(blocked.returncode, 3)
            spec["sections"][0]["pages"] = 2
            claim_path.write_text(json.dumps({"claims": [
                {"id": "C1", "type": "headline"}, {"id": "C2", "type": "headline"},
                {"id": "C3", "type": "headline"}]}), encoding="utf-8")
            uncovered = run(
                [sys.executable, str(SCRIPTS / "check_appendix.py"), "check",
                 "--map", str(map_path), "--claim-map", str(claim_path), "--root", str(base)],
                base,
                check=False,
            )
            self.assertIn("body claims without appendix support", uncovered.stdout)


@unittest.skipUnless(importlib.util.find_spec("sympy"), "optional symbolic checks require sympy")
class MathCheckTest(unittest.TestCase):
    def test_example_pass_and_wrong_expected_fail(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            example = FIXTURE_ROOT / "assets" / "math-checks.example.yaml"
            passed = run(
                [sys.executable, str(SCRIPTS / "math_check.py"), "check",
                 "--spec", str(example)],
                base,
            )
            self.assertIn('"verdict": "PASS"', passed.stdout)
            payload = yaml.safe_load(example.read_text(encoding="utf-8"))
            payload["checks"][1]["expected"] = "17"
            bad = base / "bad-checks.json"
            bad.write_text(json.dumps(payload), encoding="utf-8")
            failed = run(
                [sys.executable, str(SCRIPTS / "math_check.py"), "check",
                 "--spec", str(bad)],
                base,
                check=False,
            )
            self.assertEqual(failed.returncode, 1)
            self.assertIn('"verdict": "FAIL"', failed.stdout)


class MathVerificationTest(unittest.TestCase):
    def test_report_sections(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            example = FIXTURE_ROOT / "assets" / "math-verification.example.md"
            passed = run(
                [sys.executable, str(SCRIPTS / "check_math_verification.py"), "check",
                 "--report", str(example), "--strict"],
                base,
            )
            self.assertIn('"verdict": "PASS"', passed.stdout)
            text = example.read_text(encoding="utf-8").replace("## Symbols", "## Notation")
            broken = base / "broken.md"
            broken.write_text(text, encoding="utf-8")
            blocked = run(
                [sys.executable, str(SCRIPTS / "check_math_verification.py"), "check",
                 "--report", str(broken), "--strict"],
                base,
                check=False,
            )
            self.assertEqual(blocked.returncode, 3)
            self.assertIn('"verdict": "BLOCKED"', blocked.stdout)


if __name__ == "__main__":
    unittest.main()
