"""Inventory the working manuscript and verify the editorial record for a new ACL long paper."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from manuscript import manuscript_text
from pdf_layout import body_page_target, gate_value

RECORD = "reviews/first_delivery.json"
TABLE = re.compile(r"\\begin\{(table\*?|longtable|tabularx?|tabular\*|sidewaystable\*?|wraptable)\}(.*?)\\end\{\1\}", re.S)
BREAK = re.compile(r"\n\s*\n|\\par\b|(?=\\(?:sub)*section\*?\{|\\paragraph\*?\{)")
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\\(\x60])|(?<=[。！？])")
LAYOUT_THRESHOLD = float(gate_value("first_delivery", "min_column_fill", 0.90))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def passage_rows(text):
    for block in BREAK.split(text):
        block = block.strip()
        if block and re.search(r"[^\W\d_]", block):
            sentences = [s.strip() for s in SENTENCE.split(block) if s.strip()]
            yield {"kind": "passage", "sentences": sentences}


def inventory(source):
    body = source.partition(r"\begin{document}")[2].partition(r"\end{document}")[0]
    # Include the title declared before the document environment.
    preamble = source.partition(r"\begin{document}")[0]
    title = re.search(r"\\title(?:\[[^\]]*\])?\s*\{", preamble)
    if title:
        start = title.end()
        depth = 1
        for end in range(start, len(preamble)):
            c = preamble[end]
            if c in "{}" and preamble[end - 1] != "\\":
                depth += 1 if c == "{" else -1
                if not depth:
                    body = preamble[start:end] + "\n\n" + body
                    break
    body = re.sub(r"\\begin\{thebibliography\}.*?\\end\{thebibliography\}", "", body, flags=re.S)
    body = re.sub(r"\\(?:bibliography|bibliographystyle|label)\{[^{}]*\}|\\(?:maketitle|clearpage|appendix)\b", "", body)
    units = []
    end = 0
    for table in TABLE.finditer(body):
        units.extend(passage_rows(body[end:table.start()]))
        units.append({"kind": "table", "tex": table[0]})
        end = table.end()
    units.extend(passage_rows(body[end:]))
    return units


def snapshot(root, pdf):
    source = manuscript_text(root / "paper/main.tex")
    units = inventory(source)
    if not units:
        raise ValueError("No active prose or tables; inspect the expanded main document")
    return {"active_tex_sha256": digest(source.encode()), "pdf_sha256": digest(pdf.read_bytes()),
            "motivation": "", "page_eight_inspection": "", "units": [
                dict(unit, rationale="", **({"sentence_notes": [""] * len(unit["sentences"])}
                    if unit["kind"] == "passage" else {"evidence": ""})) for unit in units]}


def occupied_depths(pdf):
    """Measure the last occupied text line or graphic in both ACL body columns (footer excluded)."""
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    with fitz.open(pdf) as doc:
        last_body_page = body_page_target("long")
        if len(doc) < last_body_page:
            raise ValueError(f"Page {last_body_page} is missing")
        page = doc[last_body_page - 1]
        margin = 72 * 2.5 / 2.54  # bundled ACL geometry, in PDF points
        gutter = 72 * .6 / 2.54
        top, bottom = margin, page.rect.height - margin
        mid = page.rect.width / 2
        depths = []
        for left, right in [(margin, mid - gutter / 2), (mid + gutter / 2, page.rect.width - margin)]:
            pix = page.get_pixmap(clip=fitz.Rect(left, top, right, bottom), colorspace=fitz.csGRAY, alpha=False)
            pixels = pix.samples
            for y in reversed(range(pix.height)):
                line = pixels[y * pix.stride:y * pix.stride + pix.width]
                if sum(value < 180 for value in line) >= 4:
                    depths.append((y + 1) / pix.height)
                    break
            else:
                depths.append(0.0)
        return depths


def filled(value):
    return isinstance(value, str) and bool(value.strip())


def verify(root, pdf):
    expected = snapshot(root, pdf)
    path = root / RECORD
    if not path.is_file():
        raise ValueError(f"missing {RECORD}; prepare and complete the motivation review")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(record, dict) or any(record.get(k) != expected[k] for k in ("pdf_sha256", "active_tex_sha256")):
        raise ValueError("first-delivery review is stale; review the current sources and compiled PDF")
    if not all(filled(record.get(k)) for k in ("motivation", "page_eight_inspection")):
        raise ValueError(f"record the research motivation and visual inspection of both columns on page {body_page_target('long')}")
    rows = record.get("units")
    if not isinstance(rows, list) or len(rows) != len(expected["units"]):
        raise ValueError("first-delivery passage/table inventory is incomplete")
    for n, (row, unit) in enumerate(zip(rows, expected["units"]), 1):
        if not isinstance(row, dict) or row.get("kind") != unit["kind"] or not filled(row.get("rationale")):
            raise ValueError(f"unit {n}: missing motivation-based editorial decision")
        if unit["kind"] == "table":
            if row.get("tex") != unit["tex"] or not filled(row.get("evidence")):
                raise ValueError(f"unit {n}: check the current table against its source and the text")
            evidence = (root / row["evidence"]).resolve()
            if not evidence.is_relative_to(root.resolve()) or not evidence.is_file():
                raise ValueError(f"unit {n}: table evidence must name a project file")
        else:
            notes = row.get("sentence_notes")
            if (row.get("sentences") != unit["sentences"] or not isinstance(notes, list)
                    or len(notes) != len(unit["sentences"]) or not all(filled(note) for note in notes)):
                raise ValueError(f"unit {n}: incomplete or outdated sentence decisions")
    depths = occupied_depths(pdf)
    if min(depths) < LAYOUT_THRESHOLD:
        raise ValueError(
            f"page {body_page_target('long')} column depths {depths[0]:.0%}, {depths[1]:.0%}; "
            f"each must reach {LAYOUT_THRESHOLD:.0%}"
        )
    return {"review": RECORD, "record_sha256": digest(path.read_bytes()), "units": len(rows), "tables": sum(r["kind"] == "table" for r in rows),
            "page_eight_column_depths": depths}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    record = snapshot(root, root / "paper/main.pdf")
    path = root / RECORD
    path.parent.mkdir(parents=True, exist_ok=True)
    # Keep a completed audit intact; for subsequent edits print a fresh inventory to stdout.
    if path.exists():
        print(json.dumps(record, ensure_ascii=False, indent=2))
    else:
        with path.open("x", encoding="utf-8") as handle:
            json.dump(record, handle, ensure_ascii=False, indent=2)
            handle.write("\n")


if __name__ == "__main__":
    main()
