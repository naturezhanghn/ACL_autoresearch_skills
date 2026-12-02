# Section-by-Section ACL Authoring Contract

Use this reference whenever a paper is written or substantially revised. It prevents a
single-shot manuscript from becoming a smooth narrative disconnected from the evidence.

## 1. Canonical Eight-Part Shape

For a standard ACL long paper, plan the following eight parts. The first six are content
sections; References and Appendix are supporting parts. The word ranges are planning
targets for an approximately 8-page body, not a substitute for the current official
template and page limit.

| Part | Target | Required job |
| --- | ---: | --- |
| Abstract | 150–250 words | Context, core method, validated headline result, bounded implication |
| Introduction | 800–1,000 words | Motivation, concrete gap, proposed route, about three contributions |
| Related Work | 500–700 words | Thematic clusters of recent work and essential differences from closest work |
| Method | 1,000–1,500 words | Formal task, architecture, modules, algorithm, equations, framework figure |
| Experiments | 1,000–1,500 words | Data counts/splits, baselines, metrics, main results, ablations, error analysis |
| Conclusion | 150–200 words | Supported summary, limitations or future direction without new results |
| References | 30–50 verified entries | Metadata and claim-to-source support checked one by one |
| Appendix | as needed | Extra results, prompts, derivations, reproduction details; after references |

The body must remain within the current official ACL page limit. Limitations is a
required section after the conclusion and before references. Ethical considerations may
follow Limitations.

## 2. Never Write the Whole Paper in One Pass

Do not emit all sections in one model response and then retrofit evidence. Build the
paper as an integration of independently reviewed sections:

```text
paper outline
→ one section or subsection
→ outline/claims
→ draft only that unit
→ evidence/table/figure check
→ citation check
→ word count and scope check
→ prose/humanization pass
→ integrate
→ compile and inspect affected pages
→ next section
```

“Write the paper” means execute this loop until all required units are integrated. It
does not mean one-shot generation.

## 3. Required Unit Loop

For each section and each subsection, preserve a small `logs/section_authoring.jsonl`
record with:

```json
{
  "unit": "Method / structured retrieval",
  "target_words": [250, 450],
  "claim_ids": ["C2"],
  "evidence_ids": ["table3", "fig4", "run_017"],
  "status": "draft|revise|pass",
  "revision": "what changed",
  "word_count": 0,
  "open_issues": []
}
```

### Step A: Outline the unit

State:

- the exact question answered by this subsection;
- the claims it is allowed to make;
- the data/table/figure/run/citation IDs that support those claims;
- the boundary or failure condition that must remain visible.

If the unit has no claim-evidence mapping, do not draft prose yet.

### Step B: Draft only that unit

Write the smallest coherent section or subsection. Do not create the Abstract,
Introduction, Method, Experiments, and Conclusion in the same response. Preserve the
paper's current terminology, variable names, counts, and result precision.

### Step C: Evidence pass

Check every number, equation, dataset count, split, metric, table, and figure against
the saved artifacts. For a Method subsection, verify that its algorithm and symbols
match the code and framework figure. For an Experiments subsection, verify that each
row comes from the same final run and evaluation definition.

### Step D: Citation pass

Match each citation to the exact claim it supports. A metadata-complete citation is not
enough. Replace or remove unsupported citations. Do not invent a plausible reference to
complete a sentence.

### Step E: Word and scope pass

Count words for the unit, not only the full paper. Merge repetitive caveats, delete
empty throat-clearing, and keep only limitations that change interpretation or are
required by the venue. If the unit exceeds its budget, compress evidence-preserving
content first; do not remove a load-bearing result.

### Step F: Prose and claim pass

Apply `prose-quality.md`: direct problem → mechanism → evidence → implication; no
imagined reviewer dialogue, no repeated self-audit, no unsupported SOTA, no “not X but
Y” filler, no decorative bold lists, and no reflexive self-weakening. Preserve
calibrated uncertainty and required disclosures.

### Step G: Integrate and compile

Insert the unit into the shared manuscript. Compile and inspect the affected pages for
undefined references, overfull boxes, table/figure placement, and section transitions.
Update the section ledger. Only then start the next unit.

## 4. Recommended Subsection Decomposition

### Abstract

Draft after Method and Experiments are stable. Recheck the headline number, model
count, data scope, and claim direction against the final macros.

### Introduction

Write in four units: problem, gap/prior-work boundary, proposed route, contributions.
Each contribution must point to a later evidence unit.

### Related Work

Split into 2–4 thematic clusters. For each cluster: what the prior work covers, what it
does not cover, and the smallest defensible difference. Draft against primary sources.

### Method

Split into task definition, data/representation, mechanism/architecture, training or
inference, metric/algorithmic details, complexity/implementation. Keep equations and
symbols consistent with the framework figure and code.

For a theory-bearing Method, add a derivation unit: symbol table, assumptions,
objective/proposition, derivation steps, scope, and the code appendix or proof
location. Read `math-derivation.md`; `check_derivation.py` and `math_check.py`
must pass before a proof-based claim enters the Abstract or Introduction.

### Experiments

Split into data/splits, metrics, baselines, main result, ablation, robustness/error
analysis, and qualitative examples. Do not write the result narrative before the final
metrics and table CSV exist.

### Conclusion

Write only after the claim ledger is frozen. Summarize what the evidence establishes;
do not introduce a new result or a new method.

### Limitations and Ethics

Write after the final claims. Limitations should state the actual scope and failure
modes without becoming a second Results section. Ethics should point to the data and
artifact reality.

### References and Appendix

A citation entry is complete only after metadata and claim support are checked. Build
appendix material from reusable evidence, not from new claims that should be in the
body. Keep appendix after References.

## 5. Integration Gates

Before starting the next section:

- the current unit has a stable word count;
- every number has a saved source;
- every citation in the unit has a support note;
- the unit's claim does not conflict with the Abstract/Introduction or a table;
- any affected table/figure has the same final run ID;
- the section ledger records `status: pass` or a concrete unresolved issue.

Before final compilation:

- Abstract, Introduction, Method, Experiments, and Conclusion use the same terms and
  counts;
- the body stays within the official page limit;
- Limitations precedes References;
- References and Appendix are present;
- source and PDF compile from the official template.

## 6. Stop Rules

- If a section cannot be supported by a final artifact, stop and repair the artifact or
  narrow the claim; do not write around the gap.
- If a draft changes the method, rerun the affected experiment before continuing the
  Experiments section.
- If a table or figure changes, update the Abstract, Introduction, Results, and
  Conclusion only after the new result is saved.
- Never label the paper complete from a one-shot draft.

