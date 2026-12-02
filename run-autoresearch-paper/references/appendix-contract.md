# Appendix Contract (>=12 pages supporting the body)

Read in Phase 2 when planning the appendix and in Phase 6 when auditing it. The
appendix is supplementary evidence for the 8-page body, not a second paper and
not padding. ARR imposes no minimum appendix length; the >=12-page floor is this
project's delivery requirement.

## 1. Claim-linked blueprint

Every appendix section declares the body claim it supports (`supports`), the body
section it backs (`body_ref`), a page budget, a kind, and real artifact paths.
`logs/appendix_map.json` is the machine-checkable plan; validate it with
`scripts/check_appendix.py`.

Default 12-page floor (adjust per paper type, never below the floor):

| Id | Kind | Pages | Supports | Content |
| --- | --- | ---: | --- | --- |
| A | derivation | 2 | method/theory claims | full proofs, algebra, bounds, counterexamples |
| B | experiments | 3 | main-result/mechanism claims | extra ablations, seeds, robustness, per-slice |
| C | data | 2 | resource/data claims | schema, acquisition, filtering counts, license, leakage, annotation |
| D | reproducibility | 1 | setup claims | hyperparameters, configs, commands, environment, compute log |
| E | error_analysis | 2 | analysis claims | error taxonomy, qualitative cases referenced from body |
| F | prompts | 2 | implementation/ethics claims | prompt templates, adjudication examples, release constraints |

For a method-plus-resource paper, use this expanded allocation when the
evidence requires it: A formal task and derivations (2 pages), B data
acquisition/provenance/leakage (2), C full protocol and extended results (2), D
mechanism ablations and falsification tests (2), E error analysis and
qualitative cases (1), F reproducibility/compute/artifact manifest (1), and G
citation/ethics/release templates (2). The declared budget is a plan, not proof
that pages contain evidence.

Required kinds: `derivation`, `experiments`, `data`, `reproducibility`. A resource
paper may grow C/E and shrink A; a theory paper may grow A and shrink C. The gate
checks the floor and claim coverage, not a fixed template.

## 2. How it supports novelty, method, and conclusion

- Novelty: section A gives the full derivation behind the new construct/method;
  section B gives the decisive comparison and mechanism ablation that a reviewer
  can re-run. The body states the claim; the appendix makes it inspectable.
- Method: sections A/D/F tie each equation to code, configuration, and prompts,
  so the method is reproducible rather than asserted.
- Conclusion: sections B/E supply the uncertainty and failure cases that bound the
  conclusion; section C supplies the data/license reality behind any release claim.
- Coverage rule: every headline claim in `logs/claim_map.yaml` must appear in at
  least one appendix section's `supports`. An appendix section with no claim link
  is padding and fails the gate.

## 3. Pipeline integration

```text
Phase 1  idea gate fixes headline claims (claim_map)
Phase 2  write logs/appendix_map.json from claim_map; check_appendix (plan)
Phase 3  experiments emit the artifacts referenced by sections B/E
Phase 4  appendix tables/figures generated from the same result files
Phase 5  write appendix sections one at a time; record in section ledger; compile
Phase 6  audit_snapshot --strict reads actual appendix pages;
         check_appendix --pdf paper/main.pdf cross-checks plan vs compiled PDF
```

The appendix plan is written before drafting, so the body and appendix are designed
together. The final gate refuses a paper whose compiled appendix is shorter than the
floor or whose plan leaves a headline claim unsupported.

## 4. Fail-closed rules

- page budget sum >= min_pages (default 12);
- every section has a positive page budget, a body_ref, >=1 supported claim, and
  existing artifacts;
- required kinds present;
- every headline claim covered;
- compiled appendix pages >= min_pages, measured from `--pdf` rather than a
  handwritten number;
- no new headline claim or essential method definition lives only in the appendix.
