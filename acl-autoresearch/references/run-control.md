# Research Run Control

Read this before starting a long ACL research run, resuming after a failure,
or accepting a phase as complete.

This control plane addresses the failure modes that large autonomous research
harnesses repeatedly encounter: silent stage skipping, self-reviewed “done”
artifacts, fake or proxy ground truth, provider/CLI drift, runaway cost,
long-running stalls, and output overwrites.

## 1. Two Different Completion States

Every phase has one of these states:

```text
pending → running → evidence_done → done → accepted
A failed check leaves the phase open for repair. Record skipped for an inapplicable phase.
```

- `done`: the executor finished writing the declared artifact.
- `evidence_done`: required gate receipts exist, but the independent or human
  verdict is not yet recorded.
- `accepted`: an independent, deterministic, or human gate accepted it.
- `failed` / `blocked`: the phase did not complete, or its evidence is invalid.
- `skipped`: the phase does not apply to this run.

`done` is an execution fact. It is not a quality verdict.

`accepted` requires:

- a non-empty `verdict_id`;
- a named reviewer or verifier;
- `reviewer_kind` in `cross_family`, `deterministic`, or `human`;
- an inspectable artifact or trace.

`run_state.py` separates artifact completion from gate completion. Use `set
--status evidence_done` with the phase artifact, then `check-gates` to validate the
required receipts and advance `evidence_done → done`. Only then can `accept`
record the required verdict. It rejects a missing/failing gate, a receipt whose
`main.tex` hash is stale, or acceptance of a later phase before its predecessors
are complete.
These receipts establish that a check ran; they do not replace scientific review.

A same-family model may generate a provisional review, but it cannot mark a
phase `accepted`. If no independent reviewer is available, leave the phase
`done` and record the blocker.

## 2. Resumable State

Use `scripts/run_state.py`:

```bash
python3 scripts/run_state.py start \
  --state logs/runs/run-001.json \
  --root . \
  --run-id run-001 \
  --phases "idea_review,data_gate,pilot,experiment,analysis,figures,writing,paper_gate,citation_audit,independent_review,arr_readiness"
```

At `figures`, set each delivered figure to `final` and run `check_figure_spec.py` to write `logs/figure_gate.json`. After writing and compiling, run `check_acl_quality.py --idea-dir . --output logs/paper_quality.json` using the installed script path from the idea directory. This pre-review check precedes citation audit and mock review. Reserve the strict portfolio snapshot for completed projects.

Record execution:

```bash
python3 scripts/run_state.py set \
  --state logs/runs/run-001.json \
  --phase idea_review \
  --status evidence_done \
  --artifact logs/idea_review_round_1.md
```

Run `check-gates --state logs/runs/run-001.json --phase idea_review` with the same script. Record acceptance after the check passes:

```bash
python3 scripts/run_state.py accept \
  --state logs/runs/run-001.json \
  --phase idea_review \
  --verdict-id "trace:idea-review-001" \
  --reviewer "hardened-reviewer" \
  --reviewer-kind cross_family \
  --trace logs/traces/idea-review-001.json
```

Resume at the first non-terminal phase:

```bash
python3 scripts/run_state.py resume --state logs/runs/run-001.json
```

A phase that is `done` but not `accepted` must be audited again on resume; it
must never be silently carried forward.

## 2.1 Action Authority and Proactive Decisions

Autonomy is not a single switch. Classify every proposed research action by
its external effect and reversibility before deciding whether to continue.

| Level | Examples | Default policy |
| --- | --- | --- |
| A0 | read local files, inspect public metadata, read-only analysis | auto |
| A1 | create scratch files, drafts, reversible local edits | auto |
| A2 | data preparation and GPU experiments inside an approved budget | auto, subject to budget and data gates |
| A3 | paid API, restricted-data download, external message, Git push | explicit approval and an approval reference |
| A4 | deletion, overwrite, public release, submission, external commitment | hard human gate; never auto-approved |

`research_agenda.py` records the proposed action, passes it through value,
confidence, timing, budget, risk, and authority checks, and returns one of:

```text
act       execute inside the current authority
prepare   run only a bounded pilot or reversible preparation
ask       request information, permission, or an explicit approval reference
defer     hold until a readiness or policy condition changes
silence   do not add the experiment or claim; record why it was not worth doing
abort     terminate the research branch
```

`silence` is a successful calibrated decision when a candidate has low expected
evidence gain. Do not convert it into an experiment merely to keep the pipeline
busy. A ranked agenda item is never permission to act.

Use durable state and the agenda helper when a run spans multiple sessions or
when several experiments compete for the same budget:

```bash
python3 scripts/research_agenda.py init \
  --state logs/research_state.json \
  --config assets/research-agenda.example.yaml \
  --goal "produce a defensible ACL long paper"

python3 scripts/research_agenda.py propose \
  --state logs/research_state.json \
  --id Q1 \
  --question "Does the mechanism improve held-out calibration?" \
  --why-now "The closest-work check is complete and the test split is frozen." \
  --closest-work "Primary paper P; remaining difference is the matched-budget test." \
  --expected-gain high \
  --confidence medium \
  --estimated-gpu-hours 0.5 \
  --risk low \
  --readiness ready \
  --oracle heldout_eval \
  --decision-if-supported "Advance the mechanism to the full study." \
  --decision-if-refuted "Drop the mechanism and keep the diagnostic analysis." \
  --stop-condition "Stop after two matched-budget seeds if the confidence interval crosses zero."

python3 scripts/research_agenda.py arbitrate \
  --state logs/research_state.json \
  --id Q1

python3 scripts/research_agenda.py record \
  --state logs/research_state.json \
  --id Q1 \
  --outcome supported \
  --evidence logs/holdout.json \
  --belief "The mechanism improves held-out calibration under the frozen protocol."
```

