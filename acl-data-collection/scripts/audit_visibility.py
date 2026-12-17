#!/usr/bin/env python3
"""Count duplicate views and exact immediate extensions at each access level.

No text, examples, identifiers or per-item signatures are emitted. Only the optional
second pass uses event labels. This diagnostic cannot establish model exploitation.
"""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def strict_pairs(items):
    result = dict(items)
    require(len(result) == len(items), "duplicate object key")
    return result


def records(path, fields, digest):
    seen = set()
    with Path(path).open("rb") as stream:
        for line, data in enumerate(stream, 1):
            digest.update(data)
            try:
                row = json.loads(data.decode("utf-8"), object_pairs_hook=strict_pairs)
            except (UnicodeError, ValueError, RecursionError) as exc:
                raise ValueError(f"line {line}: invalid JSON or repeated key") from exc
            require(type(row) is dict and set(row) == fields, f"line {line}: wrong fields")
            key = row["id"]
            require(isinstance(key, str) and key.strip() and key not in seen,
                    f"line {line}: invalid or duplicate id")
            seen.add(key)
            yield key, row
    require(seen, "empty input")


def vector(value):
    return isinstance(value, list) and value and all(isinstance(x, str) for x in value)


def views(path):
    digest = hashlib.sha256()
    rows = {}
    width = None
    for key, row in records(path, {"id", "split", "context", "history"}, digest):
        split, ctx, seq = row["split"], row["context"], row["history"]
        require(isinstance(split, str) and re.fullmatch(r"[a-zA-Z0-9_.-]{1,32}", split),
                "use a short public split name")
        require(vector(ctx) and isinstance(seq, list) and all(vector(x) for x in seq),
                "context and each turn must be nonempty arrays of strings")
        if width is None:
            width = len(ctx)
        require(len(ctx) == width, "inconsistent context width")
        rows[key] = (split, (tuple(ctx), tuple(map(tuple, seq))))
    return rows, digest.hexdigest()


def audit(path, events=None):
    rows, source = views(path)
    copies, parents = defaultdict(Counter), defaultdict(Counter)
    all_copies, all_parents = Counter(), Counter()
    for split, x in rows.values():
        copies[split][x] += 1
        all_copies[x] += 1
        ctx, seq = x
        if seq:
            base = (ctx, seq[:-1])
            parents[split][base] += 1
            all_parents[base] += 1
    facts, counts, hist = {}, defaultdict(Counter), defaultdict(Counter)
    for key, (split, x) in rows.items():
        n, k = copies[split][x], parents[split][x]
        flags = {"repeated_in_split": n > 1, "repeated_elsewhere": all_copies[x] > n,
                 "extension_in_split": k > 0, "extension_elsewhere": all_parents[x] > k}
        facts[key] = flags
        counts[split]["rows"] += 1
        counts[split].update({name: int(value) for name, value in flags.items()})
        hist[split][k] += 1
    result = {}
    for split in sorted(counts):
        group = copies[split]
        result[split] = dict(counts[split], distinct_views=len(group),
                             distinct_with_extension=sum(x in parents[split] for x in group),
                             extension_histogram={str(k): v for k, v in sorted(hist[split].items())})
    doc = dict(schema=1, views_sha256=source, splits=result,
               interpretation="Exposure by exact context and one more whole turn. Row-weighted "
                              "counts retain duplicates. No inference about use or intent.")
    if events is None:
        return doc
    digest = hashlib.sha256()
    labels = {}
    for key, row in records(events, {"id", "event"}, digest):
        require(type(row["event"]) is bool, "event must be true or false")
        labels[key] = row["event"]
    require(labels.keys() == facts.keys(), "events must cover exactly the view ids")
    doc["event_sha256"] = digest.hexdigest()
    grouped = defaultdict(lambda: defaultdict(set))
    data = defaultdict(lambda: {"exposed": [0, 0], "unexposed": [0, 0]})
    for key, (split, x) in rows.items():
        bucket = "exposed" if facts[key]["extension_in_split"] else "unexposed"
        data[split][bucket][int(labels[key])] += 1
        grouped[split][x].add(labels[key])
    for split in result:
        result[split]["conflicting_event_views"] = sum(len(v) > 1 for v in grouped[split].values())
        result[split]["in_split_event"] = {name: {"false": a, "true": b}
                                          for name, (a, b) in data[split].items()}
    return doc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("views", type=Path)
    parser.add_argument("--events", type=Path)
    opts = parser.parse_args()
    try:
        print(json.dumps(audit(opts.views, opts.events), indent=2, sort_keys=True))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
