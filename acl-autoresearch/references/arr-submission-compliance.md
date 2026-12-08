# ARR Submission Compliance and Desk-Reject Avoidance

Read in Phase 6 before declaring a paper complete, and re-check the live ACL/ARR call
for papers because policies change. This file turns the ARR requirements into concrete
checks; it does not replace the official CFP.

**This file is a read-only readiness contract. It never submits, uploads, or contacts
OpenReview/ARR; the author decides whether to submit.**

## 1. Required structure (desk reject if violated)

- Long paper: exactly 8 pages of main content before References in this project
  (the official ACL rule is a maximum of 8); unlimited references; required
  `Limitations` after the conclusion and before references; optional `Ethical
  considerations`; appendices after references in double-column format. A 6- or
  7-page body is under-developed and blocked by the project gate; a 9-page body
  is over budget and must be compressed.
- `Limitations` discusses only limitations of the presented work; no new methods,
  results, or essential argumentation. Extra results hidden in Limitations or related
  work placed only in appendices are desk-reject abuses.
- Short paper: exactly 4 pages, same Limitations requirement; a focused contribution,
  not a shortened long paper.
- Use the official ACL style files unmodified; correct paper size, margins, fonts.

## 2. Responsible NLP Checklist (required)

- Complete the checklist as part of submission; incorrect, incomplete, or misleading
  entries can desk reject.
- Cover: data licensing and consent, PII and human subjects, annotator compensation,
  compute and environment, reproducibility, model/release constraints, and AI assistance.
- Map each checklist answer to a real artifact (dataset card, splits, logs, audit).

## 3. AI writing/coding assistance disclosure

- Disclose generative-AI use in the checklist and Acknowledgements (anonymous in review).
- Language polishing/proofreading and predictive typing need no disclosure; literature
  search, low-novelty text generation, and AI-suggested new ideas do.
- This pipeline uses LLMs for data construction, LLM-as-judge, drafting, and coding:
  record where and how, and verify accuracy and citations of generated content.
- Authors remain fully responsible for correctness; check text and code for plagiarism.
- Never embed prompt injections or machine-targeted hidden text; this can desk reject
  or retract the paper.

## 4. Citation integrity (no hallucinations)

- Verify every reference against an authoritative primary record: authors, title,
  venue, year, pages, DOI/URL, and claim-to-source support.
- Hallucinated or fabricated references are a highlighted desk-reject cause.
- Cite refereed versions over preprints when superseded; inspect contemporaneous work
  (<3 months before deadline) but detailed comparison is not obligatory for it.
- Store `reviews/citation_audit.csv` and a verified `paper/refs.bib`.

## 5. Anonymity and artifacts

- Two-way anonymized review: no names, affiliations, self-revealing citations, personal
  repository names, or acknowledgements in review mode.
- Supplementary software/data as one anonymized `.zip/.tgz` each or an anonymized repo
  (e.g. Anonymous GitHub). No Google Drive/Dropbox/tracking links.
- If a prior version was desk rejected for anonymity, explain the fix in resubmission notes.

## 6. Originality, concurrent and multiple submissions

- Original, completed, unpublished work; no significant overlap with published/under-review
  work; reuse of text from other publications <= 10% total tokens.
- Concurrent related papers with overlapping authors must cite each other anonymously
  (Anonymous (2026). Title. Under review.) and discuss differences; upload anonymized
  versions in the concurrent-submissions field.
- No simultaneous submission to another archival venue during ARR review; commitment
  counts as under review. Avoid thinly sliced contributions.

## 7. Service contributor and profiles (cycle-specific)

The numbers below reflect the October 2026 ARR cycle. Recheck the live call;
the service-contributor rule and author caps can change.

- Guaranteed review requires a qualified service contributor (reviewer/chair/senior role)
  who vouches the submission is top-tier ready; otherwise the paper enters a lottery.
- One contributor serves at most 2 submissions. For N papers plan at least ceil(N/2)
  distinct qualified contributors.
- Contributor completes a registration form within 48h after the deadline; must find a
  qualified substitute on emergency, else dependent submissions are desk rejected.
- All authors need complete OpenReview profiles (affiliation history, career status,
  emails, ORCID, DBLP/ACL Anthology links) finished within 1 week after the deadline.
- Author caps: max 20 submissions per author, max 5 as first/joint-first author.

## 8. Resubmission

- Link the previous submission and provide a point-by-point explanation of revisions;
  ignoring prior feedback can desk reject.
- Resubmission eligibility depends on the prior meta-review score and cycle.
  Check the live policy; a low-scoring paper may need a new submission rather
  than a revision.
- A revision is not a new paper; a genuinely new topic is required to count as new.

## 9. Page and package readiness

The read-only ARR readiness check is fail-closed:

```bash
python3 scripts/check_arr_readiness.py --root <idea-dir> --paper-type long
```

It requires exactly 8 body pages before References (4 for a short paper), a
substantive last body page, `Limitations` before References, one canonical PDF,
`reviews/arr_compliance.md` ending with `Verdict: PASS`,
`reviews/responsible_nlp_checklist.md`, `reviews/citation_audit.csv`, and
`paper/refs.bib`. It writes `logs/arr_readiness.json` and
`reviews/arr_readiness.md`. The verdict is either
`READY_FOR_ARR_SUBMISSION` (author may take it to ARR) or `NEEDS_REVISION`
(continue revising). It never submits, uploads, or contacts
OpenReview/ARR.

## 10. Author readiness output

Start from `assets/arr-compliance-template.md` and write
`reviews/arr_compliance.md` recording pass/fail for each section above, the
chosen ARR topic area(s) and contribution type(s), the service-contributor plan,
and any blocker. Change the final line to `Verdict: PASS` only when every
applicable item passes. Do not declare the paper complete while a desk-reject
risk is unresolved. The readiness report gives the author a plain decision:
ready for ARR submission, or continue revising.
