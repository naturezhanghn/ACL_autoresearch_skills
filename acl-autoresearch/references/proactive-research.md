# Proactive Research Control Plane

Use this optional layer when a run spans several sessions, several candidate
questions, or multiple resources competing for the same budget. It is not a
second paper pipeline and it does not authorize external actions.

## Principle

Autonomy is the authority granted to execute. Proactiveness is the capacity to
notice a valuable question, propose an action, and decide whether acting now is
warranted. A ranked idea is not permission to run it.

## Four Arbitration Questions

Before a new experiment, dataset build, or claim enters the workflow, ask:

1. **Confidence**: Is the gap real and has the closest work been checked?
2. **Value**: Will the result change a research decision enough to justify the
   data, GPU, money, and human review?
3. **Timing**: Are the data, metric, baseline, and pilot ready now?
4. **Risk and reversibility**: Is the action licensed, safe, within budget, and
   recoverable? Which authority level applies?

If both a positive and a negative result leave the next research decision
unchanged, prefer `silence` over an unnecessary experiment.

## Decision Vocabulary

```text
act       execute inside the current authority
prepare   run a bounded pilot or reversible preparation
ask       request information, permission, or an approval reference
defer     wait for readiness, budget, or policy
silence   record that the candidate is not worth pursuing now
abort     terminate the branch
```

## Authority Matrix

| Level | Scope | Default |
| --- | --- | --- |
| A0 | read-only inspection | auto |
| A1 | reversible local edits and drafts | auto |
| A2 | approved-budget local compute and data preparation | auto within gates |
| A3 | external message, paid API, restricted download, Git push | explicit approval |
| A4 | deletion, overwrite, public release, submission | hard human gate |

The helper never executes A3/A4 actions. It can record an A3 authorization with
its approval reference. A4 stays blocked inside the helper; the actual action
must be performed by a human outside the workflow.

## State Contract

`logs/research_state.json` contains:

- standing goal;
- registered oracles and their reliability;
- agenda items with question, closest work, expected gain, cost, readiness,
  authority, stop condition, and decision branches;
- decision records with gates and reasons;
- outcomes with saved evidence and actual cost;
- belief updates with supported, refuted, or unresolved status.

The file must be sufficient for a fresh session to answer: what are we trying
to learn, what is already known, what failed, what is waiting for approval, and
what should not be run.

## Commands

See `references/run-control.md` for the full CLI example. The minimal cycle is:

```text
init -> propose -> arbitrate -> run only if authorized -> record -> status
```

Use `--approved --approval-reference <id>` only when the user or an authorized
reviewer has actually approved an A3 action. Never infer approval from silence.

## Metrics

When evaluating the research harness itself, report mechanism-level signals
with their raw logs:

- agenda candidates rejected for low evidence gain;
- experiments that changed a belief versus experiments that changed nothing;
- false-start rate after a decision to act;
- correct-silence rate, using a pre-defined adjudication rule;
- actual GPU and money cost per supported or refuted claim;
- recovery cost after a failed branch;
- authority violations and approval references.

Do not invent a single “proactivity score” and do not put these harness metrics
into a paper unless the paper itself evaluates AutoResearch.

## Boundary

This layer is for research judgment, not user-experience measurement. It does
not add HCI questionnaires, a generic autonomous agent loop, or automatic
submission. Existing `run_state.py`, `budget_guard.py`, `experiment_integrity.py`,
and the ACL paper gates remain authoritative.
