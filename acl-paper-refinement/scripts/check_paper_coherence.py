#!/usr/bin/env python3
"""Check active manuscript sources for empty tables/sections and unresolved appendix links."""
import argparse
import json
from pathlib import Path
import re

from manuscript import manuscript_text

SECTION = re.compile(r"\\(?P<kind>(?:sub)*section)\*?\s*(?:\[[^\]]*\]\s*)?\{(?P<title>[^{}]+)\}")
LABEL = re.compile(r"\\label\s*\{([^{}]+)\}")
REFERENCE = re.compile(r"\\(?:ref|autoref|[cC]ref|[cC]pageref|pageref)\*?\s*\{([^}]+)\}")
RULE = re.compile(r"\\(?:toprule|bottomrule|midrule|hline)\b|\\(?:cmidrule(?:\([^)]*\))?|cline)\{[^{}]+\}")
PLACEHOLDER = re.compile(r"\s*(?:[-–—?]+|N\s*/\s*A|TBD|TODO|\\textemdash\{?\}?|\\ldots)?\s*", re.I)
TABLE = re.compile(r"\\begin\{tabular\}(?:\[[^\]]*\])?\s*\{(?:[^{}]|\{[^{}]*\})*\}(.*?)\\end\{tabular\}", re.S)


def empty_table(body):
    with_header = re.split(r"\\midrule\b", body, maxsplit=1)
    rows = [r for r in re.split(r"\\\\(?:\[[^\]]*\])?", RULE.sub("", with_header[-1])) if r.strip()]
    if len(with_header) == 1 and len(rows) > 1:
        rows = rows[1:]
    for row in rows:
        cells = re.split(r"(?<!\\)&", row)
        values = cells[1:] if len(cells) > 1 else cells
        if any(not PLACEHOLDER.fullmatch(v.strip().strip("$")) for v in values):
            return False
    return True


def audit_coherence(tex_path):
    errors, warnings = [], []
    try:
        text = manuscript_text(tex_path)
    except (ValueError, OSError) as exc:
        return {"tex": str(tex_path), "verdict": "BLOCKED", "errors": [str(exc)], "warnings": []}
    text = text.split(r"\end{document}", 1)[0]
    if r"\begin{document}" in text:
        text = text.split(r"\begin{document}", 1)[1]
    for pattern in [r"\bP is null;", r"\[TODO\b|\b(?:TBD|FIXME)\b"]:
        m = re.search(pattern, text)
        if m:
            errors.append(f"draft residue: {m[0]}")
    for m in re.finditer(r"\bgpu_busy\.py\b|\brevision-[a-z]\b", text):
        warnings.append(f"check whether '{m[0]}' is an internal working name")

    for i, tab in enumerate(TABLE.finditer(text), 1):
        if empty_table(tab[1]):
            errors.append(f"tabular #{i} contains only blank or placeholder data cells")

    headings = list(SECTION.finditer(text))
    for i, heading in enumerate(headings):
        next_heading = headings[i + 1] if i + 1 < len(headings) else None
        after = text[heading.end():next_heading.start() if next_heading else len(text)]
        after = re.split(r"\\(?:bibliography|appendix|end\{document\})\b", after)[0]
        after = re.sub(r"\\(?:label|index)\s*\{[^{}]+\}|\\(?:clearpage|newpage|noindent)\b", "", after)
        if next_heading and len(next_heading["kind"]) > len(heading["kind"]):
            continue
        if not after.strip():
            errors.append(f"empty {heading['kind']}: '{heading['title']}'")

    body, separator, appendix = text.partition(r"\appendix")
    if separator:
        linked = {k.strip() for group in REFERENCE.findall(body) for k in group.split(",")}
        app_sections = [m for m in SECTION.finditer(appendix) if m["kind"] == "section"]
        conclusions = [m for m in SECTION.finditer(body) if re.fullmatch("Conclusions?", m["title"], re.I)]
        future_text = ""
        if conclusions:
            section_end = SECTION.search(body, conclusions[-1].end())
            conclusion = body[conclusions[-1].end():section_end.start() if section_end else len(body)]
            future_text = " ".join(re.findall(r"\bfuture work\b[^.]*", conclusion, re.I)).lower()
        for i, heading in enumerate(app_sections):
            letter = chr(ord("A") + i)
            stop = app_sections[i + 1].start() if i + 1 < len(app_sections) else len(appendix)
            labels = set(LABEL.findall(appendix[heading.end():stop]))
            named = re.search(rf"\b(?:Appendix|Appendices)[~\s]+{letter}\b", body)
            if labels.isdisjoint(linked) and not named:
                warnings.append(f"orphaned Appendix {letter} ('{heading['title']}'): verify a main-text link")
            words = set(re.findall(r"[a-z]{5,}", heading["title"].lower())) - {
                "additional", "analysis", "appendix", "details", "results", "experiment", "experiments"}
            if any(re.search(rf"\b{word}\b", future_text) for word in words):
                warnings.append(f"compare conclusion future work with Appendix {letter} ('{heading['title']}')")
    return {"tex": str(tex_path), "verdict": "BLOCKED" if errors else "PASS",
            "errors": errors, "warnings": warnings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tex", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    payload = audit_coherence(args.tex)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 3 if payload["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
