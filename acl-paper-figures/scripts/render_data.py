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
    if args.kind == "ecdf":
        xs = sorted(numbers(rows, args.x))
        ax.step(xs, [(i+1)/len(xs) for i in range(len(xs))], where="post")
        ax.set_ylim(0, 1)
        return
    if args.kind == "hist":
        ax.hist(numbers(rows, args.x), bins="auto", edgecolor="white")
        return
    values = numbers(rows, args.y)
    if args.kind in {"trend", "scatter", "reliability", "risk-coverage"}:
        xs = numbers(rows, args.x)
        if args.kind in {"scatter", "risk-coverage"}:
            ax.scatter(xs, values, alpha=0.85, marker=args.marker, clip_on=False)
            if args.kind == "risk-coverage":
                if any(not 0 <= v <= 1 for v in xs+values):raise ValueError("Risk/coverage must be proportions in [0,1]")
                ax.set_xlim(0,1);ax.set_ylim(0,1)
        else:
            if len(xs) != len(set(xs)):
                raise ValueError("Trend needs one measurement per x within each series")
            pairs = sorted(zip(xs, values))
            ax.plot(*zip(*pairs), marker=args.marker, linestyle=args.linestyle, clip_on=False)
            if args.low:
                ordered = sorted(rows, key=lambda r: float(r[args.x]))
                lower, upper = numbers(ordered,args.low), numbers(ordered,args.high)
                ys = [v for x,v in pairs]
                if any(not lo <= y <= hi for lo,y,hi in zip(lower,ys,upper)):raise ValueError("Invalid interval")
                ax.fill_between([x for x,y in pairs], lower, upper, alpha=.15)
            if args.kind == "reliability":
                if any(not 0 <= v <= 1 for v in xs+values):raise ValueError("Reliability axes must be proportions")
                ax.set_xlim(0,1);ax.set_ylim(0,1)
        return
    labels = [str(row[args.x]) for row in rows]
    if args.kind in {"box", "violin"}:
        groups = list(dict.fromkeys(labels))
        samples = [[v for k, v in zip(labels, values) if k == g] for g in groups]
        if args.kind == "box":ax.boxplot(samples)
        else:
            if any(len(v)<2 or len(set(v))<2 for v in samples):raise ValueError("Violin requires at least two distinct observations per group")
            ax.violinplot(samples, showmedians=True, showextrema=True)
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
        if args.kind == "forest":
            if errors is None:raise ValueError("Forest requires interval endpoints")
            ax.errorbar(values, range(len(labels)), xerr=errors, fmt="o", capsize=3)
            ax.set_yticks(range(len(labels)), labels);ax.invert_yaxis()
            ax.axvline(0,color="0.4",linewidth=.7)
        else:
            ax.bar(labels, values, yerr=errors, capsize=3, color="#4477AA")
            ax.axhline(0, color="0.4", linewidth=0.7)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind", choices=["compare", "forest", "trend", "scatter", "hist", "box", "violin", "ecdf", "heatmap", "reliability", "risk-coverage"])
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path, help="PDF or SVG in a fresh candidate location")
    p.add_argument("--x", required=True)
    for name in ("y", "series", "row", "low", "high", "xlabel", "ylabel"):
        p.add_argument("--" + name)
    p.add_argument("--width", type=float, default=3.0, help="print width in inches")
    p.add_argument("--height", type=float)
    p.add_argument("--note", help="Caption context/estimand/interval method saved in receipt")
    a = p.parse_args()
    if not math.isfinite(a.width) or a.width <= 0:
        p.error("Expected positive finite width")
    if (a.kind not in {"hist", "ecdf"}) != bool(a.y) or (a.kind == "heatmap") != bool(a.row):
        p.error("Supply --y except for hist/ecdf, and --row for heatmap only")
    if bool(a.low) != bool(a.high) or (a.low and a.kind not in {"compare", "forest", "trend"}):
        p.error("--low and --high require compare/forest/trend and both bounds")
    if a.kind == "forest" and not a.low:p.error("Forest requires --low and --high")
    if a.height is not None and (not math.isfinite(a.height) or a.height <= 0):p.error("Invalid height")
    if a.series and a.kind not in {"scatter", "trend", "ecdf", "reliability", "risk-coverage"}:
        p.error("--series is supported for trend/scatter/ecdf/reliability/risk-coverage")
    receipt = a.output.with_suffix(a.output.suffix + ".json")
    if a.output.suffix.lower() not in {".pdf", ".svg"} or a.output.exists() or receipt.exists():
        p.error("Choose a new PDF or SVG path")
    fields = list(filter(None, [a.x, a.y, a.row, a.low, a.high, a.series]))
    plt.rcParams.update({"font.size": 9, "axes.prop_cycle": matplotlib.cycler(color=["#4477AA", "#EE6677", "#228833", "#CCBB44", "#66CCEE", "#AA3377", "#BBBBBB"]), "pdf.fonttype": 42, "svg.fonttype": "none"})
    fig, ax = plt.subplots(figsize=(a.width, a.height or max(2.25, a.width * .64)), layout="constrained")
    try:
        raw = a.input.read_bytes()
        rows = read_rows(raw, a.input.suffix.lower(), fields)
        a.marker = "o";a.linestyle = "-"
        if a.kind == "reliability":ax.plot([0,1],[0,1],color="0.6",linestyle="--",label="Ideal")
        if a.series:
            groups = sorted({str(r[a.series]) for r in rows})
            for i, group in enumerate(groups):
                a.marker = ["o","s","^","D","v","P","X"][i%7]
                a.linestyle = ["-","--","-.",":"][i%4]
                draw(ax, [r for r in rows if str(r[a.series]) == group], a)
            ax.legend((["Ideal"] if a.kind == "reliability" else [])+groups, frameon=False)
        else:
            draw(ax, rows, a)
        ax.set_xlabel(a.xlabel or (a.y if a.kind == "forest" else a.x))
        ax.set_ylabel(a.ylabel or (a.x if a.kind == "forest" else a.row or a.y or ("Cumulative probability" if a.kind == "ecdf" else "Count")))
        if a.kind in {"box", "violin", "heatmap", "compare"}:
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
