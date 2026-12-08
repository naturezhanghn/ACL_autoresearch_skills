# Gates And Packaging

Use this reference after the claims, experiments, prose, and figures have been
revised. Gate order matters: source integrity first, presentation last.

## Build

Use the TeX binaries required by the project and keep the build reproducible:

```bash
pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```

If a local wrapper's `pdflatex` lacks its format file, use the system TeX binary
explicitly. Record the exact command in the validation ledger.

If the system TeX installation lacks a bundled package, `tectonic -X compile
main.tex` can resolve the package from its bundle. Keep the engine and resolved
package set in the build record; do not silently switch engines between
comparisons.

## Word And Page Budget

Run the project's style checker when available:

```bash
python3 <project-scripts>/check_draft_style.py check paper/sections/*.tex
```

Typical ACL long-paper drafting targets, before applying current venue rules:

- abstract: 150-300 words;
- introduction: 800-1,000;
- related work: 500-700;
- method: 1,000-1,500;
- experiments and results: 1,000-1,500;
- conclusion: 150-200;
- verified references: roughly 30-50;
- body before references: exactly eight pages for an ACL long paper in this
  project; exactly four for a short paper. References and appendices are excluded.

Treat these as planning targets, not a substitute for the live template and
official page limits.

## Gate Order

1. **Claims to evidence**: every headline number resolves to a saved result.
2. **Citation audit**: cited keys, metadata, duplicates, and claim support.
3. **Appendix map**: each appendix section serves a named body claim.
4. **Math and execution**: formulas, code, and reported metrics agree.
5. **Table and figure consistency**: source data and prose use one version.
6. **Strict snapshot**: PDF readable, exactly 8 body pages, body/reference/appendix
   boundaries correct, Limitations before References, last body page substantive.
7. **ARR readiness (read-only)**: `arr_compliance.md`, Responsible NLP checklist,
   citation audit, AI disclosure, anonymity, service-contributor plan, and
   `logs/arr_readiness.json` / `reviews/arr_readiness.md` all pass.
8. **Style and budget**: word counts, anonymity, Limitations, checklist, AI
   disclosure, and artifact links.
9. **Submission hygiene**: no undefined references, missing assets, secrets,
   internal notes, stale model names, or overfull boxes.

If the repository also uses `acl-autoresearch` gate scripts, point to that skill
explicitly rather than embedding a machine-specific absolute path:

```bash
AUTORESEARCH_DIR=<path-to-acl-autoresearch>
python3 "$AUTORESEARCH_DIR/scripts/check_claim_map.py" check \
  --spec logs/claim_map.yaml --root . \
  --output logs/claim_map_check.json
```

The final page/ARR readiness check is:

```bash
python3 "$AUTORESEARCH_DIR/scripts/check_arr_readiness.py" \
  --root . --paper-type long
```

It writes `logs/arr_readiness.json` and `reviews/arr_readiness.md`, and returns
`READY_FOR_ARR_SUBMISSION` or `NEEDS_REVISION`. It blocks readiness for a paper
whose body is not exactly 8 pages before References, whose last body page is an
orphan, or whose ARR evidence files are missing. It never submits the paper.

Use the project's own commands for the remaining gates. A missing checker is
reported as an unexecuted check, not as a pass.

## Appendix Float Discipline

Full-width `table*` floats can move far from their first citation. If a final
appendix section drifts:

1. insert `\clearpage` before the section to flush pending floats;
2. use a single-column `table` with a bounded resize for small tables;
3. move the new section to the end when it is the last content;
4. verify that text and tables are on adjacent pages.

## Package

Rebuild archives from current sources only:

```bash
zip -q -r paper/source.zip paper/main.tex paper/refs_verified.bib \
  paper/sections tables/final figures/final
zip -q -r tables/tables.zip tables/final tables/appendix tables/source
cp paper/main.pdf <deliverable-path>
```

Then consolidate:

```bash
find . -maxdepth 2 -name '*.pdf' \( -path './paper/*' -o -path './*.pdf' \)
```

Keep exactly one paper delivery PDF. Move build copies and superseded versions
to a recoverable backup rather than deleting them.

## Validation Ledger

Record:

- date and canonical PDF path;
- PDF SHA-256 and page count;
- body, references, and appendix boundaries;
- section word counts;
- gate commands and verdicts;
- changes supported by new or corrected evidence;
- reviewer concerns adopted, scoped, rejected, or blocked;
- unresolved human, quota, endpoint, or artifact work.

The ledger is internal provenance. It must not introduce claims that are absent
from the manuscript.
