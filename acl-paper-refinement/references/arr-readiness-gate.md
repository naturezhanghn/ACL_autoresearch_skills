# ARR Readiness Report

Use this check after the final page, citation, figure, and mock-review passes and
when preparing the final submission package. It writes local reports and never
submits, uploads, or contacts OpenReview/ARR. Refresh the live ACL/ARR call for
the exact cycle; this file states the project's delivery contract.

Existing-paper and triage modes recheck a linked study when the project already has a scientific receipt or tagged result sentences. A missing or outdated receipt for tagged results requires a new replay. For an incoming paper without those records, inspect each number against its original source. The report flags that verification as outstanding. Page-only checks do not verify the study.

## Hard Page Rule

- Project target for a long paper: exactly 8 pages of main content before References. References
  and appendices are excluded.
- Project target for a short paper: exactly 4 pages before References.
- For a long paper, a 6- or 7-page body is blocked as under-developed. Add substantive related
  work, method, results, or analysis, not padding.
- A 9-page body is blocked as over budget. Compress without dropping required
  evidence.
- The last body page must contain real text or a figure/table, not an orphaned
  line.
- Limitations must appear after the conclusion and before References.

## Required ARR Evidence

Use the orchestrator’s [compliance template](../../acl-autoresearch/assets/arr-compliance-template.md) when installed, then write `reviews/arr_compliance.md` using its technical and submission verdict lines after checking the following items.

- official template, paper size, fonts, margins, and anonymity;
- Limitations placement and content;
- Responsible NLP Checklist, including data/licensing, PII, annotators,
  compute, reproducibility, release constraints, and AI assistance;
- AI writing/coding disclosure, including data construction and LLM-as-judge;
- citation metadata and claim-to-source support (`reviews/citation_audit.csv`);
- no names, affiliations, personal repositories, emails, or acknowledgements in
  review mode;
- originality, concurrent submissions, prior desk rejection/resubmission notes;
- ARR topic area, contribution type, and any applicable service-contributor plan;
- one canonical PDF and an anonymized artifact package.

Complete `reviews/responsible_nlp_checklist.md` and keep it consistent with the
dataset card, splits, logs, and release scope.

## Readiness Command

Set `SKILLS_ROOT` to the directory containing the installed skills and `PAPER_PROJECT` to the working paper project. For a final handoff:

```bash
python3 "$SKILLS_ROOT/acl-autoresearch/scripts/check_arr_readiness.py" \
  --root "$PAPER_PROJECT" --paper-type long
```

For a new long paper generated from an idea, the default full check also verifies the [first-delivery editorial record](../../acl-autoresearch/references/section-by-section-authoring.md#first-delivery-revision) on the current PDF. Existing manuscripts using numbered mock reviews without a triage file use `--existing-paper`.

A new full manuscript keeps its numbered Markdown mock reviews and matching JSON decisions. The latest review must pass on the delivered PDF and close all outstanding findings across at least two rounds. For an existing manuscript revised from supplied reviews, add `--review-triage <record>` and give the project-relative path to the completed concern, evidence, and revision record. Inspect the record against the rebuilt paper. The checker verifies the record is present and checks audited citation rows against active sources.


The check writes `logs/arr_readiness.json` and `reviews/arr_readiness.md`.
It reports the status for the author.

- `READY_FOR_ARR_SUBMISSION`: the author can take the paper to ARR;
- `READY_PENDING_HUMAN_DECLARATIONS`: technical evidence passed and identified portal declarations need author action.
- `NEEDS_REVISION`: continue modifying and rerun the check.

It never submits the paper or replaces the author's submission decision.
