# ARR submission evidence

Use the current ARR instructions for the target cycle. Record the official URL, cycle, date checked and the requirements that apply to this submission in `reviews/arr_compliance.md`. Start from `assets/arr-compliance-template.md`. Author-only declarations remain pending until the author confirms them.

## Manuscript and package

Check the rendered manuscript in the official review template, including anonymity, figures at print size, bibliography, supplementary material and the position of Limitations. This project targets exactly eight body pages for long papers and four for short papers. Its page checker expects References to start on a new page. Check the live call separately for the venue’s counting conventions.

Trace citations in the main document and its active section files to the bibliography they actually load. Check each source against the claim it supports. Record the audit in `reviews/citation_audit.csv`. For data, annotations, computing resources and AI assistance, complete `reviews/responsible_nlp_checklist.md` from the actual study, with artifact paths where applicable.

## Cycle-specific and author checks

Read the target cycle’s instructions on author profiles, anonymity, prior publication, concurrent submissions, resubmission, service obligations, AI disclosure, supplementary files and deadlines. Record the applicable rule and who can verify it. For a resubmission, map reviewer concerns to changes in the working manuscript. A new PDF does not establish author eligibility or clear an unresolved declaration.

## Report

From the installed orchestrator, run:

```bash
python3 scripts/check_arr_readiness.py --root <paper-project> --paper-type long
```

The default long-paper check enforces the [first-delivery revision](section-by-section-authoring.md#first-delivery-revision). Use `--existing-paper` for an existing manuscript assessed through numbered reviews without a triage record.

A new full manuscript keeps its numbered Markdown mock reviews and matching JSON decisions. The latest review must pass on the delivered PDF and close all outstanding findings across at least two rounds. For an existing manuscript revised from supplied reviews, add `--review-triage <record>` and give the project-relative path to the completed concern, evidence, and revision record. Inspect the record against the rebuilt paper. The checker verifies the record is present and checks audited citation rows against active sources.


The checker inspects the PDF and local evidence files. It writes `logs/arr_readiness.json` and `reviews/arr_readiness.md`. Follow the two terminal verdict lines in the [compliance template](../assets/arr-compliance-template.md). Technical defects lead to NEEDS_REVISION. When only author declarations remain, report READY_PENDING_HUMAN_DECLARATIONS and list their owners. Full clearance gives READY_FOR_ARR_SUBMISSION. The author decides whether to submit.

For a layout-only revision, `--page-only` writes `logs/page_check.json` and `reviews/page_check.md`. A successful page check reports `PAGE_CHECK_PASSED`. The full readiness receipt must be regenerated for the current PDF before delivery.
