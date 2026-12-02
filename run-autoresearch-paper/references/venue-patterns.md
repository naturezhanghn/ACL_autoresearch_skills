# Venue and Section Patterns in a 30-Paper ACL-Family Corpus

Use this reference when choosing a main-conference, Findings, Industry, or regional
venue target, and when calibrating a paper section to that target. The evidence is
a project-local, curated 30-paper reading corpus; it is not a random sample or a
causal study of acceptance decisions. Resolve that corpus from the project input,
not from a hard-coded user path in the reusable skill. These patterns are working
hypotheses to check against the current primary literature, not acceptance rules.

## 1. Venue Distribution

| Venue family | Count | Papers in this corpus |
| --- | ---: | --- |
| ACL main | 5 | TAT-QA (2021), multilingual historical event extraction (2023), Not All Countries Celebrate Thanksgiving (2024), Past Meets Present (2025), Can LLMs Act as Historians? (2026) |
| ACL Findings | 7 | EconNLI (2024), Do Zombies Understand? (2024), SANSKRITI (2025), SEA-HELM (2025), Do LLM Agents Really Mimic Humans? (2026), PrinciplismQA (2026), PolicyLLM (2026) |
| EMNLP main | 7 | FinQA (2021), PHD (2023), Who Holds the Pen? (2025), Large Language Models Threaten Language's Epistemic and Communicative Foundations (2025), InterIDEAS (2025), SAGE (2026), EPA tipline routing (2025) |
| EMNLP Findings | 3 | GPT Deciphering Fedspeak (2023), Cross-Cultural Transfer of Commonsense Reasoning (2025), Why are all LLMs Obsessed with Japanese Culture? (2026) |
| NAACL main / Findings | 1 / 1 | This Land is {Your, My} Land (main, 2024); HUE (Findings, 2022) |
| EMNLP Industry | 1 | LLMs for public-funding review (2025) |
| LREC / LREC-COLING | 1 / 1 | BankMathBench (LREC 2026); PSE v1.0 (LREC-COLING 2024) |
| COLING / RANLP / PROPOR | 1 / 1 / 1 | AdminSet and AdminBERT (COLING 2025); Wittgenstein comparative analysis (RANLP 2025); citizen-service association (PROPOR 2026) |

Counting note: FinQA has no venue footer in the supplied PDF but is treated here
as EMNLP 2021 main based on its bibliographic record. The corpus contains 30
papers across 2021–2026; the mix is not balanced by venue or year.

## 2. Paper-Level Map

The type labels are the primary contribution inferred from the abstract and body,
not mutually exclusive categories.

