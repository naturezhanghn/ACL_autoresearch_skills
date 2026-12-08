# Writing into the ACL LaTeX Template

For an existing paper, follow its active main file, includes and build command. For a new project, use the ACL template bundled with `acl-autoresearch` under `../acl-autoresearch/assets/acl-style-files-master/`. Do not use a non-ACL author kit or section layout. Start from the ACL sample and keep its two-column structure.

## Prepare the Project

```bash
python3 acl-autoresearch/scripts/setup_acl_template.py --target paper --engine latex
```

The script copies `acl.sty`, `acl_natbib.bst`, the official sample files, and creates `paper/main.tex`. Use `--engine lualatex` only when the paper needs LuaLaTeX. Never edit the style files.

The paper directory should look like:

```text
paper/
├── main.tex
├── refs.bib
├── acl.sty
├── acl_natbib.bst
├── sections/           # optional, one file per section
└── figures/final/      # optional
```

## Main File

Keep review mode and anonymous authors:

```latex
\documentclass[11pt]{article}
\usepackage[review]{acl}
\usepackage{booktabs}
\usepackage{graphicx}
\usepackage{amsmath}
\usepackage{url}

\title{...}
\author{Anonymous ACL Submission}

\begin{document}
\maketitle
\begin{abstract}
...
\end{abstract}

\section{Introduction}
...

\section{Related Work}
...

\section{Method}
...

\section{Experiments}
...

\section{Conclusion}
...

\section*{Limitations}
...

\bibliography{refs}

\appendix
...
\end{document}
```

Use `\input{sections/<name>}` when the project already uses section files. Preserve existing labels and citation keys.

## Sections

- Abstract: one paragraph inside `\begin{abstract}...\end{abstract}`.
- Introduction: `\section{Introduction}` with `\label{sec:intro}`; paragraphs only, with an optional contribution list.
- Related Work: thematic paragraphs with `\paragraph{}` run-in headings.
- Method: task definition, mechanism, equations, and a framework-figure reference.
- Experiments: data/splits, metrics, baselines, main results, ablations, and analysis.
- Conclusion: supported summary, no new results.
- Limitations: required after the conclusion and before References.
- Ethical Considerations: optional, after Limitations.

## Citations

Use `\citep{}` and `\citet{}` with the ACL natbib style. Verify the files declared in the active bibliography command. New projects may use `paper/refs.bib`. Cite only keys that exist. For a missing reference write `[TODO: cite ...]`; never invent a key.

## Figures and Tables

- Use `figure` for a single column and `figure*` for a full-width float.
- Use `\includegraphics[width=\columnwidth]{...}` or `width=\textwidth` with a relative path.
- Use `booktabs` (`\toprule`, `\midrule`, `\bottomrule`) for tables.
- Cite every float in the body and place its caption with the float.
- Missing results stay `[TODO]` or a framed placeholder; never invent a curve or screenshot.

## Compile and Check

```bash
cd paper
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
```

If `latexmk` is unavailable, run `pdflatex`, `bibtex`, then `pdflatex` twice. Check undefined references, missing figures, overfull boxes, and the selected paper-type body target before References. The page count excludes References and Appendix.

## Checks

- Body exactly 8 pages before References for a long paper (4 for short).
- Limitations before References.
- Anonymous author block and no self-identifying links.
- `python3 scripts/check_draft.py <section files>` and `python3 scripts/check_figures.py paper/main.tex`.
- Final PDF embeds the current figures and contains no template example text.
