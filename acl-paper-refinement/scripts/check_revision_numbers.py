#!/usr/bin/env python3
"""Locate selected numbers from frozen JSON results in an existing manuscript PDF."""
from __future__ import annotations

import argparse
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata


TOKEN = re.compile(r"\{([A-Za-z][A-Za-z0-9_]*)\}")
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,79}")
WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()


def require(test, explanation):
    if not test:
        raise ValueError(explanation)


def read_json(raw):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate JSON key")
        return obj

    def reject(_):
        raise ValueError("nonfinite JSON number")

    return json.loads(raw.decode("utf-8"), parse_float=Decimal,
                      parse_constant=reject, object_pairs_hook=unique)


def read_local(root, name):
    require(isinstance(name, str) and name and "\\" not in name and
            not Path(name).is_absolute() and all(p not in ("", ".", "..") for p in name.split("/")),
            "expected a project-relative file")
    path = root
    for part in name.split("/"):
        path = path / part
        require(not path.is_symlink(), "symlinks are not allowed")
    require(path.resolve().is_relative_to(root) and path.is_file(), "missing local file")
    return path.read_bytes()


def fields(obj, required, optional=()):
    require(isinstance(obj, dict) and set(required) <= obj.keys() and
            obj.keys() <= set(required) | set(optional), "missing or unknown field")


def lookup(obj, path, *, length=False):
    require(isinstance(path, list) and path, "use a nonempty list of keys and indices")
    for key in path:
        if isinstance(obj, list):
            require(type(key) is int and 0 <= key < len(obj), "invalid array index")
        else:
            require(isinstance(obj, dict) and isinstance(key, str) and key in obj, "unknown result key")
        obj = obj[key]
    if length:
        require(isinstance(obj, list), "length requires a list")
        return Fraction(len(obj))
    require(type(obj) in (str, int, Decimal), "expected a number or an exact rational")
    text = str(obj)
    require(len(text) <= 100 and re.fullmatch(
        r"[+-]?(?:[0-9]+/[0-9]+|(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?)", text),
        "invalid numeric field")
    return Fraction(text)


def render(spec, sources):
    fields(spec, ["source", "paths"], ["operation", "scale", "places", "style"])
    name = spec["source"]
    require(name in sources, "unlisted source")
    operation = spec.get("operation", "value")
    how_many = {"value": (1,), "difference": (2,), "ratio": (2,), "reduction": (2,),
                "sum": range(2, 13), "length": (1,)}
    paths = spec["paths"]
    require(isinstance(paths, list) and operation in how_many and
            len(paths) in how_many[operation], "invalid arithmetic or operand count")
    values = [lookup(sources[name], p, length=operation == "length") for p in paths]
    x = values[0]
    if operation in ("ratio", "reduction"):
        require(values[1] != 0, "zero denominator")
        x /= values[1]
        if operation == "reduction":
            require(values[1] > 0, "reduction requires a positive baseline")
            x = 1 - x
    elif operation == "difference":
        x -= values[1]
    elif operation == "sum":
        x = sum(values)
    scale, places = spec.get("scale", 1), spec.get("places", 0)
    require(type(scale) is int and scale in (1, 100), "scale must be 1 or 100")
    require(type(places) is int and 0 <= places <= 8, "invalid precision")
    x *= scale
    style = spec.get("style", "fixed")
    require(style in ("fixed", "signed", "grouped", "fraction", "words"), "unknown style")
    if style in ("fraction", "words"):
        require(places == 0, "no places for exact values")
        if style == "fraction":
            return str(x)
        require(x.denominator == 1 and 0 <= x < len(WORDS), "number outside word list")
        return WORDS[int(x)]
    precision = 10 ** places
    units = round(abs(x) * precision)
    head, tail = divmod(units, precision)
    sign = "-" if x < 0 else ("+" if style == "signed" else "")
    whole = format(head, ",d" if style == "grouped" else "d")
    return sign + whole + ("." + str(tail).zfill(places) if places else "")


def normalize(text):
    text = unicodedata.normalize("NFKC", text).replace("\u2212", "-").replace("\u2019", "'")
    return " ".join(re.sub(r"(?<=[a-zA-Z])-\s*\n(?=[a-z])", "", text).split())


def page_text(page):
    import pymupdf
    lines = []
    flags = pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES
    for block in page.get_text("dict", flags=flags)["blocks"]:
        for line in block.get("lines", []):
            text = "".join(s["text"] for s in line["spans"]).strip()
            # ACL review numbers appear alone in the outer margins.
            left, _, right, _ = line["bbox"]
            if re.fullmatch(r"[0-9]{3,4}", text) and (right < .08*page.rect.width or left > .92*page.rect.width):
                continue
            if text:
                lines.append(text)
    return normalize("\n".join(lines))