The action matrix complements the existing `auto_proceed` checkpoint policy.
`auto_proceed` never authorizes A3/A4 actions by silence.

## 3. Stage Evidence Gate

Create an append-only `logs/stage_evidence.jsonl`:

```bash
python3 scripts/stage_gate.py record \
  --evidence logs/stage_evidence.jsonl \
  --phase idea_review \
  --artifact logs/idea_review_round_1.md \
  --verdict PASS \
  --reviewer "hardened-reviewer" \
  --reviewer-kind cross_family \
  --verdict-id "trace:idea-review-001"
```

Check the whole run:

```bash
python3 scripts/stage_gate.py check \
  --state logs/runs/run-001.json \
  --evidence logs/stage_evidence.jsonl \
  --review-phases "idea_review,independent_review"
```

A missing evidence record, missing artifact, unknown phase, or non-passing
verdict produces `BLOCKED`. A complete-looking report cannot override this
gate.

## 4. Non-Blocking and Blocking Checkpoints

The default is `auto_proceed: true`. In this mode, a normal selection checkpoint
is informational:

```text
report the selected option
record it
continue in the same turn
```

Never implement auto-proceed as “ask, then continue if the user is silent.”
A turn that ends cannot be resumed by silence.

Only explicit blocking checkpoints may stop the run:

- budget would be exceeded;
- ethics or data-license decision is unresolved;
- an irreversible action would occur;
- the user explicitly requested a blocking checkpoint.

These are recorded by `run_state.py start --blocking-checkpoints`.

## 5. Experiment Integrity Gate

`scripts/experiment_integrity.py` checks a small integrity specification before
results can become paper evidence:

```yaml
eval_script: code/evaluate.py
split_file: data/splits.json
ground_truth:
  source_type: dataset_label
  path: data/test.jsonl
  field: label
metrics:
  - name: macro_f1
    result_file: results/main.json
    json_path: macro_f1
```

Rules:

- `dataset_label`, `real_gt`, and `human_annotation` are valid GT sources.
- `model_output`, `prediction`, `pseudo_gt`, and reference-model outputs are
  blocked as GT.
- `synthetic_proxy` is allowed only when explicitly labeled and justified; it
  is not GT fidelity.
- Result files and metric paths must exist and contain finite values.
- Metric names should appear in the evaluation script; missing references are
  warnings unless the eval is dynamically wired and can be verified otherwise.

This gate is advisory only when it is not invoked. When required by the run
contract, `BLOCKED` prevents the results from entering the paper.

## 6. Provider Capability Probe

Do not silently fall back to a default provider or expensive reviewer model.
Validate the provider contract first:

```bash
python3 scripts/provider_probe.py check \
  --config providers.yaml \
  --output logs/provider_capabilities.json
```

Static checks validate provider type, URL, model, environment-variable key, and
required capabilities. `--live` sends a minimal chat/JSON probe and may consume
tokens. Use it only when the user or run budget permits.

If a required provider or JSON/tool capability is unavailable, the run is
`BLOCKED`; do not silently switch providers.

## 7. Budget Guard

Keep a budget:

```yaml
max_total_tokens: 40000000
max_cost_usd: 100
max_gpu_hours: 80
max_reviewer_calls: 12
warn_fraction: 0.8
```

Check it against a usage file:

```bash
python3 scripts/budget_guard.py check \
  --budget budget.yaml \
  --usage logs/usage.json \
  --output logs/budget_report.json
```

`WARN` at the configured fraction, `BLOCKED` after the limit. A budget report
is an execution constraint, not a paper-quality judgment.

## 8. Watchdog

Long runs need a heartbeat:

```bash
python3 scripts/run_state.py heartbeat --state logs/runs/run-001.json
python3 scripts/watchdog.py check \
  --state logs/runs/run-001.json \
  --stale-seconds 1800
```

`STALE` means “wake or inspect the run.” It never means “the work is good” or
“the work is bad.” A watchdog may nudge a stalled process, but it cannot accept
a phase.

## 9. Routing and Skill Surface

Keep this ACL workflow as one owning skill with local references and scripts.
Do not split every stage into a separately discoverable skill merely to imitate
a large command catalog.

- The main workflow entry may be implicitly discoverable.
- Stage helpers are scripts/references inside this skill.
- If future stages become separate skills, specialized workflow-only stages
  should be explicit-only via `agents/openai.yaml`.

This preserves routing clarity and avoids accidental expensive reviewer calls.

## 10. Prose Boundary

Integrity messages, rejected claims, provisional verdicts, and budget warnings
belong in logs and gate artifacts. Do not copy them into every paragraph of the
paper. Final prose follows `references/prose-quality.md`: state the actual
scope and required Limitations once, not a defensive disclaimer after every
section.
