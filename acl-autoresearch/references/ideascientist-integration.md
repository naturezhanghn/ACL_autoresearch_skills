# IdeaScientist integration

This integration resolves an underspecified input into a researchable ACL idea. It
uses the open-source IdeaScientist harness for staged gap finding, cross-domain
mechanism transfer, adversarial review, and report writing. The harness is an
ideation proposal generator. It is not a novelty oracle, a citation verifier, or
evidence that a proposal deserves an ACL paper.

## Input resolution

Classify the user input before Phase 0:

| Input | Required action | Output |
|---|---|---|
| complete idea | audit it against the ACL idea/data gate | `logs/idea_resolution/input_classification.json` |
| rough or incomplete idea | preserve the intent, fill missing problem, gap, mechanism, data, metric, and falsification fields | `logs/idea_resolution/normalized_idea.md` |
| topic or direction only | run IdeaScientist and generate a bounded candidate portfolio | `logs/idea_resolution/ideascientist_run/` and `candidates.jsonl` |

The bridge must select one candidate only after the ordinary ACL gates pass. It
must retain rejected candidates and their reasons so the final idea is not
selected from an invisible search.

## What is borrowed from IdeaScientist

Use the five-role separation described by the upstream project:

1. a gap finder searches same-problem methodological gaps;
2. an innovator searches for a transferable mechanism from another problem setting;
3. a report writer turns the surviving intuition into a structured proposal;
4. a paper reader supplies focused full-text digests;
5. an adversarial reviewer searches for collision papers and transfer failures.

The upstream results-masked vault is useful for ideation because it separates
proposed mechanisms from reported outcomes. If the vault is unavailable, use the
bridge's configured OpenAI-compatible retrieval provider or the local literature
index. Do not treat an abstract-only result as a full-text reading record.

## Required bridge artifacts

The bridge writes:

```text
logs/idea_resolution/
  input_classification.json
  problem.md
  ideascientist_run/          # upstream run, when used
  candidates.jsonl            # all candidates, including rejected ones
  selected_candidate.json
  normalized_idea.md
  provider_resolution.json    # sanitized, no keys
  bridge_report.json
```

`selected_candidate.json` must contain the ACL candidate fields `problem`,
`mechanism`, `closest_work`, `data_route`, `metric`, `minimal_experiment`,
`falsification`, `community_decision`, `worthiness`, `venue_contract`,
`formalization`, `decision_if_supported`, `decision_if_refuted`, and
`agenda_warrant`. A candidate is not selected when any field is missing.

## Evidence handoff

After the bridge, run the normal Idea Lab again. Importing a candidate never
waives the following checks:

- six distinct full texts with stable identifiers and page-level evidence under
  the default profile, including four from the current or previous calendar year
- at least one evidenced gap with a rival explanation and distinguishing predictions
- a closest-work collision search and an independent adversarial review;
- a community decision that changes if the claim is supported or refuted;
- a precise task, estimator or mathematical statement appropriate to the contribution
- a data route, metric, minimal falsification experiment, and stop condition.

The bridge's score, reward, or `survive` label is a routing signal only. The
selected idea enters pilot only after `check_idea_report.py` and the strict ACL
quality gate pass.

## Provider and local-weight routing

Resolve providers at run time from a project-local routing file or environment
variables. Never place keys in prompts, source files, logs, reports, or Git.
For a local checkpoint, start an OpenAI-compatible server and pass its endpoint
to the bridge. A filesystem path alone is not a chat endpoint.

Recommended roles are:

- ideation and structured proposal: a strong reasoning/chat endpoint;
- independent review: a different provider family or an independently served
  local model;
- retrieval embeddings: a local embedding checkpoint through a compatible
  embedding server;
- reranking: a local reranker checkpoint when the index supports it;
- figures: the configured image endpoint, with an editable vector fallback.

Record only provider name, model identifier, endpoint hostname, checkpoint
identifier, and capability probe results. Record the exact checkpoint path and
hash in a private run manifest only when the user explicitly requests it.

## Upstream provenance

The integration is based on `jiarui-liu/IdeaScientist` at the revision recorded
by the run's provider/provenance manifest. It uses the upstream harness as an
optional dependency and does not copy its training data or claim its evaluation
results. The upstream project is licensed CC BY-NC 4.0. Check license and
redistribution constraints before packaging its code or vault with an artifact.

Use [the bridge CLI](../scripts/ideascientist_bridge.py) to classify the input and save its handoff. A complete idea uses the local path; external topic generation requires a configured IdeaScientist checkout.
