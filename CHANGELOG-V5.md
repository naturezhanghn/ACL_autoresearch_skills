# ACL Autoresearch Skills V5

V5 keeps the five public `acl-*` skills and closes the reproducible defects
identified by the evaluation reports. It does not add automatic ARR upload or
submission behavior.

## P0 correctness and delivery

- Unified PDF page, References, Limitations and appendix inspection behind
  `pdf_layout.py`; `audit_snapshot.py`, `check_arr_readiness.py`,
  `check_acl_quality.py`, `check_paper_smoke.py` and `check_single_pdf.py` now
  share the same boundary semantics.
- Kept the appendix detector line-anchored and case-sensitive after References;
  bibliography titles such as `A reader-context...` are no longer treated as
  Appendix A.
- Added explicit `--paper-type long|short` handling to the page and quality
  entry points, with 8-page and 4-page targets.
- Added UTF-8 error replacement to the remaining subprocess boundary and
  retained explicit decoding in the other gates.
- `validate_collection.py` now ignores local `_review/`, `_archive/`, and
  generated caches by default; `--require-clean` retains the release-time cache
  check. This makes the documented compile/test/validate sequence reproducible.
- Added `acquire_snapshot.py` for immutable public-file acquisition with
  licence, revision, byte-count and SHA-256 receipts.
- Added writing and refinement test entry points so all documented test
  discovery commands resolve.

## P1 evidence quality

- Added `check_experiment_scale.py`: a default-advisory report for dataset
  breadth, downstream closure, subsampling justification, modern-model
  coverage and nontrivial baselines. `--strict` promotes warnings to errors;
  the evidence-bound scientific gate remains blocking.
- Centralized page, sample, effect-size, interval, generation-health and review
  thresholds in `gates.yaml`; scripts retain standalone defaults.
- Kept the five-reviewer, 4/5 minimum review policy and the two-tier read-only
  ARR readiness verdict.
- Added an anti-trivialization checklist so a prior-art collision cannot be
  converted into an accounting-only contribution merely to pass a wording gate.
- Preserved the human blind-audit packet, RFC-4180 workbench and booktabs
  export; no synthetic ratings or invented kappa are accepted.

## P2 packaging and figure work

- Split dependencies into `requirements-core.txt` and
  `requirements-optional.txt`; `requirements.txt` remains a compatibility
  entry point.
- Kept the optional concept-image branch and style assets because the README
  introduction figure and teaser/framework workflow require them. The default
  scientific plotting path remains deterministic vector output through
  `render_schematic.py` and `render_data.py`.
- Removed stale V4 labels from active data-audit code and updated the public
  README with only the V5 gate location and page targets.
- Redrew `docs/architecture.png` with the supplied image endpoint and the
  existing `docs/architecture.spec.json` prompt/style reference.

## Verification

The final verification log is written to `_review/verification.log`. Commands
cover compileall, all unit-test entry points, collection validation, the four
PDF entry-point fixture, the no-extensions graphics fixture, the appendix
fixture, and the scale-advisory fixture.
