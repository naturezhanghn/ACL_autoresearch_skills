"""Locate literal rows in simple scientific PDF tables. Never infer merged headers or metric semantics."""
from decimal import Decimal
import re
import unicodedata


def require(ok, why):
    if not ok:
        raise ValueError(f"table location: {why}")


def text(value):
    require(isinstance(value, str) and value.strip(), "use nonempty literal strings")
    return " ".join(unicodedata.normalize("NFKC", value).replace("−", "-").split())


def mid(word):
    return (word[1] + word[3]) / 2


def height(word):
    return word[3] - word[1]


def line(words, anchor):
    # Use a fraction of the glyph box so that a neighbouring table row cannot complete the match.
    return sorted((w for w in words if abs(mid(w) - mid(anchor)) <= .34 * min(height(w), height(anchor))),
                  key=lambda w: w[0])


def phrases(words, tokens):
    for w in words:
        if w[4] == tokens[0]:
            row = line(words, w)
            start = row.index(w)
            if [a[4] for a in row[start:start+len(tokens)]] == tokens:
                yield row, start


def aligned(header, cell):
    # Allow centered and edge-aligned numbers, excluding shifts to an adjacent column.
    left = max(header[0], cell[0])
    right = min(header[2], cell[2])
    return right - left >= .35 * min(header[2]-header[0], cell[2]-cell[0])


def rank(values, columns, spec):
    for kind, func in [("maximum", max), ("minimum", min)]:
        if kind not in spec:
            continue
        require(len(values) > 1 and len({v.endswith("%") for v in values}) == 1, "incomparable row units")
        numbers = []
        for v in values:
            require(re.fullmatch(r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)%?", v), "rank only simple displayed numbers")
            numbers.append(Decimal(v.rstrip("%")))
        tied = [col for col, num in zip(columns, numbers) if num == func(numbers)]
        require(spec[kind] == tied, f"{kind} differs, include every displayed tie in column order")


def audit_table(page, spec):
    """Match a unique run of column names above rows and a one-line caption prefix below."""
    require(isinstance(spec, dict) and set(spec) == {"page", "caption", "columns", "rows", "scope"},
            "provide page, caption, columns, rows and scope")
    text(spec["scope"])
    require(isinstance(spec["columns"], list) and len(spec["columns"]) >= 2, "give adjacent column names")
    columns = list(map(text, spec["columns"]))
    require(len(set(columns)) == len(columns) and all(" " not in c for c in columns),
            "use unique one-token headers at a single level")
    caption = text(spec["caption"])
    require(len(caption.split()) >= 3, "supply a unique caption prefix with its table number and topic")
    require(isinstance(spec["rows"], list) and spec["rows"], "supply one or more complete rows")
    raw = page.get_text("words")
    words = [(*w[:4], text(w[4])) for w in raw if w[4].strip()]
    labels = list(phrases(words, caption.split()))
    require(len(labels) == 1, "ambiguous or missing one-line caption")
    cap, index = labels[0]
    start, end = cap[index], cap[index + len(caption.split()) - 1]
    n = len(columns)
    candidates = []
    for row, pos in phrases(words, columns):
        headers = row[pos:pos+n]
        if max(mid(w) for w in headers) < mid(start) and end[2] > headers[0][0] and start[0] < headers[-1][2]:
            candidates.append(headers)
    require(len(candidates) == 1, "ambiguous or missing horizontal header above caption")
    headers = candidates[0]
    output = {}
    for r in spec["rows"]:
        require(isinstance(r, dict) and {"label", "values"} <= r.keys() <= {"label", "values", "maximum", "minimum"},
                "each row needs label and values, with optional maximum or minimum")
        name = text(r["label"])
        require(name not in output, "duplicate row")
        require(isinstance(r["values"], list) and len(r["values"]) == n, "one value per selected column")
        expected = list(map(text, r["values"]))
        matches = []
        for row, pos in phrases(words, name.split()):
            section = row[pos:pos+len(name.split())+n]
            cells = section[len(name.split()):]
            if (len(cells) == n and min(mid(w) for w in section) > max(mid(h) for h in headers)
                    and max(mid(w) for w in section) < mid(start)
                    and all(aligned(h, w) for h, w in zip(headers, cells))):
                matches.append(cells)
        require(len(matches) == 1, f"{name}: ambiguous or missing row under these headers")
        cells = matches[0]
        values = [w[4] for w in cells]
        require(values == expected, f"{name}: displayed values or column order differ")
        rank(values, columns, r)
        output[name] = {k: dict(display=w[4], box=[round(q, 2) for q in w[:4]]) for k, w in zip(columns, cells)}
    return dict(page=spec["page"], caption=caption, scope=spec["scope"], rows=output)


def audit_tables(pdf, tables, located):
    require(isinstance(tables, list) and tables, "provide a nonempty list of tables")
    result = []
    keys = set()
    for t in tables:
        require(isinstance(t, dict) and type(t.get("page")) is int and str(t["page"]) in located,
                "check this physical page in page_anchors as well")
        report = audit_table(pdf[t["page"]-1], t)
        key = (report["page"], report["caption"])
        require(key not in keys, "duplicate table specification")
        keys.add(key)
        result.append(report)
    return result
