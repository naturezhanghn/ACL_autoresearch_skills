# ACL-Family Venue and Section Patterns

Use this reference when choosing an ACL-family target and calibrating a paper's
claim, evidence, and section structure to that target. These are working
patterns, not acceptance rules. Verify the live call for papers for the exact
venue and cycle.

## 1. Venue families

| Target | What the venue primarily rewards | Evidence it usually expects |
| --- | --- | --- |
| ACL / NAACL / EMNLP main | A reusable construct, capability, method, analysis, or field-level finding | A decisive comparison plus mechanism-level or external validation |
| Findings | A solid resource, bounded analysis, application, or narrower methodological advance | Strong coverage, careful baselines, clear scope, and reproducible artifacts |
| Industry track | A real workflow or deployment problem | Operational outcomes, human oversight, failure handling, cost, and latency |
| EACL / AACL / COLING / regional venues | Language, region, or community expertise | Language-specific resources, protocols, and evaluation |
| LREC-COLING and resource venues | Corpus construction, annotation, and infrastructure | Documentation, licensing, annotation quality, and reuse evidence |
| Workshops | Early-stage, position, or community-specific work | A clear question and honest preliminary evidence |

Main and Findings are not quality labels. A large resource can be a Findings
paper when its contribution is coverage and infrastructure rather than a new
capability. A small controlled study can be a main-conference paper when it
changes how the field frames a problem.

## 2. Contribution types

Name the primary contribution before choosing the venue:

- **Method**: a new mechanism, training procedure, or inference rule. Needs a
  matched comparison and a mechanism-removing ablation.
- **Capability**: a task that current models cannot perform. Needs a controlled
  task definition, strong baselines, and failure analysis.
- **Resource or benchmark**: a dataset, annotation layer, or evaluation suite.
  Needs a construct, collection and annotation protocol, split and leakage
  controls, baselines, and a reason the resource is reusable.
- **Measurement or evaluation**: a new metric or protocol. Needs a definition,
  comparison with existing measures, and evidence that the measure tracks the
  intended behavior.
- **Analysis or mechanism**: an explanation of observed model behavior. Needs
  controlled probes and alternative explanations.
- **Theory**: a formal claim, bound, or analysis. Needs stated assumptions, a
  complete proof, and an empirical or synthetic check where applicable.
- **Position**: a new distinction or argument. Needs a testable implication, not
  only a list of concerns.
- **Deployment**: a real system or workflow. Needs operational evidence and
  human-oversight analysis.

## 3. Main versus Findings

| Question | Main target | Findings target |
| --- | --- | --- |
| What changes if the paper disappears? | The field gains a new object, capability, or framing. | A subcommunity gains a better measurement, resource, or application. |
| How far does the claim travel? | Across tasks, languages, models, or subareas. | Within a domain, region, language, or workflow. |
| What is the decisive evidence? | Multiple models plus ablation, human/expert validation, or operational evidence. | Coverage, annotation quality, strong baselines, and a bounded failure analysis. |
| Typical failure | A broad claim supported by one benchmark or one model. | A strong resource described as a new general method. |

Write the claim at the level the evidence can defend. A venue label never
upgrades a result.

## 4. Section playbook

### Title

Use a tension, question, construct, or named capability when the finding can
carry it. A descriptive `X: A Benchmark/Dataset for Y` title is appropriate for
a resource when it names the domain and evaluation target. Regional and
industry papers should include the language, population, agency, or deployment
context when that context is part of the contribution.

### Abstract

Use four moves: problem, why existing work misses it, the new object or method,
and the strongest validated result with its scope. Include dataset size,
language or region coverage, model count, metric, and one headline number only
when they are verified. Delete generic "extensive experiments" language.

### Introduction

Use four movements: a concrete motivating phenomenon, the closest-work gap, the
proposed route, and roughly three evidence-linked contributions. At least one
contribution should be conceptual, capability-level, or reusable, not only a
dataset count. Define the evaluation object before implementation details.

### Related Work

Organize by competing formulations or technical themes, not by chronology.
State what each line of work assumes, measures, and covers. The closest-work
paragraph must name the smallest defensible difference and avoid "first" unless
a primary-source search supports it.

### Method and Data

Separate task definition, data construction, taxonomy, annotation, split unit,
leakage control, model mechanism, training, and inference. Gold construction
must not be the same component used as the proposed method. For a resource,
spend space on inclusion and exclusion rules, expert review, agreement, and
release conditions. Every dataset count must match the dataset card and final
tables.

### Experiments and Results

Compare multiple models and strong task-specific baselines. Include an ablation
that removes the proposed mechanism and an error analysis that bounds the
claim. Report complete-test and subset results separately. Do not call a
balanced slice the full benchmark. Include uncertainty or repeated-run
variation when making comparative claims. For a deployment paper, report time,
false-positive cost, review effort, throughput, and human override behavior.

### Discussion

State the broader implication and the conditions under which it should travel.
Do not introduce a new result here.

### Conclusion

Give one sentence on the new object or finding, one on the strongest evidence,
and one on the next question. Avoid "we hope this inspires future work" as the
main conclusion.

### Limitations and Ethics

Discuss external validity, resource cost, model coverage, annotation
subjectivity, language or region bias, and deployment assumptions. Put required
disclosures here once, not as repeated defensive caveats in every paragraph.

### Appendix

Put full taxonomy, annotation guidelines, prompt templates, extra ablations,
adjudication examples, and reproduction commands here. Do not hide a necessary
method definition or the only evidence for a headline claim in the appendix.
Delete appendix material that does not support a body claim or a concrete
reproducibility or ethics requirement.

## 5. Venue decision rules

1. If the work introduces a reusable construct, task, or capability and has a
   decisive test, target a main conference.
2. If the main value is coverage, annotation, or a careful local measurement,
   target Findings or a resource venue and present it as such.
3. If the contribution is a real deployment, target the main conference when
   operational evidence is central, or the Industry track when workflow impact
   and production constraints are the point.
4. If the contribution is a position or thought experiment, target Findings or a
   workshop unless it supplies a transferable formal framework or broad
   field-level implications.
5. If the work is region- or language-specific, a regional venue can be a better
   fit than forcing a general ACL claim.

## 6. Anti-patterns

- "We introduce a benchmark" with no evidence that it is difficult,
  discriminating, or reusable.
- "We apply an LLM to domain X" with no domain-specific baseline, expert check,
  or operational outcome.
- A large dataset with no annotation protocol, leakage analysis, or negative
  examples.
- A position paper that lists concerns without a new distinction or testable
  implication.
- A deployment paper that reports only offline accuracy and hides human review,
  false positives, latency, and failure recovery.
- A Findings paper that claims main-conference generality from a single region,
  model, or prompt family.

## 7. Pre-draft audit

Record before writing:

```text
venue_target:
primary_contribution:
new_object_or_capability:
closest_work:
decisive_evidence:
coverage_boundary:
strongest_baseline:
human_or_external_validation:
what_changes_if_the_paper_disappears:
```

If the last field is only "the authors have a paper," the venue target is
probably wrong or the contribution is not yet formulated.
