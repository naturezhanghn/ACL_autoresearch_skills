"""Render one measured table as a print-sized vector figure."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read_rows(raw, suffix, fields):
    data = raw.decode("utf-8-sig")
    if suffix == ".json":
        rows = json.loads(data)
    else:
        if suffix not in {".csv", ".tsv"}:
            raise ValueError("Expected CSV, TSV or a JSON array of records")
        reader = csv.DictReader(io.StringIO(data), delimiter="\t" if suffix == ".tsv" else ",")
        if len(set(reader.fieldnames or [])) != len(reader.fieldnames or []):
            raise ValueError("Duplicate column names")
        rows = list(reader)
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a non-empty table")
    for i, row in enumerate(rows, 1):
        for field in fields:
            value = row.get(field) if isinstance(row, dict) else None
            if isinstance(value, bool) or not isinstance(value, (str, float, int)) or not str(value).strip():
                raise ValueError(f"Missing or invalid {field} in record {i}")
    return rows


def numbers(rows, field):
    values = [float(row[field]) for row in rows]
    if not all(map(math.isfinite, values)):
        raise ValueError(f"Non-finite value in {field}")
    return values


def draw(ax, rows, args):
    if args.kind == "hist":
        ax.hist(numbers(rows, args.x), bins="auto", edgecolor="white")
        return
    values = numbers(rows, args.y)
    if args.kind in {"trend", "scatter"}:
        xs = numbers(rows, args.x)
        if args.kind == "scatter":
            ax.scatter(xs, values, alpha=0.75)
        else:
            if len(xs) != len(set(xs)):
                raise ValueError("Trend needs one measurement per x within each series")
            pairs = sorted(zip(xs, values))
            ax.plot(*zip(*pairs), marker="o")
        return
    labels = [str(row[args.x]) for row in rows]
    if args.kind == "box":
        groups = list(dict.fromkeys(labels))
        ax.boxplot([[v for k, v in zip(labels, values) if k == g] for g in groups])
        ax.set_xticks(range(1, len(groups) + 1), groups)
    elif args.kind == "heatmap":
        columns = list(dict.fromkeys(labels))
        indices = list(dict.fromkeys(str(row[args.row]) for row in rows))
        grid = [[math.nan] * len(columns) for _ in indices]
        for col, row, value in zip(labels, rows, values):
            cells = grid[indices.index(str(row[args.row]))]
            j = columns.index(col)
            if math.isfinite(cells[j]):
                raise ValueError("Duplicate heatmap cell")
            cells[j] = value
        cm = plt.get_cmap("viridis").copy()
        cm.set_bad("#e0e0e0")
        chart = ax.imshow(grid, cmap=cm, aspect="auto")
        ax.figure.colorbar(chart, ax=ax, label=args.y)
        ax.set_xticks(range(len(columns)), columns)
        ax.set_yticks(range(len(indices)), indices)
    else:
        if len(set(labels)) != len(labels):
            raise ValueError("Comparison needs one estimate per category")
        errors = None
        if args.low:
            lower, upper = numbers(rows, args.low), numbers(rows, args.high)
            if any(not lo <= v <= hi for lo, v, hi in zip(lower, values, upper)):
                raise ValueError("Interval must contain its estimate")
            errors = [[v-lo for v, lo in zip(values, lower)], [hi-v for v, hi in zip(values, upper)]]
        ax.bar(labels, values, yerr=errors, capsize=3)
        ax.axhline(0, color="0.4", linewidth=0.7)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind", choices=["compare", "trend", "scatter", "hist", "box", "heatmap"])
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path, help="PDF or SVG in a fresh candidate location")
    p.add_argument("--x", required=True)
    for name in ("y", "series", "row", "low", "high", "xlabel", "ylabel"):
        p.add_argument("--" + name)
    p.add_argument("--width", type=float, default=3.25, help="print width in inches")
    a = p.parse_args()
    if not math.isfinite(a.width) or a.width <= 0:
        p.error("Expected positive finite width")
    if (a.kind != "hist") != bool(a.y) or (a.kind == "heatmap") != bool(a.row):
        p.error("Supply --y except for hist, and --row for heatmap only")
    if bool(a.low) != bool(a.high) or (a.low and a.kind != "compare"):
        p.error("--low and --high require compare and both bounds")
    if a.series and a.kind not in {"scatter", "trend"}:
        p.error("--series is supported for trend and scatter")
    receipt = a.output.with_suffix(a.output.suffix + ".json")
    if a.output.suffix.lower() not in {".pdf", ".svg"} or a.output.exists() or receipt.exists():
        p.error("Choose a new PDF or SVG path")
    raw = a.input.read_bytes()
    fields = list(filter(None, [a.x, a.y, a.row, a.low, a.high, a.series]))
    plt.rcParams.update({"font.size": 8, "pdf.fonttype": 42, "svg.fonttype": "none"})
    fig, ax = plt.subplots(figsize=(a.width, max(2.25, a.width * .64)), layout="constrained")
    try:
        rows = read_rows(raw, a.input.suffix.lower(), fields)
        if a.series:
            groups = sorted({str(r[a.series]) for r in rows})
            for group in groups:
                draw(ax, [r for r in rows if str(r[a.series]) == group], a)
            ax.legend(groups, frameon=False)
        else:
            draw(ax, rows, a)
        ax.set_xlabel(a.xlabel or a.x)
        ax.set_ylabel(a.ylabel or a.row or a.y or "Count")
        if a.kind in {"box", "heatmap", "compare"}:
            ax.tick_params(axis="x", labelrotation=30)
        a.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=a.output.parent) as directory:
            candidate = Path(directory) / a.output.name
            fig.savefig(candidate)
            metadata = {
                "options": vars(a),
                "records": len(rows),
                "source_sha256": hashlib.sha256(raw).hexdigest(),
                "figure_sha256": hashlib.sha256(candidate.read_bytes()).hexdigest(),
                "matplotlib": matplotlib.__version__,
            }
            record = Path(directory) / receipt.name
            record.write_text(json.dumps(metadata, default=str, indent=2) + "\n")
            # Publish complete files exclusively so concurrent candidates cannot overwrite a figure.
            os.link(candidate, a.output)
            try:
                os.link(record, receipt)
            except OSError:
                a.output.unlink()
                raise
    except (OSError, TypeError, ValueError) as exc:
        p.error(str(exc))
    finally:
        plt.close(fig)


if __name__ == "__main__":
    main()
