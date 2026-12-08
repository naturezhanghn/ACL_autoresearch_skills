# ACL Autoresearch Skills

[中文](README.md)

Start with the research question, identify an observation that distinguishes the competing explanations, and state what the evidence supports. The five skills work on the same research project and evidence version.

![Research workflow and four specialist skills](docs/architecture.png)

| Starting material | Entry point | Output |
|---|---|---|
| Idea or research plan | [Research orchestrator](acl-autoresearch/SKILL.md) | Closest-work comparison, data and metric definitions, pilot, recorded experiments and an evidence map |
| Missing research corpus | [Data collection](acl-data-collection/SKILL.md) | Bounded acquisition, source snapshot, dataset card, split and leakage checks |
| Method, examples or measured results | [Paper figures](acl-paper-figures/SKILL.md) | Concept figures from documented mechanisms, plots and matching tables from saved measurements |
| Evidence and sections to draft | [Paper writing](acl-paper-writing/SKILL.md) | Active section files, captions and citations tied to the evidence |
| Manuscript, reviewer concerns or delivery request | [Paper refinement](acl-paper-refinement/SKILL.md) | Verified revisions and a rebuilt manuscript, with an ARR report when preparing the final package |

For an existing project, give Codex the skill directory and the manuscript directory. For example:

```text
Use $acl-paper-refinement on this paper. Follow the includes in paper/main.tex.
Identify the question, comparison and supported conclusion, check them against
results and figures, revise the affected sentences, and rebuild the working PDF
with the project's build command. Preserve the baseline for comparison.
```

A changed measurement can affect the table, caption, result paragraph, abstract and conclusion. A wording change needs the source behind that sentence and its cross-references. Report a negative or inconclusive finding when it answers the research question.

For a new project, provide this directory or ask Codex to install the collection from its repository. Ask `$acl-autoresearch` to verify the closest work and data, define a falsifying observation, and pilot the experiment before writing up its results. A focused request can enter a specialist directly. [Repository](https://github.com/naturezhanghn/ACL_autoresearch_skills)

The full-paper project targets are eight body pages for long papers and four for short papers. Verify the current submission cycle and author declarations before delivery. [Phase and artifact map](docs/workflows.md) · [Skill registry](SKILLS.yaml)

To check the collection itself, run `python3 -B validate_collection.py` from its root with the [listed dependencies](requirements.txt). This validates entry points, local references, script syntax and schemas. Use the manuscript's evidence and build checks to assess a paper.
