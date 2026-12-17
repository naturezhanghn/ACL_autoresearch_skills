# ACL Research Orchestrator

`scripts/acl_orchestrator.py` classifies the goal, proposes a pipeline, records
each outcome and tracks remaining evidence. It coordinates the work. Separate
tools run experiments, edit code and check the manuscript.

## ACL Archetypes

| Archetype | Trigger examples | Pipeline |
|---|---|---|
| `idea-to-paper` | new idea, research plan, full paper | idea_review → data_gate → pilot → experiment → analysis → figures → writing → paper_gate → citation_audit → independent_review → arr_readiness |
| `pilot` | feasibility, smoke test | data_gate → pilot → experiment → analysis |
| `baseline-repro` | reproduce baseline, replication | baseline → debug → fix → regression → experiment |
| `experiment-blocked` | failing experiment, bug, crash | debug → fix → regression → experiment → analysis |
| `paper-ready` | turn results into paper, mock review | paper_gate → citation_audit → independent_review → arr_readiness |
| `citation-audit` | references, BibTeX, claim support | citation_audit → paper_gate → independent_review → arr_readiness |
| `submission-ready` | ARR, camera-ready, readiness | paper_gate → citation_audit → arr_readiness |

`idea_review` and `data_gate` are human gates. The `arr_readiness` hop is a
read-only readiness report: it requires exactly eight body pages before
References for a long paper (four for a short paper), the ARR compliance report, the Responsible NLP
checklist, citation audit, AI disclosure, anonymity check, and
service-contributor plan. Its receipt is `logs/arr_readiness.json` and its
author-facing report is `reviews/arr_readiness.md`. It tells the author either
“ready to take to ARR” or “continue revising.” It never submits, uploads, or
contacts OpenReview/ARR.

`program-driven` is not a separate pipeline archetype. It is an execution mode
of the `experiment` hop, configured with
`assets/program-driven-contract.example.yaml`; the normal `analysis`,
`paper_gate`, `citation_audit`, `independent_review`, and `arr_readiness` hops
remain in force.

For every pipeline that reaches `arr_readiness` (`idea-to-paper`,
`paper-ready`, `citation-audit`, and `submission-ready`), acceptance must be
linked to deterministic gate receipts rather than prose alone. The hop log records reported progress. Use `scripts/run_state.py` to check applicable phase receipts and accept the phase. At delivery, match the full ARR receipt to the working PDF. A gate receipt records contract integrity and
evidence provenance; it is not a scientific acceptance decision.

## Commands

`init_idea_run.py` creates `logs/stats_location.json`. Its presence automatically
enables receipt checks on initialized projects. For another project use
`acl_orchestrator.py init --check-gates` with the other initialization arguments.
Progress at the idea, pilot, experiment, figure, paper and citation steps is then
checked against the applicable stage evidence. A registered managed training plan
requires its pilot before advancing and its measured job ledger at the experiment
step. Analysis and writing on the full idea route recheck the current scientific
record. For an uninitialized standalone routing exercise explicitly distinguish
planned progress from verified work.

```bash
python3 scripts/acl_orchestrator.py plan \
  --goal "turn the calibration idea into an ACL long paper" \
  --success-predicate "held-out evidence and all paper gates recorded"

python3 scripts/acl_orchestrator.py init \
  --contract logs/contract_snapshot.json \
  --idea-dir /path/to/idea \
  --success-predicate "held-out evidence and all paper gates recorded" \
  --state logs/orchestrator-state.json

python3 scripts/acl_orchestrator.py next-hop --state logs/orchestrator-state.json
```

After completing one hop:

```bash
python3 scripts/acl_orchestrator.py record \
  --state logs/orchestrator-state.json \
  --outcome progressed \
  --units-remaining 8 \
  --artifact logs/idea_review_round_1.md \
  --notes "closest-work boundary and pilot route accepted"
```

At `independent_review` the same `record` command reads the numbered decisions from the project’s `reviews/` directory. `REVISE` reopens the earliest affected phase and its successors. A method correction goes through the pilot and experiment again. The handoff lists open findings and their closure criteria. `BLOCKED` records the missing evidence. Follow the [review feedback protocol](react-and-review.md) before recording the next round. At `arr_readiness`, `record` checks the final receipt against the current manuscript and PDF.

Use `--pending-verify` when a high-impact metric result has only passed the
search signal. The next hop becomes `verify`. Clear it with
`--verify-complete` only after held-out/adversarial evidence is recorded.

```bash
python3 scripts/acl_orchestrator.py record \
  --state logs/orchestrator-state.json \
  --hop verify \
  --outcome progressed \
  --verify-complete \
  --units-remaining 5 \
  --artifact logs/holdout.json
```

When a `success_predicate` exists, the pipeline cannot enter `DONE` while its
`predicate_status` is still `pending` or `not_met`. Record a positive predicate
check with:

```bash
python3 scripts/acl_orchestrator.py record \
  --state logs/orchestrator-state.json \
  --hop verify \
  --outcome progressed \
  --units-remaining 0 \
  --verify-complete \
  --predicate-met \
  --artifact logs/holdout.json
```

```bash
python3 scripts/acl_orchestrator.py verdict --state logs/orchestrator-state.json
python3 scripts/acl_orchestrator.py status --state logs/orchestrator-state.json
```

## Units Remaining

`units_remaining` is a progress counter, not the paper's quality score. One
reasonable counting policy is:

- missing required baseline, ablation, or derivation verification: +1 each;
- missing required result table/figure: +1 each;
- unresolved claim-to-source citation: +1 each;
- failed ARR readiness check: +1 each;
- missing held-out verification: +1.

Do not optimize this number directly. Update it only after inspecting artifacts.
A sudden drop without artifacts is a red flag.

The state also carries `success_predicate`, `predicate_status`,
`pending_verify`, checkpoint files, and a sibling `handoff.json`.
`handoff.json` is the machine-readable seam for the next command; downstream
stages should read it instead of reconstructing context from chat history.

## Plateau and Fork

If the last five numeric units are flat or worse, `verdict` returns `FORK`.
After two fork rounds without progress, it returns `PLATEAU`. Repeated
`unknown` values return `BLOCKED`. The hard cycle ceiling defaults to 50.

`FORK` is a request to use `references/worktree-lab.md`. It is not permission to
merge branches or push them.

## Stop States

- `DONE`: all planned hops have recorded progress and the remaining unit count is zero; verify the underlying receipts separately;
- `VERIFY`: independent acceptance is still pending;
- `FORK`: one fork-and-flush round is allowed;
- `PLATEAU`: stop and report the unresolved gaps;
- `BLOCKED`: malformed/unknown state or no viable next hop;
- `CEILING`: cycle budget exhausted.

`DONE` is not a submission decision. The terminal `arr_readiness` report tells
the author whether the paper can be taken to ARR or must continue revising.
Final submission still requires the author to complete the live ARR checklist
and decide whether to submit.

`plan` is a dry-run and writes no state. `init` is the point at which the
user-confirmed pipeline and success predicate become durable.