| Paper | Venue | Primary type | Reusable pattern |
| --- | --- | --- | --- |
| Cross-Cultural Transfer of Commonsense Reasoning | Findings EMNLP 2025 | resource + analysis | Match cultural source and target explicitly; test transfer rather than only reporting a bias score. |
| Why are all LLMs Obsessed with Japanese Culture? | Findings EMNLP 2026 | resource + analysis | Control prompt language and sample location; trace when a bias emerges in training. |
| This Land is {Your, My} Land | NAACL main 2024 | resource + analysis | Name a new bias construct and construct targeted multilingual probes around it. |
| SANSKRITI | Findings ACL 2025 | resource | A large, taxonomy-driven cultural benchmark can stand as a useful resource without a new modeling mechanism. |
| SEA-HELM | Findings ACL 2025 | resource | Integrated suites and leaderboards are infrastructure contributions; they need unusually strong coverage and reproducibility evidence. |
| Not All Countries Celebrate Thanksgiving | ACL main 2024 | resource + analysis | Compare in-culture and English-dominant responses to turn a broad concern into a measurable phenomenon. |
| FinQA | EMNLP main 2021 | resource + method | Expert-written questions plus gold reasoning programs make numerical reasoning auditable. |
| EconNLI | Findings ACL 2024 | resource + analysis | Pair causal classification with generation so the benchmark tests more than label recognition. |
| BankMathBench | LREC 2026 | resource | Difficulty tiers and a tool-augmented training study connect evaluation to a capability improvement. |
| Do LLM Agents Really Mimic Humans? | Findings ACL 2026 | analysis + method | Validate micro-level agent behavior against human data before trusting macro-level simulation claims. |
| GPT Deciphering Fedspeak | Findings EMNLP 2023 | application + analysis | Use an LLM to quantify a domain construct, but validate the extraction against a careful coding protocol. |
| TAT-QA | ACL main 2021 | resource + method | Introduce task, dataset, and a task-specific model as one coherent package. |
| Multilingual Event Extraction from Historical Newspaper Adverts | ACL main 2023 | resource | Sensitive historical data need provenance, content warnings, expert annotation, and a clear re-use policy. |
| PHD | EMNLP main 2023 | method + resource | Identify a representation mismatch and address it with both a new modeling approach and controlled synthetic data. |
| Can LLMs Act as Historians? | ACL main 2026 | resource + analysis | Expert rubrics and domain-specific tasks expose failures that generic knowledge benchmarks miss. |
| Who Holds the Pen? | EMNLP main 2025 | analysis | A controlled persona/event design and a theoretically grounded notion of caricature can carry an analysis paper. |
| Past Meets Present | ACL main 2025 | method + resource | Define the task, construct an evaluation set, and compare retrieval, generation, and self-training under one protocol. |
| HUE | Findings NAACL 2022 | resource + model | A low-resource historical language plus a domain-adapted model is a strong specialist resource, even without broad generality. |
| Do Zombies Understand? | Findings ACL 2024 | position | A thought experiment can clarify competing definitions; its contribution is conceptual, not a benchmark win. |
| PrinciplismQA | Findings ACL 2026 | resource | Expert-validated philosophical criteria plus a benchmark make a credible clinical-ethics evaluation. |
| From the Tractatus to Later Wittgenstein | RANLP 2025 | exploratory analysis | Zero-shot stylistic comparison is appropriate for a preliminary historical-philosophical probe. |
| Large Language Models Threaten Language's Epistemic and Communicative Foundations | EMNLP main 2025 | position + theory | New conceptual vocabulary and governance implications can be a main-conference contribution when the argument is broadly consequential. |
| InterIDEAS | EMNLP main 2025 | resource | Combine a new dataset with quantitative and qualitative analysis; the interdisciplinary object is the main novelty. |
| SAGE | EMNLP main 2026 | resource | A structured value space and multiple task types turn a cultural-philosophy benchmark into a general evaluation instrument. |
| PolicyLLM | Findings ACL 2026 | resource + method | A large cross-system benchmark plus a domain model is substantial, but the paper remains a domain-specific instantiation. |
| PSE v1.0 | LREC-COLING 2024 | resource | In a sensitive setting, the collection protocol and access conditions are part of the scientific contribution. |
| Not Your Typical Government Tipline | EMNLP main 2025 | deployment | A real agency partnership and operational routing metrics are stronger than an offline benchmark alone. |
| Leveraging LLMs to Streamline Public-Funding Review | EMNLP Industry 2025 | deployment | Report time saved, false positives, human oversight, and workflow integration rather than only model accuracy. |
| AdminSet and AdminBERT | COLING 2025 | resource + model | A domain corpus and domain-specific pretrained model form a complete resource contribution. |
| Bridging Citizens and Public Services | PROPOR 2026 | method + application | Start from an operational bottleneck and connect sparse/dense retrieval to a measurable service-association task. |

## 3. What Separates Main from Findings in This Corpus

### Main-conference pattern

The strongest main papers create at least one of the following:

- a new research object, construct, or task that other papers can reuse
  (geopolitical bias, cultural dominance, historical analogy, hybrid table-text QA);
- a new capability or method with a mechanism-level test
  (PHD, TAGOP, domain-specific models);
- a controlled analysis or position that changes how the field frames a problem
  (caricature in historical retellings; epistemic grounding of language);
- real-world evidence that crosses the boundary from benchmark to deployment
  (EPA tipline routing; public-funding review).

They usually present more than one of: a new construct, a resource, a method, a
controlled analysis, and a decisive experiment. The contribution is not merely
“we built a dataset” or “we applied an LLM.”

### Findings pattern

Findings papers in this corpus are often:

- strong domain resources whose primary novelty is coverage, taxonomy, or
  evaluation infrastructure rather than a new mechanism;
- careful analyses of one model family, one region, or one application;
- first open resources where access and annotation are the main contribution;
- exploratory or position work whose scope is narrower than a general claim;
- domain benchmarks with a model component that supports, but does not
  independently establish, a broad methodological advance.

Findings is not a proxy for small effort. SANSKRITI, SEA-HELM, and PolicyBench
are large. The more useful distinction is:

| Question | Main target | Findings target |
| --- | --- | --- |
| What changes if the paper disappears? | The field gains a new object, capability, or framing. | A subcommunity gains a better measurement, resource, or application. |
| How far does the claim travel? | Across tasks, languages, or subareas. | Within a domain, region, language, or workflow. |
| What is the decisive evidence? | Multiple models plus ablation, human/expert validation, or operational evidence. | Coverage, annotation quality, strong baselines, and a well-bounded failure analysis. |
| Typical failure | Broad claim with one benchmark or one model. | Strong resource described as a new general method. |

## 4. Section-by-Section Playbook

### Title

- Main: use a tension, question, construct, or named capability; the title can carry
  the finding (“Not All Countries Celebrate Thanksgiving”).
- Findings: a descriptive `X: A Benchmark/Dataset for Y` title is acceptable, but it
  should name the domain and evaluation target, not only an acronym.
