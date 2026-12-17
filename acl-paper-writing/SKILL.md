---
name: acl-paper-writing
description: "Draft or rewrite ACL/ARR paper sections from supplied evidence using the official ACL LaTeX template and the local ACL paper contract. Use for titles, abstracts, introductions, related work, methods, experiments, conclusions, limitations, and figure plans. Not for review triage, rebuttals, submission packaging, or proofreading without evidence."
---

# ACL Paper Writing

Turn a research contribution and its saved evidence into ACL/ARR paper prose. The writing skill owns argument, section structure, captions, and citation placement. Experiments, figures, and submission gates are owned by their respective skills.

## First decide what the paper can say

- Use the requested language for the manuscript, even when the conversation uses another language. Open with the decision a reader faces and the observation the closest explanation fails to account for. Give the alternative explanation, the contrast that distinguishes it and the consequence of the finding. A rigorous boundary, counterexample or measurement result can be the central contribution.
- Trace every headline sentence to a primary source or measured record with population, split, comparator, metric, independent unit and uncertainty. Development scores select candidates. Report held-out results separately. One dataset supports that setting. A gain over a damaged control can coexist with a tie or loss against the intact baseline. Put the counterevidence beside the gain.
- For rates, report absolute changes in percentage points and name the denominator. Relative change divides by the baseline. Label units and precision in the claim map. Export recurring numbers from verified tables. Check the rendered PDF against the underlying result, including interval endpoints and signs.
- A wide interval spanning zero leaves the direction unresolved. Claims of equivalence or preserved quality need a justified margin and appropriate interval or test. Association needs a separate identification argument for causal wording. Distinguish an untested hypothesis from a supported explanation.
- Put the most informative result in the abstract. Use numbers when they clarify it. A precise failure condition or theorem may be clearer. Keep a decisive harm, exception or null result where the claim first appears. See [ACL examples and design lessons](../acl-autoresearch/references/award-paper-decisions.md).

When an effect changes sign under another scoring rule, put the condition in the claim itself. State the fixed population, which outputs gain or lose credit, and whether recalculating eligibility changes the conclusion. Credit a selector for its release decisions only after comparing its constituent on that same mask and accounting for all calls needed to construct the mask.

When several results share a label choice, say explicitly whether one choice attains them together. Show a concrete witness or a short incompatibility argument. For a proposed inspection rule, distinguish guaranteed success from regret relative to hindsight. If every possible inspection fails, both success and regret are zero.

For a selective system, report the held-out release counts under frozen rules. Describe what changes on jointly answered items before attributing a gain to better answers. Identify any diagnostic that uses a test quota, a fixed set of releases or an oracle tie order. Label a replay of saved calls and say whether it measures tokens, elapsed time or price.

## Required Context

For a complete draft, consult the following project contracts when installed. For a section edit, start with the active manuscript, its evidence and the matching local guide:

- `../acl-autoresearch/references/acl-paper-contract.md` for structure, page budget, tables, figures, and the final gate.
- `../acl-autoresearch/references/arr-submission-compliance.md` for anonymity, limitations, the Responsible NLP Checklist, and AI-assistance disclosure.
- `references/latex-output.md` for writing into the bundled ACL template.

This collection targets eight body pages for long papers and four for short papers. Verify the active venue rules. Never invent results, numbers, baselines, datasets, citations or human validation.

## Workflow

### 0. Intake

If the user provides intake JSON, run:

```bash
python3 scripts/intake_to_brief.py <intake.json> --out intake-brief.md --bib intake-candidates.bib
```

Exit code 2 means a required field is missing. If the user provides free text or an existing abstract, map it onto `references/intake-form.md`; preserve supplied facts and numbers.

For an existing manuscript, trace the main file and its active inputs. Identify the question, comparison, metric and scope needed for the requested section. Verify factual claims against cited work or saved results.

### 1. Claim and Evidence Map

Write a compact internal map before prose:

```text
claim_id | claim (strongest supported wording) | evidence file/table/figure | section
```

Read `references/claim-calibration.md`. A headline claim needs a saved result or a cited primary source. Claims without evidence stay `[TODO: evidence]` and do not enter the abstract or introduction.

### 2. Structure and Section Budget

Use the ACL long-paper shape:

1. Abstract
2. Introduction
3. Related Work
4. Method
5. Data and Experimental Setup
6. Results and Analysis
7. Discussion or Implications
8. Conclusion
9. Limitations
10. Ethical Considerations when applicable
11. References
12. Appendix

