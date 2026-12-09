"""Bind the paper handoff to the measured study and the selected paper type."""
from __future__ import annotations

import json
from pathlib import Path

from check_scientific_scale import evaluate_matrix, infer_matrix_from_idea_dir


def current_study(root: Path, paper_type: str | None = None) -> dict:
    matrix = infer_matrix_from_idea_dir(root)
    if paper_type is not None and matrix.get("paper_type") != paper_type:
        raise ValueError("scientific scale: selected paper type differs from the frozen matrix")
    current = evaluate_matrix(matrix, verify_dir=root)
    if current["verdict"] != "PASS":
        raise ValueError("scientific scale: " + " | ".join(current["errors"]))
    receipt = root / "logs/scientific_scale_gate.json"
    if not receipt.is_file():
        raise ValueError("scientific scale: save the verified gate receipt before the handoff")
    saved = json.loads(receipt.read_text(encoding="utf-8"))
    for key in ("verdict", "matrix_sha256", "evidence_sha256", "paper_type", "contribution_track"):
        if not isinstance(saved, dict) or saved.get(key) != current[key]:
            raise ValueError("scientific scale: stale receipt; rerun the gate on current evidence")
    return {key: current[key] for key in ("paper_type", "matrix_sha256", "evidence_sha256", "contribution_track")}

