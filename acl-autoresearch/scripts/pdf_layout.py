#!/usr/bin/env python3
"""Read ACL manuscript boundaries, last-page content, and column occupancy."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import NamedTuple
from xml.etree import ElementTree


DEFAULT_GATES = {
    "body_pages": {"long": 8, "short": 4},
    "last_body_page_min_chars": 400,
    "arr_min_last_page_chars": 500,
}


def gate_config() -> dict:
    """Read the repository-level gates file with conservative standalone defaults."""
    path = Path(__file__).resolve().parents[2] / "gates.yaml"
    if not path.exists():
        if (path.parent / "SKILLS.yaml").is_file():
            raise ValueError(f"Missing collection configuration: {path}")
        return DEFAULT_GATES
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError(f"PyYAML is required to read {path}") from exc
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid configuration in {path}: {exc}") from exc
    if not isinstance(loaded, dict) or not loaded:
        raise ValueError(f"{path}: expected a nonempty configuration mapping")
    for section in ("body_pages", "scientific_scale", "first_delivery", "quality", "review"):
        if section in loaded and not isinstance(loaded[section], dict):
            raise ValueError(f"{path}: {section} must be a mapping")
    pages = {**DEFAULT_GATES["body_pages"], **loaded.get("body_pages", {})}
    if any(type(v) is not int or v < 1 for v in pages.values()):
        raise ValueError(f"{path}: body page targets must be positive integers")
    result = {**DEFAULT_GATES, **loaded, "body_pages": pages}
    return result


def body_page_target(paper_type: str, explicit: int | None = None) -> int:
    if explicit is not None:
        return explicit
    pages = gate_config()["body_pages"]
    if paper_type not in pages:
        raise ValueError(f"unknown paper type: {paper_type}")
    return int(pages[paper_type])


def gate_value(section: str, key: str, default):
    value = gate_config().get(section, {})
    return value.get(key, default) if isinstance(value, dict) else default


class Extraction(NamedTuple):
    count: int | None
    texts: list[str] | None
    error: str | None = None
    backend: str | None = None
    geometry: list | None = None
    outline: list | None = None


def font_is_bold(name):
    return bool(re.search(r"bold|demi|[-,]medi(?:um)?(?:$|[-,])", str(name), re.I))


def poppler_metadata(path, count, run):
    """Read styled headings and bookmarks if pdftohtml accompanies pdftotext."""
    try:
        xml = ElementTree.fromstring(run("pdftohtml", "-xml", "-stdout", "-i", str(path)))
        fonts, geom = {}, []
        for page in xml.findall("page"):
            fonts.update({node.get("id"): node.get("family") for node in page.findall("fontspec")})
            lines = []
            for item in page.findall("text"):
                x, y, w, h = [float(item.attrib[k]) for k in ("left", "top", "width", "height")]
                bold = item.find(".//b") is not None or font_is_bold(fonts.get(item.get("font")))
                lines.append(((x, y, x + w, y + h), "".join(item.itertext()), bold))
            geom.append((float(page.get("width")), float(page.get("height")), lines, []))
        outline = [(1, "".join(item.itertext()), int(item.get("page"))) for item in xml.findall("outline/item")]
        return geom if len(geom) == count else None, outline
    except (OSError, ValueError, KeyError, ElementTree.ParseError, subprocess.SubprocessError):
        return None, None


def pypdf_contents(doc):
    texts, geometry = [], []
    for page in doc.pages:
        width, height = float(page.mediabox.width), float(page.mediabox.height)
        lines = []

        def visit(text, cm, tm, font, size):
            # pypdf returns text matrices in PDF coordinates measured from below.
            x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
            y = height - (tm[4] * cm[1] + tm[5] * cm[3] + cm[5])
            for i, line in enumerate(text.splitlines()):
                lines.append(((x, y + i * size, x, y + (i + 1) * size), line,
                              font_is_bold((font or {}).get("/BaseFont", ""))))

        texts.append(page.extract_text(visitor_text=visit) or "")
        geometry.append((width, height, lines, []))
    outline = [(1, entry.title, doc.get_destination_page_number(entry) + 1) for entry in doc.outline
               if not isinstance(entry, list) and doc.get_destination_page_number(entry) is not None]
    return Extraction(len(texts), texts, backend="pypdf", geometry=geometry, outline=outline)


def pdf_text(path):
    """Prefer text and typography from PyMuPDF, then pypdf or UTF-8 Poppler."""
    errors = []
    try:
        try:
            import pymupdf as fitz
        except ImportError:
            import fitz
        with fitz.open(path) as doc:
            texts, geometry = [], []
            for page in doc:
                texts.append(page.get_text())
                lines = []
                for block in page.get_text("dict", flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)["blocks"]:
                    for line in block.get("lines", []):
                        spans = line["spans"]
                        visible = [s for s in spans if s["text"].strip() and not s["text"].strip().isdigit()]
                        lines.append((line["bbox"], "".join(s["text"] for s in spans),
                                      bool(visible) and all(s["flags"] & 16 for s in visible)))
                graphics = [tuple(image["bbox"]) for image in page.get_image_info()]
                graphics.extend(tuple(path["rect"]) for path in page.get_drawings())
                geometry.append((page.rect.width, page.rect.height, lines, graphics))
            return Extraction(len(doc), texts, backend="pymupdf", geometry=geometry, outline=doc.get_toc())
    except Exception as exc:
        errors.append(str(exc))
    try:
        from pypdf import PdfReader
        doc = PdfReader(path)
        return pypdf_contents(doc)
    except Exception as exc:
        errors.append(str(exc))
    try:
        def run(*args):
            return subprocess.run(args, capture_output=True, check=True, text=True, encoding="utf-8", errors="replace").stdout
        count = int(re.search(r"(?m)^Pages:\s*(\d+)", run("pdfinfo", str(path)))[1])
        texts = run("pdftotext", "-raw", "-enc", "UTF-8", str(path), "-").split("\f")[:count]
        geometry, outline = poppler_metadata(path, count, run)
        return Extraction(count, texts, backend="poppler", geometry=geometry, outline=outline)
    except Exception as exc:
        errors.append(str(exc))
        return Extraction(None, None, " / ".join(errors))


def plain_line(raw):
    return re.sub(r"(?:^\d{3,4}\s+|\s+\d{3,4}$)", "", raw.strip()).strip()


def heading_pattern(title):
    return re.compile(rf"(?:\d+(?:\.\d+)*\s+)?{re.escape(title)}(?:\s+\d+)?", re.I)


def heading_page(data, title):
    pattern = heading_pattern(title)
    for level, label, page in data.outline or []:
        if level == 1 and 1 <= page <= data.count and pattern.fullmatch(label.strip()):
            return page
    for page, text in enumerate(data.texts, 1):
        lines = text.splitlines()
        if data.geometry:
            lines.extend(line for _, line, _ in data.geometry[page - 1][2])
        if any(pattern.fullmatch(plain_line(line)) for line in lines):
            return page
    return None


def limitations_before_references(data, limitations, references):
    if not limitations or not references:
        return None
    if limitations != references:
        return limitations < references
    names = ("Limitations", "References")
    if data.geometry:
        width, _, lines, _ = data.geometry[references - 1]
        order = {}
        for box, line, _ in lines:
            for name in names:
                if heading_pattern(name).fullmatch(plain_line(line)):
                    # The two-column manuscript reads down the left, then down the right.
                    order.setdefault(name, (int(box[0] >= width * .5), box[1]))
        if all(name in order for name in names):
            return order["Limitations"] < order["References"]
    lines = [plain_line(line) for line in data.texts[references - 1].splitlines()]
    positions = [next((i for i, line in enumerate(lines) if heading_pattern(name).fullmatch(line)), None)
                 for name in names]
    if None in positions:
        return None
    return positions[0] < positions[1]


EXPLICIT = re.compile(r"Appendix(?:\s+[A-Z](?:[.:\s]+[A-Z].*)?|[.:]\s+.+)?")
LETTERED = re.compile(r"A\s+[A-Z][\w /,:()–-]{2,}")


def appendix_page(data, refs):
    if refs is None:
        return None
    outline = {pg: set() for lvl, title, pg in data.outline or [] if lvl == 1 and refs <= pg <= data.count}
    for lvl, title, pg in data.outline or []:
        if lvl == 1 and pg in outline:
            outline[pg].add(title.strip())
    for page in range(refs, data.count + 1):
        bold = set()
        if data.geometry:
            bold = {" ".join(plain_line(line).split()) for _, line, is_bold in data.geometry[page - 1][2] if is_bold}
        lines = [plain_line(line) for line in data.texts[page - 1].splitlines()]
        if data.geometry:
            lines.extend(plain_line(line) for _, line, _ in data.geometry[page - 1][2])
        for i, line in enumerate(lines):
            if EXPLICIT.fullmatch(line):
                return page
            if line == "A" and i + 1 < len(lines):
                next_line = lines[i + 1]
                if " ".join(next_line.split()) in bold or next_line in outline.get(page, ()):
                    return page
            if LETTERED.fullmatch(line):
                # A bibliography continuation can begin with a title such as "A Novel Method".
                if " ".join(line.split()) in bold or line in outline.get(page, ()) or line[2:].strip() in outline.get(page, ()):
                    return page
                if re.match(r"A\s{2,}", line):
                    return page
    return None


def column_balance(geom):
    if not geom:
        return None, None, None, None
    width, height, lines, graphics = geom
    chars, counts = [0, 0], [0, 0]
    for (left, top, right, bottom), text, _ in lines:
        text = "".join(text.split())
        if not text or text.isdigit() or top > height * .91 or bottom < height * .06:
            continue
        center = (left + right) / 2
        if not width * .095 < center < width * .905:
            continue
        if left < width / 2 - 20 and right > width / 2 + 20:
            continue
        side = int(center >= width / 2)
        chars[side] += len(text)
        counts[side] += 1
    # Count a sizable plot or image as right-column content. A page background
    # or a thin table rule is insufficient evidence of an occupied column.
    right_figure = any(
        min(right, width * .9) - max(left, width * .51) >= width * .17
        and min(bottom, height * .91) - max(top, height * .06) >= height * .15
        and (right - left) * (bottom - top) < width * height * .80
        for left, top, right, bottom in graphics
    )
    sparse = chars[0] >= 1000 and counts[1] <= 5 and not right_figure
    return chars[0], chars[1], counts[1], sparse


def inspect_pdf(pdf: Path, expected_body=8, min_last_page_chars=400, *, extract=pdf_text, include_pages=False):
    if not pdf.is_file():
        return {"status": "MISSING", "error": f"missing PDF: {pdf}", "pdf": str(pdf)}
    data = Extraction(*extract(pdf))
    report = {"pdf": str(pdf), "backend": data.backend, "sha256": hashlib.sha256(pdf.read_bytes()).hexdigest()}
    if not data.count or data.texts is None or len(data.texts) < data.count:
        return dict(report, status="UNREADABLE", error=data.error or "incomplete PDF extraction")
    refs = heading_page(data, "References")
    lims = heading_page(data, "Limitations")
    body = refs - 1 if refs else None
    appendix = appendix_page(data, refs)
    page_text = data.texts[body - 1] if body else ""
    text_lines = [line for line in page_text.splitlines() if not line.strip().isdigit()]
    compact = re.sub(r"\s+", "", "\n".join(text_lines))
    has_float = bool(re.search(r"(?im)^\s*(?:figure|table)\s+\d+", page_text))
    left, right, lines, sparse = column_balance(data.geometry[body - 1] if body and data.geometry and data.backend == "pymupdf" else None)
    report.update(status="READABLE", pages=data.count, expected_body_pages=expected_body, body_pages=body,
                  references_page=refs, limitations_page=lims, appendix_start_page=appendix,
                  limitations_before_references=limitations_before_references(data, lims, refs),
                  appendix_pages=data.count - appendix + 1 if appendix else 0,
                  ethical_page=next((p for name in ("Ethical Considerations", "Ethics Statement", "Ethics and AI Assistance")
                                     if (p := heading_page(data, name)) is not None), None),
                  last_body_page_non_whitespace_chars=len(compact) if body else None,
                  last_body_page_has_float=has_float, last_body_page_substantive=bool(body) and
                  len(compact) >= (min(min_last_page_chars, 150) if has_float else min_last_page_chars),
                  last_body_page_left_col_chars=left, last_body_page_right_col_chars=right,
                  last_body_page_right_col_lines=lines, last_body_page_sparse_trailing_column=sparse)
    if include_pages:
        report["page_texts"] = data.texts
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf", type=Path)
    p.add_argument("--expected-body-pages", type=int, default=8)
    p.add_argument("--min-last-page-chars", type=int, default=400)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    report = inspect_pdf(args.pdf, args.expected_body_pages, args.min_last_page_chars)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "READABLE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