Drafting targets for an 8-page long paper:

| Section | Approx. words |
|---|---:|
| Abstract | 150-250 |
| Introduction | 800-1,000 |
| Related Work | 500-700 |
| Method | 1,000-1,500 |
| Experiments | 1,000-1,500 |
| Conclusion | 150-200 |

These are planning targets, not a substitute for the live template.

### 3. Draft by Section

For a sentence-level rewrite, identify what each sentence contributes to the paragraph and which observation, source or definition warrants it. Where adjacent sentences jump from association to cause, repair the inference or narrow the claim. Carry changed estimates, denominators and terms through all sections that use them.

Read the matching guide before each unit:

- `references/abstract.md`
- `references/introduction.md`
- `references/method.md`
- `references/experiments.md`
- `references/figures.md`

Use `references/routing.md` to choose the paper type and narrative route. Write in the authors' voice. Keep one canonical term per concept. Explain the mechanism, not just the module name.

In Experiments, identify the rule used to select the candidate, the held-out population, the comparator and the uncertainty unit. Tie the headline sentence to the confirmation run. If the development gain disappears on held-out data, report the two observations with their scopes. For efficiency, report what happened to task quality and coverage at the stated workload.

### 4. Figures and Tables

The writing branch owns each float's claim, placement, caption, and citation. The rendering branch is `acl-paper-figures`; use it for image generation, plots, and tables. This project's full-paper deliverable includes a teaser and a framework with distinct jobs; this is a project convention, not an ACL rule. Captions state the setting, comparison, denominator, and supported takeaway. Cite every float in the body.

### 5. Checks

Run:

```bash
python3 scripts/check_draft.py <section files>
python3 scripts/style_metrics.py <section files>
python3 scripts/check_figures.py <paper/main.tex>
```

Fix every error. Warnings are review cues, not automatic rewrites. Then verify manually:

- abstract, introduction, and conclusion state the same claim at the same strength;
- every headline number matches a saved result;
- every citation key exists in the bibliography and supports the sentence;
- a full draft fits the selected paper-type target;
- Limitations precedes References and contains no new results.

For the first complete long paper generated from an idea, carry out the [motivation-based editorial pass](../acl-autoresearch/references/section-by-section-authoring.md#first-delivery-revision) before sharing the manuscript. Apply the decisions in the active LaTeX, rebuild the PDF, and run the first-delivery check. A section-only request stays at section scope.

### 6. Output

Edit the section files included by the working main document. Preserve labels, bibliography keys and the baseline PDF. Return changed prose and evidence pointers for a section edit. A full manuscript handoff also includes:

- revised section files;
- `report.md` with claim map, evidence map, `[TODO]` list, and check results;
- figure plan with one row per float and its evidence source.
- `logs/section_authoring.jsonl` with one record per section or subsection: unit, target words, claim IDs, evidence IDs, status, word count, and open issues;
- `logs/section_word_counts.json` in the shape expected by `acl-autoresearch` (`sections: {name: {min, max, actual}}`);
- `logs/final_validation.md` with checks, unresolved issues, and compile status.

## Hard Rules

- Never fabricate numbers, datasets, baselines, citations, or results.
- Report a decisive negative or inconclusive result where the central claim appears. Put additional threats to validity in Limitations.
- No non-ACL template, author kit, or venue-specific layout in an ACL project.
- Use `figure`/`figure*` with relative widths, `booktabs` tables, and the ACL two-column layout.
- Keep the main body self-contained; appendices hold supplementary detail only.

## Files

| File | Load at |
|---|---|
| `references/intake-form.md`, `assets/intake_form.html`, `scripts/intake_to_brief.py` | Step 0 |
| `references/claim-calibration.md` | Step 1 |
| `references/routing.md` | Step 2 |
| `references/abstract.md`, `references/introduction.md` | Steps 3 |
| `references/method.md`, `references/experiments.md` | Steps 3 |
| `references/figures.md` | Step 4 |
| `references/style-rules.md` | Step 5 |
| `references/latex-output.md` | Step 6 |
| `scripts/check_draft.py`, `scripts/style_metrics.py`, `scripts/check_figures.py` | Step 5 |

Source repeated estimates and interval endpoints from the figure skill’s [numeric macros](../acl-paper-figures/references/cluster-inference-and-macros.md). Run `scripts/check_draft.py` and `scripts/check_figures.py` on the working main TeX file so its input sections, graphics search paths and figure references are checked together.