def locate(text, phrase, values):
    """Use literal context. Reject unsigned substrings, partial tokens and ambiguous locations."""
    require(isinstance(phrase, str), "phrase must be text")
    phrase = normalize(phrase)
    names = TOKEN.findall(phrase)
    fixed = TOKEN.sub("", phrase)
    require(names and len(names) == len(set(names)) and set(names) == set(values) and
            "{" not in fixed and "}" not in fixed, "use each named field exactly once")
    words = re.findall(r"[^\W\d_]+", fixed)
    require(len(words) >= 2 and sum(map(len, words)) >= 8, "give distinctive surrounding prose")
    expected = TOKEN.sub(lambda m: values[m[1]], phrase)
    pattern = []
    start = 0
    for match in TOKEN.finditer(phrase):
        pattern.append(re.escape(phrase[start:match.start()]))
        number = re.escape(values[match[1]])
        pattern.append(r"(?<![\w+./-])(?<!\d,)" + number + r"(?![\w/]|[.,]\d)")
        start = match.end()
    pattern.append(re.escape(phrase[start:]))
    if expected[0].isalnum():
        pattern.insert(0, r"(?<!\w)")
    if expected[-1].isalnum():
        pattern.append(r"(?!\w)")
    if phrase.endswith("}"):
        pattern.append(r"(?!\s*[%‰])")
    matches = re.finditer("".join(pattern), text)
    hits = sum(not (phrase.startswith("{") and re.search(r"[+-]\s*$", text[:m.start()]))
               for m in matches)
    return expected, hits


def audit(root, manifest):
    import pymupdf
    root = Path(root).resolve(strict=True)
    raw = read_local(root, manifest)
    spec = read_json(raw)
    fields(spec, ["pdf", "sources", "claims"])
    hashes = {manifest: sha256(raw).hexdigest()}

    def checked(item):
        fields(item, ["path", "sha256"])
        path = item["path"]
        require(path not in hashes, "duplicate source path")
        data = read_local(root, path)
        digest = sha256(data).hexdigest()
        require(item["sha256"] == digest, "file hash mismatch")
        hashes[path] = digest
        return data

    pdf = checked(spec["pdf"])
    require(isinstance(spec["sources"], dict) and spec["sources"], "empty sources")
    sources = {}
    for key, item in spec["sources"].items():
        require(NAME.fullmatch(key), "invalid source name")
        sources[key] = read_json(checked(item))
    require(isinstance(spec["claims"], list) and spec["claims"], "no claims to check")
    records, used, seen, phrases, pages = [], set(), set(), set(), {}
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        require(doc.is_pdf and not doc.needs_pass, "expected a readable PDF")
        for row in spec["claims"]:
            fields(row, ["id", "page", "phrase", "values"])
            key, page, items = row["id"], row["page"], row["values"]
            require(isinstance(key, str) and NAME.fullmatch(key) and key not in seen, "invalid or repeated ID")
            seen.add(key)
            require(type(page) is int and 1 <= page <= len(doc), "invalid physical page")
            require(isinstance(items, dict) and items, "empty field mapping")
            if page not in pages:
                pages[page] = page_text(doc[page - 1])
                require(pages[page], "empty text layer on selected page")
            values = {name: render(entry, sources) for name, entry in items.items()}
            used.update(v["source"] for v in items.values())
            phrase, hits = locate(pages[page], row["phrase"], values)
            require((page, phrase) not in phrases, "duplicate phrase on one page")
            phrases.add((page, phrase))
            records.append(dict(id=key, page=page, expected=phrase, values=values, matches=hits))
    require(used == set(sources), "unused result source")
    for name, digest in hashes.items():
        require(sha256(read_local(root, name)).hexdigest() == digest, "inputs changed during review")
    failed = [r["id"] for r in records if r["matches"] != 1]
    return dict(status="BLOCKED" if failed else "LOCATED", pdf_sha256=spec["pdf"]["sha256"],
                manifest_sha256=hashes[manifest], file_hashes=hashes,
                selected_values=sum(len(r["values"]) for r in records), selected_phrases=len(records),
                unresolved=failed, references=records,
                scope="Selected literals in the PDF text layer. Inspect the rendered page, source computation, "
                      "population, units, signs, omitted comparators and interpretation separately. "
                      "This gives no study, review or submission approval.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--manifest", required=True, help="project-relative JSON file")
    args = parser.parse_args()
    try:
        report = audit(args.root, args.manifest)
    except (ArithmeticError, ValueError, OSError, TypeError, ImportError, RuntimeError, KeyError) as exc:
        report = dict(status="BLOCKED", error=str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "LOCATED" else 3


if __name__ == "__main__":
    raise SystemExit(main())
