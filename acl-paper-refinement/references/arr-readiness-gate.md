# ARR Readiness Report

Use this check after the final page, citation, figure, and mock-review passes and
before handing the paper back to the author. It is **read-only**: it never
submits, uploads, or contacts OpenReview/ARR. Refresh the live ACL/ARR call for
the exact cycle; this file states the project's delivery contract.

## Hard Page Rule

- ACL long paper: exactly 8 pages of main content before References. References
  and appendix are excluded.
- ACL short paper: exactly 4 pages before References.
- A 6- or 7-page body is blocked as under-developed. Add substantive related
  work, method, results, or analysis, not padding.
- A 9-page body is blocked as over budget. Compress without dropping required
  evidence.
- The last body page must contain real text or a figure/table, not an orphaned
  line.
- Limitations must appear after the conclusion and before References.

## Required ARR Evidence

Copy `../acl-autoresearch/assets/arr-compliance-template.md` when the companion
is available, then write `reviews/arr_compliance.md` with `Verdict: PASS` only
after checking:

- official template, paper size, fonts, margins, and anonymity;
- Limitations placement and content;
- Responsible NLP Checklist, including data/licensing, PII, annotators,
  compute, reproducibility, release constraints, and AI assistance;
- AI writing/coding disclosure, including data construction and LLM-as-judge;
- citation metadata and claim-to-source support (`reviews/citation_audit.csv`);
- no names, affiliations, personal repositories, emails, or acknowledgements in
  review mode;
- originality, concurrent submissions, prior desk rejection/resubmission notes;
- ARR topic area, contribution type, and service-contributor plan;
- one canonical PDF and an anonymized artifact package.

Complete `reviews/responsible_nlp_checklist.md` and keep it consistent with the
dataset card, splits, logs, and release scope.

## Readiness Command

When `acl-autoresearch` is installed as a sibling:

```bash
python3 ../acl-autoresearch/scripts/check_arr_readiness.py \
  --root . --paper-type long
```

The check writes `logs/arr_readiness.json` and `reviews/arr_readiness.md`.
It returns one of two author-facing verdicts:

- `READY_FOR_ARR_SUBMISSION`: the author can take the paper to ARR;
- `NEEDS_REVISION`: continue modifying and rerun the check.

It never submits the paper or replaces the author's submission decision.
