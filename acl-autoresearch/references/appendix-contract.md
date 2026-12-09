# Appendix Contract (evidence-driven, no page floor)

Read in Phase 2 when planning the appendix and in Phase 6 when auditing it. The
appendix is supplementary evidence for the working paper’s main body, not a second
paper and not padding. ARR imposes no minimum appendix length, and this project
does not impose one either. Every appendix section must support a named body
claim or a concrete reproducibility/ethics requirement. Delete material that
does not.

## 1. Claim-linked blueprint

Every appendix section declares the body claim it supports (`supports`), the body
section it backs (`body_ref`), a page budget, a kind, and real artifact paths.
`logs/appendix_map.json` is the machine-checkable plan; validate it with
`scripts/check_appendix.py`.

Use only the sections that the evidence needs:

| Kind | Typical content |
| --- | --- |
| `derivation` | Full proofs, algebra, bounds, counterexamples |
| `experiments` | Extra ablations, seeds, robustness, per-slice results |
| `data` | Schema, acquisition, filtering counts, license, leakage, annotation |
| `reproducibility` | Hyperparameters, configs, commands, environment, compute log |
| `error_analysis` / `qualitative` | Error taxonomy and cases referenced from the body |
| `prompts` | Prompt templates and adjudication examples |
| `ethics` | Release constraints and ethics detail not needed in the body |

Required kinds depend on the contribution: `experiments` and `reproducibility`
when the paper reports empirical results or code; `data` when the paper
introduces or curates data; `derivation` when the paper makes a formal or
theory claim. Omit a kind that has no claim or artifact behind it. The page
budget is a planning estimate, not a quota and not a floor.

If a project needs a hard kind requirement, list it in `required_kinds` in the
appendix map. The gate enforces only the kinds declared there; it does not force
every paper to include an experiments, data, or derivation section.

## 2. How it supports novelty, method, and conclusion

- Novelty: the appendix gives the full derivation or decisive ablation behind a
  body claim that a reviewer can re-run.
- Method: it ties equations to code, configuration, and prompts so the method is
  reproducible rather than asserted.
- Conclusion: it supplies uncertainty, failure cases, and data/license reality
  behind the claim boundary.
- Every headline claim in `logs/claim_map.yaml` must appear in at least one
  appendix section's `supports`. An appendix section with no claim link is
  padding and fails the plan gate.

## 3. Pipeline integration

```text
Phase 1  idea gate fixes headline claims (claim_map)
Phase 2  write logs/appendix_map.json from claim_map; check_appendix (plan)
Phase 3  experiments emit the artifacts referenced by the appendix
Phase 4  appendix tables/figures generated from the same result files
Phase 5  write appendix sections one at a time; record in section ledger; compile
Phase 6  audit the actual appendix boundary and claim coverage
```

The appendix plan is written before drafting, so the body and appendix are
designed together. The final gate refuses a paper whose appendix plan leaves a
headline claim unsupported; it does not reward a longer appendix.

## 4. Fail-closed rules

- every section has a positive page estimate, a body_ref, at least one supported
  claim, and existing artifacts;
- required kinds are present when their claims exist;
- every headline claim is covered;
- the compiled appendix starts after References;
- no minimum appendix page count is enforced;
- no new headline claim or essential method definition lives only in the
  appendix;
- repeated prompts, raw per-item ledgers, and review-process notes are removed
  from the PDF unless a reviewer needs them, with the full files kept in the
  artifact.

At full delivery, `check_arr_readiness.py` runs this check against the compiled appendix and reopens `logs/appendix_map.json` and the working claim map when present. The receipt records the map hash and errors. A paper without an appendix records `NOT_APPLICABLE`. Page-only and editorial checks leave the appendix evidence verdict unassessed.
