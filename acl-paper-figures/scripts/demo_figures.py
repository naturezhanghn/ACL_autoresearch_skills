#!/usr/bin/env python3
"""Run all acl-paper-figures branches (cluster stats, 11 data plots, schematic, table, macros) on synthetic fixtures."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error("Choose a fresh demonstration directory")
    a.output.mkdir(parents=True)
    (a.output / "SYNTHETIC_ONLY.txt").write_text("Deterministic synthetic fixtures for software tests.\n", encoding="utf-8")
    s = Path(__file__).parent

    def save(name, rows):
        f = a.output / name
        f.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
        return f

    def run(script, *args):
        v = subprocess.run([sys.executable, str(s / script), *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if v.returncode:
            raise RuntimeError(script + ": " + v.stderr + v.stdout)

    runs = save("runs.json", [
        {"method": m, "seed": str(i), "value": 0.55 + i * 0.04 + (0.08 if m == "proposed" else 0)}
        for m in ["baseline", "proposed"] for i in range(5)
    ])
    clustered = save("clustered_prompts.json", [
        {"unit_id": f"q{q}_t{t}", "question_id": f"q{q}", "method": m, "score": 0.9 - 0.05 * q,
         "correct": 1 if (q < 8 and (m == "proposed" or t == 0)) else 0,
         "value": 1.0 if (q < 8 and m == "proposed") else 0.0 if (q < 8 and t == 1) else 0.5}
        for q in range(12) for t in range(3) for m in ["baseline", "proposed"]
    ])
    pred = save("predictions.json", [
        {"id": str(i), "confidence": v, "correct": c, "gold": g, "prediction": pr}
        for i, (v, c, g, pr) in enumerate([(1, 1, "A", "A"), (0.8, 1, "B", "B"), (0.8, 0, "A", "B"), (0.6, 1, "A", "A"), (0.4, 0, "B", "A"), (0.2, 1, "B", "B")])
    ])

    run("analyze_results.py", "mean", runs, a.output / "summary.json", "--group", "method", "--unit", "seed", "--value", "value", "--unit-description", "seed")
    run("analyze_results.py", "paired", runs, a.output / "delta.json", "--unit", "seed", "--value", "value", "--method", "method", "--baseline", "baseline", "--treatment", "proposed", "--unit-description", "seed")
    run("analyze_results.py", "cluster-paired", clustered, a.output / "cluster_delta.json", "--unit", "unit_id", "--cluster", "question_id", "--value", "value", "--method", "method", "--baseline", "baseline", "--treatment", "proposed", "--unit-description", "prompt cluster")
    run("analyze_results.py", "cluster-risk-bound", clustered, a.output / "cluster_risk.json", "--group", "method", "--unit", "unit_id", "--cluster", "question_id", "--score", "score", "--correct", "correct", "--alpha", "0.25", "--unit-description", "prompt cluster")
    run("analyze_results.py", "reliability", pred, a.output / "reliability.json", "--unit", "id", "--score", "confidence", "--correct", "correct", "--bins", "5", "--unit-description", "item")
    run("analyze_results.py", "risk-coverage", pred, a.output / "risk.json", "--unit", "id", "--score", "confidence", "--correct", "correct", "--unit-description", "item")
    run("analyze_results.py", "confusion", pred, a.output / "confusion.json", "--unit", "id", "--truth", "gold", "--prediction", "prediction", "--labels", "A", "B", "--unit-description", "item")

    delta = json.loads((a.output / "delta.json").read_text(encoding="utf-8"))
    delta[0]["comparison"] = "proposed - baseline"
    save("delta_plot.json", delta)
    reliability = json.loads((a.output / "reliability.json").read_text(encoding="utf-8"))
    save("nonempty_bins.json", [r for r in reliability if r["count"] > 0])
    save("bin_filter.json", {"rule": "count > 0", "removed_empty_bins": sum(r["count"] == 0 for r in reliability)})
    trend = save("trend.json", [{"budget": i, "quality": 0.4 + 0.1 * i, "low": 0.38 + 0.1 * i, "high": 0.42 + 0.1 * i} for i in range(1, 5)])

    charts = [
        ("compare", a.output / "summary.json", ["--x", "method", "--y", "estimate", "--low", "low", "--high", "high"]),
        ("forest", a.output / "delta_plot.json", ["--x", "comparison", "--y", "estimate", "--low", "low", "--high", "high"]),
        ("trend", trend, ["--x", "budget", "--y", "quality", "--low", "low", "--high", "high"]),
        ("scatter", trend, ["--x", "budget", "--y", "quality"]),
        ("hist", runs, ["--x", "value"]),
        ("ecdf", runs, ["--x", "value", "--series", "method"]),
        ("box", runs, ["--x", "method", "--y", "value"]),
        ("violin", runs, ["--x", "method", "--y", "value"]),
        ("heatmap", a.output / "confusion.json", ["--row", "truth", "--x", "prediction", "--y", "count"]),
        ("reliability", a.output / "nonempty_bins.json", ["--x", "mean_confidence", "--y", "accuracy"]),
        ("risk-coverage", a.output / "risk.json", ["--x", "coverage", "--y", "risk"]),
    ]
    for kind, src, opts in charts:
        run("render_data.py", kind, src, a.output / f"{kind}.pdf", *opts, "--note", "SYNTHETIC")

    schem_spec = save("schematic_spec.json", {
        "kind": "pipeline-dag",
        "stages": [
            {"id": "a", "x": 4, "y": 30, "w": 24, "h": 40, "title": "1. Retrieve", "subtitle": "BM25 / Dense", "tone": "blue"},
            {"id": "b", "x": 38, "y": 30, "w": 24, "h": 40, "title": "2. De-Dup", "subtitle": "First source ID", "tone": "teal"},
            {"id": "c", "x": 72, "y": 30, "w": 24, "h": 40, "title": "3. Read", "subtitle": "Cross-family LLM", "tone": "orange"},
        ],
        "arrows": [{"from": "a", "to": "b"}, {"from": "b", "to": "c"}],
    })
    run("render_schematic.py", "--spec", schem_spec, "--output", a.output / "schematic.pdf")
    run("export_table.py", a.output / "summary.json", a.output / "main.tex", "--columns", "method", "estimate", "low", "high", "n_units")
    run("export_macros.py", a.output / "summary.json", a.output / "macros.tex", "--prefix", "Demo", "--key-cols", "method", "--val-cols", "estimate", "--digits", "3")
    print(json.dumps({"status": "passed", "analyses": 7, "plots": 12, "tables": 1, "macros": 1, "data": "synthetic", "output": str(a.output)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