- Regional/Industry: include the language, population, agency, or deployment context
  when it is part of the contribution.

### Abstract

- Main: problem → why existing work misses it → new object/method → decisive result →
  implication. Quantify the strongest result and state the scope.
- Findings: gap → precise resource/analysis/protocol → validation and baselines →
  what the community can now measure; avoid claiming a general method unless one is
  actually evaluated.
- Both: include dataset size, language/region coverage, model count, metric, and one
  headline number. Delete generic “extensive experiments” language.

### Introduction

- Main: four movements: motivating phenomenon, closest-work gap, proposed route,
  three contributions. At least one contribution should be conceptual or capability-
  level, not only a dataset count.
- Findings: narrow the gap to the actual resource/analysis. Two strong contributions
  are better than three inflated ones. State why the work is not merely a local
  application.
- Both: define the evaluation object before listing implementation details.

### Related Work

- Main: organize by competing formulations, not by paper chronology. Show which
  assumptions, metrics, and data each line of work uses.
- Findings: compare coverage, annotation protocol, language/region, and evaluation
  tasks. A table of prior resources is often more useful than prose.
- Both: the closest-work paragraph must state the smallest defensible difference and
  avoid “first” unless the primary-source search supports it.

### Method and Data

- Main resource/method: separate task definition, data construction, taxonomy,
  annotation, split unit, leakage control, model mechanism, and inference. Gold
  construction must not be the same component used as the proposed method.
- Findings resource: spend space on collection, inclusion/exclusion, expert review,
  inter-annotator agreement, and reproducible release conditions.
- Deployment: describe the human workflow, decision authority, escalation, and
  failure-handling path, not only the model prompt.
- Both: every dataset count in the method must match the dataset card and final
  tables.

### Experiments and Results

- Main: compare multiple models and strong task-specific baselines; include an
  ablation that removes the proposed mechanism; add error analysis, robustness, or
  human/expert validation where the claim requires it.
- Findings: show benchmark difficulty, coverage, saturation, and failure modes. A
  benchmark that every model solves or no model can attempt is not informative.
- Deployment/Industry: report operational metrics such as time saved, false-positive
  rate, review effort, throughput, and human override behavior.
- Both: report complete-test and subset results separately; do not call a balanced
  slice the full benchmark; include uncertainty or repeated-run variation when
  making comparative claims.

### Discussion

- Main: state the broader implication for the subfield and the conditions under
  which it should transfer.
- Findings: give concrete guidance for using the resource and identify the boundary
  of the measured population.
- Both: do not introduce a new result in the discussion.

### Conclusion

- Main: one sentence on the new object/capability/finding, one sentence on the
  strongest evidence, one sentence on the next question.
- Findings: one sentence on what is now measurable or operable, one sentence on
  validation, one sentence on scope.
- Avoid “we hope this inspires future work” as the main conclusion.

### Limitations and Ethics

- Main: discuss external validity, resource cost, model coverage, and deployment
  assumptions.
- Findings: discuss coverage gaps, annotation subjectivity, language/region bias,
  and why the resource should not be generalized beyond its sampling frame.
- Both: required disclosures belong once, in the Limitations/Ethics sections or
  artifact card, not as repeated defensive caveats in every paragraph.

### Appendix

- Put full taxonomy, annotation guidelines, prompt templates, extra ablations,
  adjudication examples, and reproduction commands here.
- Do not hide a necessary method definition or the only evidence for a headline
  claim in the appendix.

## 5. Venue Decision Rules

1. If the work introduces a reusable construct, task, or capability and has a
   decisive test, target a main conference.
2. If the main value is coverage, annotation, or a careful local measurement,
   target Findings or a resource venue and present it as such.
3. If the contribution is a real deployment, target the main conference when the
   operational evidence is central, or the Industry track when workflow impact and
   production constraints are the point.
4. If the contribution is a position or thought experiment, target Findings or a
   workshop unless it supplies a transferable formal framework or broad field-level
   implications.
5. If the work is region- or language-specific, a regional venue can be a better
   fit than forcing a general ACL claim.

## 6. Anti-Patterns

- “We introduce a benchmark” with no evidence that the benchmark is difficult,
  discriminating, or reusable.
- “We apply an LLM to domain X” with no domain-specific baseline, expert check, or
  operational outcome.
- A large dataset with no annotation protocol, leakage analysis, or negative
  examples.
- A position paper that lists concerns without a new distinction or testable
  implication.
- A deployment paper that reports only offline accuracy and hides human review,
  false positives, latency, and failure recovery.
- A Findings paper that claims main-conference generality from a single region,
  model, or prompt family.

## 7. Pre-Draft Audit

Before writing, record:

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

If the last field is only “the authors have a paper,” the venue target is probably
wrong or the contribution is not yet formulated.
