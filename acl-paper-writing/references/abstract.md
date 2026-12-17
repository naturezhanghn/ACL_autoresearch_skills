# Writing the ACL Abstract

State the problem, contribution, key idea and decisive evidence in a self-contained paragraph. Match the current venue instructions. Length hints are editorial prompts. A concise diagnostic or formal result can need fewer words.

## Default Arc

A [same-year and same-track comparison](../../acl-autoresearch/references/resource-and-evaluation-lessons.md#how-to-use-evidence-about-reviewing) found a percent sign in 49 of 251 abstracts with a public distinction and 48 of 251 approximate topic matches. Choose the evidence that makes the claim interpretable. Avoid optimizing the text for those surface markers.

`Setting -> Gap -> Method/measurement -> Result -> Implication`

Variants:

- **Method paper:** task -> limitation of current methods -> proposed mechanism -> headline result.
- **Resource paper:** measurement gap -> dataset/benchmark -> validation -> what the community can now measure.
- **Analysis paper:** accepted assumption -> counter-evidence or new construct -> controlled study -> implication.

## Sentence Jobs

1. State the task or phenomenon in concrete terms.
2. Name the gap and why it matters.
3. Introduce the method, dataset, or evaluation layer.
4. Give the strongest supported result. For a method, name the comparator and measured effect. For a diagnosis, show the failure and the control. For a theorem, state the conclusion and its assumptions.
5. End with the implication or what changes for ACL research.

## Rules

- Use the same claim and strength as the introduction and conclusion.
- Keep the abstract self-contained; avoid unexplained acronyms.
- Include a number when it clarifies the finding. Use the same population, units and precision as the saved evidence. A formal claim needs no invented percentage. A paired interval admitting material benefit and harm leaves the direction unresolved. To claim practical equivalence, justify the margin and use the appropriate test or interval inside that margin.
- State the scope in the task or result sentence; do not append a generic limitations sentence.
- If failure or lack of resolution answers the question, state the comparison and uncertainty in the result sentence.
- Avoid "we hope this inspires future work" and generic field background.
- Do not claim SOTA, first, or generality beyond the evaluated setting.

## ACL-Specific Checks

- The task is recognizably an NLP/ACL task, not a generic ML demo.
- Data, language, model family, and evaluation unit are clear when they bound the claim.
- The contribution is a method, resource, evaluation, or analysis, not "we apply an LLM."
- The final sentence says what the result establishes, not merely that experiments were run.

## Example Skeleton

> [Task] is usually evaluated as [current formulation], but [gap] because [reason]. We introduce [method/resource], which [mechanism] and [scope]. On [data/setting], it achieves [headline result] and [second result]. This shows [supported implication] for [ACL subarea].

Do not copy the skeleton verbatim; preserve the supplied facts and terminology.
