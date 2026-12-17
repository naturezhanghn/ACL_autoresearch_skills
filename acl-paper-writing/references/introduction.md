# Writing the ACL Introduction

Establish the problem, gap, idea and contribution before the reader reaches Related Work. Let the argument and page budget determine length. A word count alone cannot establish whether a necessary step is missing.

## Four Movements

1. **Concrete problem.** Start with the task, the input/output, and a real failure or measurement question. Avoid generic field background.
2. **Closest-work gap.** Credit the strongest prior line of work, then state the specific missing capability, measurement, or assumption.
3. **Idea and method.** State the observation or mechanism in plain language. Explain why it addresses the gap.
4. **Evidence and contributions.** Give the headline result and the contributions that follow from distinct pieces of evidence.

## Paragraph Plan

A typical 6-8 paragraph introduction:

| Paragraph | Job |
|---|---|
| 1 | Concrete task and why it matters now |
| 2 | Closest prior approach and its limitation |
| 3 | The key observation or problem decomposition |
| 4 | Proposed method/resource/evaluation at a high level |
| 5 | Main finding with the decisive comparison, scope or formal condition |
| 6 | Contribution list and scope |

Not every paper needs all six. A resource paper may spend two paragraphs on measurement and validation; a theory paper may spend more space on the formal gap.

## ACL-Specific Positioning

- Name the ACL subarea and the evaluation object: task, dataset, language, model, annotation, or metric.
- Compare against ACL-family work, not only generic ML baselines.
- State whether the contribution is a method, resource, evaluation layer, or analysis.
- If the paper is a resource, state the annotation protocol and validation.
- If the paper is an analysis, state the controlled comparison and what it rules out.
- Do not claim generality from one language, one model family, or one prompt.

## Rules

- Do not begin with "Large language models have attracted increasing attention."
- Do not list every related paper; leave detailed comparison to Related Work.
- Do not undermine the contribution with apologies or repeated disclaimers.
- Place conditions that bound an opening claim alongside it. Develop remaining threats to validity in Limitations.
- Every contribution must map to a section, table, figure, or saved result.
- Keep terminology consistent with the abstract and method.

## Self-Check

- Can a reader state the problem and gap after paragraph 2?
- Is the closest work named with a checkable difference?
- Does the method follow from the observation rather than appearing as a module list?
- Is each contribution backed by evidence in the body?
- Is the scope clear without a defensive ending?
