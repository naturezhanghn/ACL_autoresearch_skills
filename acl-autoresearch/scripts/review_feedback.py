"""Read ordered mock reviews, retain open issues and route evidence-based revisions."""
import hashlib
import json
import re
from pathlib import Path


REPAIR_HOPS = ("data_gate", "pilot", "experiment", "analysis", "figures", "writing", "citation_audit")
TARGETS = {"data": "data_gate", "method": "pilot", "experiment": "experiment",
           "analysis": "analysis", "figures": "figures", "writing": "writing", "citations": "citation_audit"}


def review_history(root: Path, pdf: Path) -> dict:
    directory = root / "reviews"
    numbered = {}
    for path in directory.glob("mock_review_round_*"):
        match = re.fullmatch(r"mock_review_round_([1-9][0-9]*)\.(md|json)", path.name)
        if match:
            numbered.setdefault(int(match[1]), {})[match[2]] = path
    if not numbered:
        raise ValueError("no mock-review rounds recorded")
    issues = {}
    for expected, number in enumerate(sorted(numbered), 1):
        pair = numbered[number]
        if number != expected or set(pair) != {"md", "json"}:
            raise ValueError(f"round {expected} needs its numbered Markdown review and JSON decision")
        if not pair["md"].read_text().strip():
            raise ValueError(f"empty review in round {number}")
        data = json.loads(pair["json"].read_text())
        if not isinstance(data, dict) or data.get("round") != number:
            raise ValueError(f"invalid round number in {pair['json'].name}")
        verdict = data.get("verdict")
        if verdict not in ("PASS", "REVISE", "BLOCKED"):
            raise ValueError(f"invalid verdict in round {number}")
        assessment = data.get("assessment")
        if not isinstance(assessment, str) or not assessment.strip() or not re.fullmatch("[0-9a-f]{64}", str(data.get("pdf_sha256"))):
            raise ValueError(f"round {number} needs a substantive assessment and the reviewed PDF hash")
        rows = data.get("findings")
        if not isinstance(rows, list):
            raise ValueError(f"round {number} needs a findings list")
        seen = set()
        for row in rows:
            if not isinstance(row, dict) or not all(isinstance(row.get(k), str) and row[k].strip()
                                                    for k in ("id", "issue", "criterion", "target", "status")):
                raise ValueError(f"incomplete finding in round {number}")
            key = row["id"]
            if key in seen or row["target"] not in TARGETS or row["status"] not in ("open", "resolved", "scoped"):
                raise ValueError(f"invalid or repeated finding {key} in round {number}")
            seen.add(key)
            if key in issues and row["criterion"] != issues[key]["criterion"]:
                raise ValueError(f"closure criterion changed for {key}; record a separate finding")
            if key in issues and row["target"] != issues[key]["target"]:
                raise ValueError(f"target changed for {key}; record a separate finding")
            if row["status"] == "resolved" and row["target"] in {"method", "experiment"}:
                if not isinstance(row.get("run_id"), str) or not row["run_id"].strip():
                    raise ValueError(f"closure of {key} needs the verification run ID and its measured output")
            if row["status"] != "open":
                evidence = row.get("evidence")
                if not isinstance(evidence, str) or not evidence.strip():
                    raise ValueError(f"closure of {key} needs an evidence file")
                path = (root / evidence).resolve()
                if not path.is_relative_to(root.resolve()) or not path.is_file() or not path.stat().st_size:
                    raise ValueError(f"missing project evidence for {key}: {evidence}")
            issues[key] = row
        open_issues = [row for row in issues.values() if row["status"] == "open"]
        if verdict == "PASS" and open_issues:
            raise ValueError(f"round {number} passes with unresolved issues: {[row['id'] for row in open_issues]}")
        if verdict != "PASS" and not open_issues:
            raise ValueError(f"{verdict} needs an actionable open finding")
    if not pdf.is_file() or hashlib.sha256(pdf.read_bytes()).hexdigest() != data["pdf_sha256"]:
        raise ValueError("latest mock review does not cover the current PDF")
    targets = {TARGETS[row["target"]] for row in open_issues}
    resume = next((hop for hop in REPAIR_HOPS if hop in targets), None)
    return {"round": number, "verdict": verdict, "resume_at": resume,
            "open_issues": open_issues, "reviewed_pdf_sha256": data["pdf_sha256"]}
