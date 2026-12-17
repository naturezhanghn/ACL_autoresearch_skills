# Trace a reading note back to its PDF

For a claim that matters to the argument, record which paper version, table, row, column, population and limitation support it. Read the full relevant section and check the appendix. Then add short search anchors to make it possible for a second reader to find the passage. The offline verifier checks presence, metadata consistency and file identity. Another reader still has to judge entailment, attribution and priority.

## Example

Download the [ACL 2023 paper](https://aclanthology.org/2023.acl-short.160/) from the publisher if authorized. Keep the PDF local to your project. Use physical page numbers, counting the title page as 1. The following is one JSONL row for the published result. Save it on a single line after substituting the SHA-256 of the exact local file.

```json
{"paper_id":"2023.acl-short.160","year":2023,"venue":"ACL","title":"Linear Classifier: An Often-Forgotten Baseline for Text Classification","url":"https://aclanthology.org/2023.acl-short.160/","claim":"On 20 Newsgroups, the linear one-vs-rest row reports 85.3 micro-F1 and 84.6 macro-F1.","page_refs":["Appendix I, Table 13, first linear row"],"check_queries":["20 Newsgroups linear one-vs-rest"],"pdf_path":"sources/linear.pdf","source_sha256":"REPLACE_WITH_DIGEST","page_anchors":[[7,"squared_hinge"],[11,"20 Newsgroups","85.3","84.6"]]}
```

```bash
python scripts/verify_sources.py --root "$PROJECT" \
  --records logs/literature_evidence.jsonl --require-all \
  --output "$PROJECT/logs/source_locations.json"
```

Install PyMuPDF in the checking environment for this option. The command reads only local PDFs and writes a new receipt. Supply a project-relative `pdf_path`. Save an authoritative Anthology ID or DOI and the corresponding title. If a published source has a non-extractable title or page, inspect it visually and retain a manual record. Do not invent an extractable anchor. For scanned or restricted sources keep separate fields for a manual review and omit both `pdf_path` and `page_anchors`. Omit `--require-all` to check only records with locations. The output counts how many documents, physical pages and strings were located. No record qualifies as fully read just by being located.

### A cited title can appear in another paper

Compare the title block and byline with the primary catalog. A title anywhere in a first-page paragraph is weak evidence. The local check looks for the complete heading on consecutive extracted lines starting within the first 20 nonempty lines, before a recognizable abstract, introduction or reference heading. Add `"author_anchors":["First Surname","Second Surname"]` with the actual names or surnames printed in the byline for an additional check. These optional names are matched as whole names in up to 16 lines immediately following the title, before a detected body heading. The receipt records how many author anchors were checked. A zero count leaves the byline unchecked. A match does not prove authorship or claim support.

For a repository cover sheet, OCR error, subtitle mismatch or unusual extraction order, inspect the rendered title, author block and identifier manually. Record the printed wording, locator, version, PDF digest and discrepancy. Never edit the underlying PDF or weaken the expected title to make an automatic check pass.

### Differences between the catalog and the title page

Keep the publisher's title in `title`. Inspect both the metadata and the PDF before resolving differences. For example, the [DIALECTBENCH entry](https://aclanthology.org/2024.acl-long.777/) uses “An NLP Benchmark” and its [printed title](https://aclanthology.org/2024.acl-long.777.pdf#page=1) uses “A NLP Benchmark”. If there is a single documented `a`/`an` difference, retain the complete printed title in `pdf_title` and describe the discrepancy and manual check in `title_difference`. The receipt preserves the note. The spelling on the page, paper ID, year, PDF digest and anchors are still checked. More substantial changes require independent version and title review. Do not substitute a substring or a different paper.

### Verify a displayed row, column and rank

A number can appear on the right page under the wrong condition. For simple tables, add an optional `table_checks` array to the same source record. Include each physical page in `page_anchors`. For example, inspect pages [8](https://aclanthology.org/2025.acl-long.1579.pdf#page=8), [9](https://aclanthology.org/2025.acl-long.1579.pdf#page=9) and [21](https://aclanthology.org/2025.acl-long.1579.pdf#page=21) of PALM. The sentence that continues onto page 9 refers to the standard Arabic table I.4 in the appendix. Nearby table 3 is for **dialect instructions**. Its Morocco row is printed as “Moroc”. For this row check the ranking against the table and flag the discrepancy with the statement on page 8.

```json
{
  "table_checks": [
    {
      "page": 9, "caption": "Table 3: Avg human eval correctness",
      "scope": "Dialect instructions, human ratings, M4 is Claude-3-5-Sonnet.",
      "columns": ["M1", "M2", "M3", "M4", "M5"],
      "rows": [
        {"label": "Moroc", "values": ["4.55", "2.87", "4.44", "6.23", "3.10"], "maximum": ["M4"]},
        {"label": "Syria", "values": ["3.27", "3.40", "4.03", "4.65", "2.27"], "maximum": ["M4"]}
      ]
    }
  ]
}
```

Use the same `verify_sources.py` command. It requires adjacent unique single-token headers on one line, an exact label immediately before the cells, and a unique caption prefix of at least three tokens on one line below the table, extending under the columns. Copy values as displayed strings, including trailing zeros. The verifier checks horizontal alignment and order and returns cell coordinates. For comparable columns, `maximum` or `minimum` lists all displayed ties in column order. Such a rank applies only to the supplied columns at printed precision. Do not rank metrics with different units or incomparable populations. Review the scope, column legend, units, omitted methods, uncertainty and footnotes manually. For spanning headers, scanned pages or ambiguous panels, retain the page anchors and a separate manual transcription checked by a second reader.

## Use in the pipeline

- Fill the regular research fields in `knowledge_matrix`. Supply `read_fulltext: true` only after an actual read. The Idea Lab CLI resolves canonical `logs/idea_lab/idea-lab.json` from the project root. A standalone input file resolves PDF paths from its own directory.
- Keep the same source identity, claim and anchors in `logs/literature_evidence.jsonl`. Citation audit, paper quality and final delivery recheck declared anchors. At revision time, reopen the original PDF, check the precise assertion in the **current** draft and identify a limitation or alternative reading. A change in what is claimed can invalidate a citation even when the file hash is unchanged.
- Use exact source numbers, including signs and full precision, as anchors. Round only in the prose. Very short strings are ambiguous. Prefer the table name, system and a distinguishing number or a short unique phrase together. The verifier can locate these anywhere on the page. It cannot determine which row or column contains a number.
- Treat opt-in location checks as one layer of evidence. A working DOI alone does not identify the right comparison. Locate original data and tasks, distinguish replications from adaptations, and disclose a conflict between the text and appendix. Do not package private papers with a public release.
