# Section-by-Section ACL Authoring Contract

For a new paper, plan sections around the question and decisive evidence. For a substantive revision, map each affected claim to its active section, experiment and comparison before editing.

## 1. Long-paper planning outline

For an ACL long paper, plan and write the body to exactly 8 pages before
References and Appendix. For a short paper, use exactly 4 pages before
References. The first six are content sections; References and Appendix are
supporting parts. A 6- or 7-page body is under-developed for the long-paper
profile; a body above the selected target is over budget. The word ranges below
are planning targets for the 8-page long-paper body, not a substitute for the
current official template.

| Part | Target | Required job |
| --- | ---: | --- |
| Abstract | 150–250 words | Context, core method, validated headline result, bounded implication |
| Introduction | 800–1,000 words | Motivation, concrete gap, proposed route, evidence-backed contributions |
| Related Work | 500–700 words | Thematic clusters of recent work and essential differences from closest work |
| Method | 1,000–1,500 words | Formal task, architecture, modules, algorithm, equations, framework figure |
| Experiments | 1,000–1,500 words | Data counts/splits, baselines, metrics, main results, ablations, error analysis |
| Conclusion | 150–200 words | Supported summary, limitations or future direction without new results |
| References | typically 30–50 verified entries | Metadata and claim-to-source support checked one by one |
| Appendix | Evidence-driven; no page floor | Full derivations, extended experiments, prompts, data/annotation detail, reproduction; after references; delete padding |

The body must remain within the current official ACL page limit. Limitations is a
required section after the conclusion and before references. Ethical considerations may
follow Limitations.

### 1.1 Venue target changes the evidence contract

Read `references/venue-patterns.md` before drafting. The venue affects which contribution to emphasize. The evidence determines how strongly to state it. Record the target and its evidence
contract in `logs/section_authoring.jsonl`:

| Target | What must be strong | What not to claim |
| --- | --- | --- |
| Main conference | New construct/task/capability, cross-subarea implication, multi-model or external evidence | That a domain benchmark alone is a general method |
| Findings | Coverage, annotation quality, bounded analysis, strong baselines, failure analysis | General capability from one region, model, or prompt family |
| Industry | Deployment outcome, false-positive/oversight cost, workflow integration | Offline accuracy as deployment impact |
| Regional/resource venue | Language/domain expertise, corpus protocol, reproducibility | Unqualified generality across languages or populations |

Main and Findings are not quality labels. The difference is what the paper makes the
field able to believe or do, not how much work it reports.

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

For factual or evaluative statements, identify the supporting source. Definitions and transitions should clarify the question or inference in the surrounding paragraph.

### Step B: Draft only that unit

Write the smallest coherent section or subsection. Draft related sections together when a changed result affects several claims; verify each section against the same evidence. Preserve the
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
Update the section ledger for the revised units.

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

When the Method makes a mathematical claim, add a derivation unit: symbol table,
assumptions, objective/proposition, derivation steps, scope, and the code
appendix or proof location. Read `math-derivation.md`;
`check_derivation.py` and `math_check.py` must pass before the mathematical
claim enters the Abstract or Introduction. Papers without a mathematical claim
still need a precise task and metric definition.

### Experiments

Split into data/splits, metrics, baselines, main result, ablation, robustness/error
analysis, derivation verification, and qualitative examples. Start the result
narrative with the decisive comparison and its uncertainty, then show which
mechanism explains it. Do not write the result narrative before the final metrics
and table CSV exist.

### Conclusion

Write only after the claim ledger is frozen. Summarize what the evidence establishes;
do not introduce a new result or a new method.

### Limitations and Ethics

Write after the final claims. Limitations should state the actual scope and failure
modes without becoming a second Results section. Ethics should point to the data and
artifact reality.

### References and Appendix

A citation entry is complete only after metadata and claim support are checked.
Build appendix material from reusable evidence, not from new claims that should be
in the body. Keep the appendix after References. There is no minimum appendix page
floor: every section must map to a body claim or a concrete reproducibility/ethics
requirement, and the body stays self-contained.

## 5. Integration Gates

Before starting the next section:

