# ACL Prose Quality

Read this before drafting, revising, compressing, or presentation-adapting any
paper text. It is the local writing standard for this skill; it synthesizes the
press-release principle, CCF/Nature-style scientific writing, and de-AI editing
without importing an external skill.

For claim-to-evidence strength and headline/supporting/table-only number roles,
use `references/claim-and-style.md` together with this file.

## 1. Organize Around the Strongest Verified Contribution

Treat the paper as a scientific presentation, not a project log or a defensive
self-audit. Identify the strongest contribution that the saved evidence actually
supports, then organize the problem, method, results, and discussion around it.

Do not present every experiment evenly. Do not narrate the order in which the
team tried things. Do not volunteer weaknesses that the evidence does not
require the paper to discuss.

The argument chain is:

```text
important problem
→ concrete gap in prior work
→ proposed insight or mechanism
→ evidence that isolates the mechanism
→ bounded implication
```

Every contribution must point to a later table, figure, experiment, proof, or
analysis. A claim without an evidence pointer is a draft note, not paper prose.

## 2. Anti-Defensive Decisions

When the evidence is weaker than the original story, use this decision ladder:

1. delete material unrelated to the central claim;
2. narrow the claim to the condition the evidence supports;
3. report the prespecified outcome and identify analyses motivated by its result as exploratory;
4. describe a real trade-off or application boundary;
5. reorganize experiments so the strongest evidence carries the main result;
6. restructure the paper around the result that is actually established;
7. state a limitation only when it is unavoidable, material to the core
   conclusion, or required by the venue.

Avoid reflexive self-weakening such as "unfortunately", "only", "still far
behind", "limited effect", or a warning appended to every section. Preserve
calibrated uncertainty, fair-comparison constraints, negative results that are
load-bearing, and required disclosures.

Do not attack the paper on the reviewer's behalf. If a result does not support a
contest, do not make that contest the main story.

## 3. De-AI Editing

These are structural editing targets, not a blacklist of individual words.

- Replace "not X but Y" with the positive claim unless the negative half
  corrects a belief the reader actually holds.
- Delete one-line dramatic closers that repeat the previous paragraph.
- Break forced triads unless the meaning genuinely has three parts.
- Replace em dashes and en dashes with a period, comma, colon, or parentheses.
  Keep them only inside code, commands, paths, quotations, or a supplied style
  sample that uses them.
- Remove staged openings such as "let us dive in", "here is what you need to
  know", or "the real question is".
- Remove empty phrases such as "at its core", "what really matters", "a testament
  to", "pivotal", "crucial", "groundbreaking", or "rich landscape" unless the
  technical meaning requires them.
- Do not use bold labels as decoration or turn every paragraph into a vertical
  list.
- Remove chatbot residue, drafting notes, knowledge-limit disclaimers, and
  descriptions of how the document was assembled.
- Vary sentence length. Prefer concrete subjects and verbs. Use "is", "are", and
  "has" when they are the accurate verbs.

Keep terms such as "robust", "significant", "novel", and "efficient" when they
have a precise technical definition or a verified comparison. Do not trade an
accurate hedge for false confidence.

## 4. Scientific Prose Rules

- State the problem, mechanism, and evidence directly. Do not write reviewer
  reassurance or an imagined objection dialogue.
- Use active voice when it clarifies the actor. Passive voice is acceptable when
  the actor is unknown or irrelevant.
- Do not call a result "significant" without a statistical test or a defined
  operational meaning.
- Do not call a component "our method" when it is an oracle, executor, retrieval
  upper bound, or data constructor. Label it accurately.
- Do not claim state of the art without a matched comparison from saved results.
- Separate planned work from completed evidence. A missing result stays missing.
- Preserve equations, symbols, dataset counts, metric direction, units, citation
  keys, and uncertainty exactly.
- Use tables and figures for data; use prose for the relationship the reader
  should understand.

## 5. Section Jobs

### Abstract

Use four moves: context, gap, proposed route, and validated headline result.
Include a number only when it is verified and consistent with the final tables.
Do not end with a generic future-work sentence.

### Introduction

Build four units: problem, prior-work gap, proposed insight, and contributions.
Make the contribution list specific and evidence-linked. Do not begin with a
long generic background or an early apology about limitations.

### Related Work

Organize by 2-4 technical themes. For each theme, state what prior work covers,
what remains unresolved, and the smallest defensible difference. Do not list
papers one by one.

### Method

Define the task, inputs, outputs, assumptions, mechanism, training/inference
procedure, and complexity. Keep the notation consistent with the equations,
code, and framework figure. Explain why each module is needed, not merely what
it is called.

### Experiments

Report data and splits, baselines, metrics, main results, ablations, and error
analysis. Each experiment must answer a claim or rule out an alternative.
Describe the result before interpreting it. Do not write the result story before
the final table exists.

### Conclusion

Summarize what was solved, what evidence establishes, and the bounded
implication. Do not introduce a new result, a new method, or a sudden list of
weaknesses.

### Limitations

State the actual scope, assumptions, failure modes, and unresolved external
constraints. Keep it after the conclusion and before references. Do not turn it
into a second Results section or a defensive disclaimer.

## 6. Revision Loop

For each section or subsection:

1. mark the AI-like and defensive patterns;
2. identify the paragraph's scientific message;
3. rewrite the paragraph around that message;
4. verify every number, citation, term, and claim boundary against saved
   artifacts;
5. read the result once for rhythm and specificity;
6. scan again for contrasts, closers, triads, dashes, inflated significance,
   and generic transitions;
7. integrate and compile the affected pages.

Do not patch flagged phrases one at a time. Rewrite the paragraph when its main
point is unclear.

## 7. Boundary

This reference improves expression. It does not create evidence, resolve a
missing citation, turn a null result into a positive result, or authorize a
claim that the artifacts do not support. When prose and evidence conflict, repair
the evidence or narrow the claim; do not polish the conflict away.
