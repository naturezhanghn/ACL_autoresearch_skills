#!/usr/bin/env python3
"""Deterministic pure-Matplotlib vector schematic generator for ACL papers.

Replaces AI raster cartoon generation (`render_concept.py`) with crisp TrueType
vector PDFs (`pipeline-dag` and `prefix-comparison`) driven by a declarative JSON spec.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import tempfile
from figure_receipt import publish
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle


PALETTE = {
    "ink": "#1C303D",
    "secondary": "#425966",
    "blue": "#DFEAF3",
    "blue_edge": "#254F76",
    "teal": "#DCEFE9",
    "teal_edge": "#147267",
    "gold": "#F0D38A",
    "other": "#E1E6E9",
    "orange": "#F6E2D8",
    "orange_edge": "#994929",
}


def draw_pipeline_dag(spec: dict, out_pdf: Path) -> None:
    width = float(spec.get("width", 6.70))
    height = float(spec.get("height", 1.95))
    stages = spec.get("stages", [])
    arrows = spec.get("arrows", [])

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "pdf.fonttype": 42})
    fig = plt.figure(figsize=(width, height))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 100), ylim=(0, 100))
    ax.set_axis_off()

    boxes = {}
    for st in stages:
        sid = st["id"]
        x, y, w, h = st["x"], st["y"], st["w"], st["h"]
        tone = st.get("tone", "blue")
        fc = PALETTE.get(tone, PALETTE["blue"])
        ec = PALETTE.get(f"{tone}_edge", PALETTE["blue_edge"])
        patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.8,rounding_size=2.0", facecolor=fc, edgecolor=ec, linewidth=0.9)
        ax.add_patch(patch)
        ax.text(x + w / 2, y + h * 0.62, st["title"], ha="center", va="center", weight="bold", color=PALETTE["ink"])
        if st.get("subtitle"):
            ax.text(x + w / 2, y + h * 0.28, st["subtitle"], ha="center", va="center", fontsize=7.5, color=PALETTE["secondary"])
        boxes[sid] = (x, y, w, h)

    for arr in arrows:
        x1, y1, w1, h1 = boxes[arr["from"]]
        x2, y2, w2, h2 = boxes[arr["to"]]
        p = FancyArrowPatch((x1 + w1, y1 + h1 / 2), (x2, y2 + h2 / 2), arrowstyle="-|>", mutation_scale=9, linewidth=0.9, color=PALETTE["ink"])
        ax.add_patch(p)
        if arr.get("label"):
            ax.text((x1 + w1 + x2) / 2, (y1 + h1 / 2 + y2 + h2 / 2) / 2 + 4, arr["label"], ha="center", va="bottom", fontsize=7.2, color=PALETTE["secondary"])

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_pdf, bbox_inches="tight", pad_inches=0.04, metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def draw_prefix_comparison(spec: dict, out_pdf: Path) -> None:
    width = float(spec.get("width", 3.25))
    height = float(spec.get("height", 1.85))
    budget = float(spec.get("budget", 256))
    rows = spec.get("rows", [])

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "pdf.fonttype": 42})
    fig = plt.figure(figsize=(width, height))
    ax = fig.add_axes([0.04, 0.14, 0.92, 0.80], xlim=(0, budget), ylim=(0, max(1, len(rows)) * 2 + 1))
    ax.set_yticks([])
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel(spec.get("xlabel", f"Context budget ({int(budget)} words)"))

    for idx, row in enumerate(reversed(rows)):
        y = idx * 2 + 0.8
        ax.text(0, y + 0.65, row["label"], va="bottom", ha="left", weight="bold", fontsize=8.5, color=PALETTE["ink"])
        cursor = 0.0
        for seg in row.get("segments", []):
            seg_w = float(seg["length"])
            kind = seg.get("kind", "other")
            fc = PALETTE["gold"] if kind == "gold" else PALETTE["other"]
            hatch = "////" if seg.get("repeated") else None
            ax.add_patch(Rectangle((cursor, y), seg_w, 0.52, facecolor=fc, edgecolor=PALETTE["secondary"], linewidth=0.5, hatch=hatch))
            cursor += seg_w

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_pdf, bbox_inches="tight", pad_inches=0.04, metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    raw = args.spec.read_bytes()
    spec = json.loads(raw.decode("utf-8"))
    kind = spec.get("kind", "pipeline-dag")
    if args.output.suffix.lower() != ".pdf":
        parser.error("Expected a fresh PDF output")
    if any(not math.isfinite(float(spec[k])) or float(spec[k]) <= 0 for k in ("width", "height", "budget") if k in spec):
        parser.error("Dimensions and budget must be finite and positive")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as directory:
        candidate = Path(directory) / args.output.name
        try:
            if kind == "pipeline-dag":
                stages = spec["stages"]
                ids = [stage["id"] for stage in stages]
                if not ids or len(set(ids)) != len(ids):
                    raise ValueError("Expected nonempty, distinct stages")
                for stage in stages:
                    if not stage["title"].strip() or not all(math.isfinite(stage[k]) for k in ("x", "y", "w", "h")) or min(stage["w"], stage["h"]) <= 0:
                        raise ValueError("Invalid stage title or geometry")
                draw_pipeline_dag(spec, candidate)
            elif kind == "prefix-comparison":
                if not spec["rows"]:
                    raise ValueError("Expected at least one row")
                for row in spec["rows"]:
                    lengths = [float(seg["length"]) for seg in row["segments"]]
                    if not lengths or any(not math.isfinite(n) or n <= 0 for n in lengths) or sum(lengths) > float(spec.get("budget", 256)):
                        raise ValueError("Segments must fit the declared budget")
                draw_prefix_comparison(spec, candidate)
            else:
                raise ValueError(f"Unsupported schematic kind: {kind}")
            publish(candidate, args.output, {"kind": kind, "source_sha256": hashlib.sha256(raw).hexdigest()}, "figure_sha256")
        except (KeyError, TypeError, ValueError, OSError) as exc:
            parser.error(str(exc))
    print(json.dumps({"status": "saved", "kind": kind, "output": str(args.output)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
