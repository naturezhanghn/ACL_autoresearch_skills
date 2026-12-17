# ACL Prose Style Rules

Write direct scientific prose. The goal is clarity and trust, not decoration.

## Voice

- Prefer "We study", "We introduce", "The results show", or a concrete subject.
- Avoid third-person manuscript narration such as "This paper proposes" unless the venue requires it.
- Use one canonical term for each concept, dataset, metric, and module.
- Keep sentences at a readable length; mix short pivots with fuller explanatory sentences.

## Paragraphs

- Give each paragraph one message. Read each sentence in order: does it introduce the object, explain the comparison, present evidence, or draw a warranted inference? Move or remove sentences whose role belongs elsewhere.
- Put the claim or observation first when the paragraph develops it.
- Use the reason, mechanism, evidence, and consequence in that order.
- Delete a sentence that adds no fact, relation, or qualification.
- Avoid repeated caveats across the abstract, introduction, results, and conclusion.

## Claim Language

- Use strong verbs only when the evidence supports them.
- State the setting when it changes interpretation.
- Do not use "novel", "powerful", "significant", or "substantial" without a concrete meaning.
- Do not write "we merely", "only a simple extension", or "unfortunately".
- Do not end every paragraph with a limitation.

## ACL Formatting

- Review repeated interruptions or long asides for clarity. An em dash alone does not warrant a blocking edit. Keep terminology, quotations and official titles accurate.
- Numeric ranges use an en dash.
- Keep abbreviations consistent.
- Use `\citep{}`/`\citet{}` correctly and never cite a key that is absent from `refs.bib`.
- Use `booktabs` tables and `figure`/`figure*` floats.
- The body is exactly 8 pages before References for a long paper (4 for a
  short paper).

## Common Problems

- A paragraph that lists modules without explaining why each exists.
- An abstract dominated by numbers and missing the problem or mechanism.
- A contribution list that repeats the results paragraph.
- A conclusion that introduces a new limitation or a new result.
- A table caption that says only "Results."
- A figure caption that does not state the setting, denominator, or takeaway.

## Final Read

Read the section once for the scientific argument. Then run `scripts/check_draft.py` and `scripts/style_metrics.py` as review aids, not as a substitute for judgment.