- the current unit has a stable word count;
- every number has a saved source;
- every citation in the unit has a support note;
- the unit's claim does not conflict with the Abstract/Introduction or a table;
- any affected table/figure has the same final run ID;
- the section ledger records `status: pass` or a concrete unresolved issue.
- an Introduction unit makes the problem and gap concrete with a real example or
  observation; its contribution list covers the reusable object/capability,
  evidence, and practical or conceptual consequence, rather than repeating the
  abstract or listing implementation steps;
- the Abstract and Conclusion independently state the strongest verified result
  and its scope, with numbers copied from generated result macros.

Before final compilation:

- Abstract, Introduction, Method, Experiments, and Conclusion use the same terms and
  counts;
- the body stays within the official page limit;
- Limitations precedes References;
- References are present and any supporting appendix is linked from the body;
- source and PDF compile from the official template.

### First-delivery revision

This pass belongs between the first complete internal draft and the first user-facing long paper generated from an idea. Run it even if the author requests a draft before completing ARR declarations.

1. Restate the approved motivation in the project's own terms: who faces which problem, what current evidence or methods leave unresolved, and which observation in this paper answers it. Use this as the editorial criterion. Briefly distinguish narrower conclusions required by the results.
2. Traverse the working manuscript in reading order, from title and abstract through the appendix. For each paragraph identify what the reader learns here and why it belongs at this point. Then examine each sentence for its concrete role, evidentiary support, scope and transition. Rewrite, move, merge or remove material that fails; keep effective wording with a specific reason. Apply changes in the working source. A definition, negative result or limitation can serve the motivation without repeating it.
3. Inspect every rendered table, including appendix and generated tables. Identify the question it answers. Reconcile headings, rows, units, denominators, splits and uncertainty with the source file, caption, and first in-text interpretation. For qualitative tables check the categories, examples and cited sources. Fix the table and dependent prose together. Drop redundant tables or move supplementary comparisons. Record substantial deletions or moves in the retained paragraph/table rationale or the section ledger.
4. Compile in the official ACL layout. Adjust prose to the rendered length. If short, supply missing comparisons, method detail, uncertainty or error analysis supported by the evidence. If long, compress repetition or move secondary detail to the appendix. Review both columns of page 8 at print size: text, tables or figures should fill the normal text area down to the last few lines on each side. The project's mechanical tolerance is 90% of the normal column height on both sides. Check for internal white gaps, isolated floats and forced vertical space visually. Keep the template typography, margins, line spacing and float sizes appropriate for reading. References begin on page 9.
5. From the installed `acl-autoresearch` directory run the following against the revised build:

```sh
python3 scripts/first_delivery.py --root "$PAPER_PROJECT"
python3 scripts/check_arr_readiness.py --root "$PAPER_PROJECT" --first-delivery
```

Between the two commands, complete `reviews/first_delivery.json`. The first command inventories the expanded literal TeX inputs. Enter the motivation, a specific `rationale` for each retained passage or table, a `sentence_notes` decision for each sentence span, and a project-relative `evidence` file for each table. A note for a span containing multiple linguistic sentences must account for each one. Check headings, captions, macro-generated prose and table rows against the rendered PDF; describe any material represented by a macro in its owning unit. Record the substantive content and visual fit of both last-page columns in `page_eight_inspection`. The checker verifies coverage, source/PDF identity, table evidence paths and page geometry. The editor judges the argument and the actual revisions.

If a source, table or PDF changes, rerun the inventory command. When a record already exists it prints a new blank inventory to stdout, preserving prior notes on disk. Reconcile it with the current record, retain notes only for text you rechecked, and rerun the gate. After a substantive change obtain the final mock decision on the rebuilt PDF. Only `FIRST_DELIVERY_PASSED` clears this step. Full ARR compliance is checked separately.

## 6. Stop Rules

- If a section cannot be supported by a final artifact, stop and repair the artifact or
  narrow the claim; do not write around the gap.
- If a draft changes the method, rerun the affected experiment before continuing the
  Experiments section.
- If a table or figure changes, update the Abstract, Introduction, Results, and
  Conclusion only after the new result is saved.
- Never label the paper complete from a one-shot draft.

