#!/usr/bin/env python3
"""Stratified blind human micro-audit kit and Cohen's kappa/table compiler."""

from __future__ import annotations

import argparse
import csv
import hashlib
import os
import tempfile
import uuid
import json
import math
import random
from collections import Counter
from pathlib import Path
from typing import Any

LABELS = ("VALID_OR_EQUIVALENT", "ERROR_OR_HALLUCINATION", "AMBIGUOUS_OR_INCOMPLETE")
ITEM_FIELDS = ("prompt", "gold", "output")


HTML_WORKBENCH = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>ACL Blind Micro-Audit Workbench</title>
<style>
body{font-family:system-ui,-apple-system,sans-serif;max-width:920px;margin:24px auto;padding:0 16px;color:#1c303d;background:#f7f9fa}
.card{background:#fff;border:1px solid #d5dfe4;border-radius:8px;padding:18px;margin:16px 0}
button{padding:8px 14px;border-radius:6px;border:1px solid #254f76;background:#fff;color:#254f76;cursor:pointer;margin-right:8px;font-weight:600}
button.active,button.primary{background:#254f76;color:#fff}
pre{white-space:pre-wrap;background:#f2f5f7;padding:10px;border-radius:6px;font-size:13px}
</style></head><body>
<h2>ACL Blind Human Micro-Audit Workbench</h2>
<p>Load a <code>blind_sheet_*.csv</code>, label every row (keys <code>1/2/3</code>), and export completed CSV.</p>
<div class="card"><input type="file" id="csvFile" accept=".csv"> <span id="prog">0 / 0</span>
<button class="primary" onclick="exportCSV()">Download Completed CSV</button></div>
<div id="itemCard" class="card" style="display:none">
<div id="meta"></div><h4>Prompt / Question</h4><pre id="prompt"></pre>
<h4>Gold / Reference</h4><pre id="gold"></pre><h4>Blinded Output</h4><pre id="output"></pre>
<div>
<button onclick="setLabel('VALID_OR_EQUIVALENT')">[1] Valid / Equivalent</button>
<button onclick="setLabel('ERROR_OR_HALLUCINATION')">[2] Error / Hallucination</button>
<button onclick="setLabel('AMBIGUOUS_OR_INCOMPLETE')">[3] Ambiguous / Incomplete</button>
<button onclick="step(-1)">Prev</button><button onclick="step(1)">Next</button>
</div></div>
<script>
let rows=[],headers=[],idx=0;
document.getElementById('csvFile').onchange=e=>{
 const r=new FileReader();r.onload=()=>{parseCSV(r.result);idx=0;render();};r.readAsText(e.target.files[0]);
};
function parseRFC4180(txt){
 const records=[];let row=[],field='',inQ=false;
 if(txt.charCodeAt(0)===0xFEFF)txt=txt.slice(1);
 for(let i=0;i<txt.length;i++){
  const ch=txt[i];
  if(inQ){
   if(ch==='"'){
    if(txt[i+1]==='"'){field+='"';i++;}else{inQ=false;}
   }else{field+=ch;}
  }else{
   if(ch==='"'){inQ=true;}
   else if(ch===','){row.push(field);field='';}
   else if(ch==='\\r'){if(txt[i+1]==='\\n')i++;row.push(field);records.push(row);row=[];field='';}
   else if(ch==='\\n'){row.push(field);records.push(row);row=[];field='';}
   else{field+=ch;}
  }
 }
 if(field.length>0||row.length>0){row.push(field);records.push(row);}
 return records.filter(r=>r.some(c=>c.length>0));
}
function parseCSV(txt){
 const grid=parseRFC4180(txt);
 if(!grid.length){headers=[];rows=[];return;}
 headers=grid[0];
 rows=grid.slice(1).map(c=>Object.fromEntries(headers.map((h,i)=>[h,c[i]||''])));
}
function render(){
 if(!rows.length)return;document.getElementById('itemCard').style.display='block';
 const done=rows.filter(r=>r.human_label).length;
 document.getElementById('prog').textContent=`${done} / ${rows.length} labeled (item ${idx+1})`;
 const r=rows[idx];document.getElementById('meta').textContent=`Blind ID: ${r.blind_id} | Current: ${r.human_label||'(unset)'}`;
 document.getElementById('prompt').textContent=r.prompt||'';document.getElementById('gold').textContent=r.gold||'';
 document.getElementById('output').textContent=r.output||'';
}
function setLabel(l){if(!rows.length)return;rows[idx].human_label=l;if(idx<rows.length-1)idx++;render();}
function step(d){idx=Math.max(0,Math.min(rows.length-1,idx+d));render();}
document.onkeydown=e=>{if(e.key==='1')setLabel('VALID_OR_EQUIVALENT');if(e.key==='2')setLabel('ERROR_OR_HALLUCINATION');if(e.key==='3')setLabel('AMBIGUOUS_OR_INCOMPLETE');};
function exportCSV(){
 const esc=v=>`"${String(v||'').replace(/"/g,'""')}"`;
 const out=[headers.join(','),...rows.map(r=>headers.map(h=>esc(r[h])).join(','))].join('\\n');
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([out],{type:'text/csv'}));
 a.download='completed_blind_sheet.csv';a.click();
}
</script></body></html>
"""


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n <= 0:
        return 0.0, 0.0
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / denom
    return round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)


def cohens_kappa(labels_a: list[str], labels_b: list[str]) -> float | None:
    n = len(labels_a)
    if n == 0:
        return None
    po = sum(a == b for a, b in zip(labels_a, labels_b)) / n
    ca = Counter(labels_a)
    cb = Counter(labels_b)
    pe = sum((ca[k] / n) * (cb[k] / n) for k in set(ca) | set(cb))
    if abs(1.0 - pe) < 1e-12:
        return None
    return round((po - pe) / (1.0 - pe), 4)


def load_rows(path: Path) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".jsonl":
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _tex_escape(text: str) -> str:
    substitutions = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
                     "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(substitutions.get(ch, ch) for ch in text)


def render_booktabs_latex(payload: dict[str, Any]) -> str:
    display = {"VALID_OR_EQUIVALENT": "Valid", "ERROR_OR_HALLUCINATION": "Error",
               "AMBIGUOUS_OR_INCOMPLETE": "Ambiguous"}
    lines = [f"% Primary rater A, sample n={payload['n_items']}, kappa={payload['cohens_kappa']}",
             "% Labels: " + ", ".join(_tex_escape(k) + " = " + v for k, v in display.items()),
             r"\begin{tabular}{@{}lrr@{}}", r"\toprule",
             r"Rating & Count & Rate [95\% CI] (\%) \\", r"\midrule"]
    for i, row in enumerate(payload["by_condition"]):
        if i:
            lines.append(r"\addlinespace")
        condition = _tex_escape(row["condition"])
        lines.append(r"\multicolumn{3}{@{}l}{\textit{" + condition + "}, $N=" + str(row["n"]) + r"$} \\")
        for label, name in display.items():
            info = row["categories"][label]
            lo, hi = info["wilson_95ci"]
            lines.append(f"{name} & {info['count']} & {info['rate'] * 100:.1f} [{lo * 100:.1f}, {hi * 100:.1f}] " + r"\\")
    lines.extend([r"\bottomrule", r"\end{tabular}"])
    return "\n".join(lines) + "\n"


def item_hash(row: dict) -> str:
    fields = [row[k].replace("\r\n", "\n").replace("\r", "\n") for k in ITEM_FIELDS]
    return hashlib.sha256(json.dumps(fields, ensure_ascii=False).encode("utf-8")).hexdigest()


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cmd_sample(args: argparse.Namespace) -> int:
    rows = load_rows(args.input)
    if not rows or args.n <= 0:
        raise ValueError("Expected nonempty records and a positive sample size")
    rng = random.Random(args.seed)
    strata = {}
    seen = set()
    columns = [args.id_col, args.prompt_col, args.gold_col, args.output_col, args.strata_col, args.condition_col]
    for row in rows:
        for col in filter(None, columns):
            if not isinstance(row, dict) or col not in row or row[col] is None:
                raise ValueError(f"Missing column {col!r}")
            if not isinstance(row[col], (int, str)) or isinstance(row[col], bool):
                raise ValueError(f"Invalid scalar in column {col!r}")
        if not str(row[args.id_col]).strip() or not str(row[args.prompt_col]).strip():
            raise ValueError("Source ID and prompt must contain text")
        cond = str(row[args.condition_col]) if args.condition_col else "default"
        identity = (str(row[args.id_col]), cond)
        if identity in seen:
            raise ValueError("Duplicate source ID within condition")
        seen.add(identity)
        stratum = str(row[args.strata_col]) if args.strata_col else "all"
        strata.setdefault(stratum, []).append(row)
    for bucket in strata.values():
        rng.shuffle(bucket)
    selected = []
    active = list(sorted(strata))
    n_target = min(args.n, len(rows))
    while len(selected) < n_target:
        rng.shuffle(active)
        for k in active:
            selected.append((k, strata[k].pop()))
            if len(selected) == n_target:
                break
        active = [k for k in active if strata[k]]
    rng.shuffle(selected)

    packet_id = uuid.uuid4().hex
    key_map = {}
    blind_rows = []
    for idx, (stratum, row) in enumerate(selected, 1):
        bid = f"B{idx:04d}"
        item = {"packet_id": packet_id, "blind_id": bid, "prompt": str(row[args.prompt_col]),
                "gold": str(row[args.gold_col]), "output": str(row[args.output_col]),
                "human_label": "", "notes": ""}
        key_map[bid] = {"source_id": str(row[args.id_col]), "condition": str(row[args.condition_col]) if args.condition_col else "default",
                        "stratum": stratum, "item_sha256": item_hash(item)}
        blind_rows.append(item)

    args.out_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out_dir.parent) as td:
        packet = Path(td) / "packet"
        packet.mkdir()
        for slot in ("A", "B"):
            sheet = list(blind_rows)
            rng.shuffle(sheet)
            with (packet / f"blind_sheet_annotator_{slot}.csv").open("w", encoding="utf-8", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=[*blind_rows[0], "rater_slot"])
                writer.writeheader()
                writer.writerows(dict(row, rater_slot=slot) for row in sheet)
        key = {"seed": args.seed, "n": len(blind_rows), "packet_id": packet_id,
               "source_sha256": file_hash(args.input), "source_path": os.path.relpath(args.input.resolve(), args.out_dir.resolve()), "items": key_map}
        (packet / "blind_key_secret.json").write_text(json.dumps(key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (packet / "blind_workbench.html").write_text(HTML_WORKBENCH, encoding="utf-8")
        if args.out_dir.exists():
            raise ValueError("Choose a fresh audit packet directory")
        packet.rename(args.out_dir)
    print(json.dumps({"status": "OK", "sampled": len(blind_rows), "out_dir": str(args.out_dir)}))
    return 0


def load_sheet(path: Path, slot: str, packet: dict) -> dict[str, str]:
    labels = {}
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            bid = row["blind_id"]
            if bid not in packet["items"] or bid in labels:
                raise ValueError(f"Unknown or duplicate blind ID in sheet {slot}")
            if row.get("packet_id") != packet["packet_id"] or row.get("rater_slot") != slot:
                raise ValueError(f"Wrong packet or annotator sheet for slot {slot}")
            if item_hash(row) != packet["items"][bid]["item_sha256"]:
                raise ValueError(f"Item content differs from the issued packet for {bid}")
            label = row["human_label"].strip()
            if label not in LABELS:
                raise ValueError(f"Missing or unrecognized label for {bid} on sheet {slot}")
            labels[bid] = label
    if not labels or set(labels) != set(packet["items"]):
        raise ValueError(f"Incomplete sheet {slot}")
    return labels


def cmd_compile(args: argparse.Namespace) -> int:
    packet = json.loads(args.key.read_text(encoding="utf-8"))
    key = packet["items"]
    rows_a = load_sheet(args.sheet_a, "A", packet)
    kappa = percent_agreement = None
    disagreements = []
    a_id = (args.rater_a_id or "").strip()
    b_id = (args.rater_b_id or "").strip()
    if b_id and not args.sheet_b:
        raise ValueError("A second rater ID requires sheet B")
    if args.sheet_b:
        if a_id and a_id.casefold() == b_id.casefold():
            raise ValueError("Supply distinct rater aliases")
        rows_b = load_sheet(args.sheet_b, "B", packet)
        ids = sorted(key)
        disagreements = [i for i in ids if rows_a[i] != rows_b[i]]
        kappa = cohens_kappa([rows_a[i] for i in ids], [rows_b[i] for i in ids])
        percent_agreement = round(1 - len(disagreements) / len(ids), 4)

    by_cond = {}
    for bid, meta in key.items():
        by_cond.setdefault(meta["condition"], Counter())[rows_a[bid]] += 1
    summary_rows = []
    for cond, counts in sorted(by_cond.items()):
        n = sum(counts.values())
        cats = {lbl: {"count": counts[lbl], "rate": round(counts[lbl] / n, 4),
                      "wilson_95ci": wilson_ci(counts[lbl], n)} for lbl in LABELS}
        summary_rows.append({"condition": cond, "n": n, "categories": cats})
    attested = bool(a_id and (not args.sheet_b or b_id))
    payload = {"n_items": len(key), "executed": attested, "rater_attestation": "operator_supplied_aliases" if attested else "unattested",
               "rater_ids": [x for x in (a_id, b_id) if x], "packet_id": packet["packet_id"],
               "source_sha256": packet["source_sha256"], "key_sha256": file_hash(args.key),
               "sheet_a_sha256": file_hash(args.sheet_a), "sheet_b_sha256": file_hash(args.sheet_b) if args.sheet_b else None,
               "double_rated": bool(args.sheet_b), "condition_blinded": True,
               "percent_agreement": percent_agreement, "cohens_kappa": kappa,
               "primary_rater_slot": "A", "disagreement_ids": disagreements,
               "scope": "Sample proportions for primary rater A; Wilson intervals assume independent sampled items within condition",
               "by_condition": summary_rows}
    receipt_dir = args.out.parent.resolve() if args.out else Path.cwd()
    files = {"key": args.key, "sheet_a": args.sheet_a, "source": args.key.parent / packet["source_path"]}
    if file_hash(files["source"]) != packet["source_sha256"]:
        raise ValueError("Raw audit source differs from the issued packet")
    if args.sheet_b:
        files["sheet_b"] = args.sheet_b
    payload["files"] = {name: os.path.relpath(path.resolve(), receipt_dir) for name, path in files.items()}
    outputs = {}
    if args.out:
        outputs[args.out] = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.latex_out:
        if args.out and args.latex_out.resolve() == args.out.resolve():
            raise ValueError("Choose separate JSON and TeX files")
        outputs[args.latex_out] = render_booktabs_latex(payload)
    created = []
    try:
        for path, content in outputs.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=path.parent) as td:
                tmp = Path(td) / "audit"
                tmp.write_text(content, encoding="utf-8")
                os.link(tmp, path)
            created.append(path)
    except OSError:
        for path in created:
            path.unlink()
        raise
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_s = sub.add_parser("sample")
    p_s.add_argument("--input", type=Path, required=True)
    p_s.add_argument("--id-col", default="id")
    p_s.add_argument("--strata-col", default=None)
    p_s.add_argument("--condition-col", default=None)
    p_s.add_argument("--prompt-col", default="prompt")
    p_s.add_argument("--gold-col", default="gold")
    p_s.add_argument("--output-col", default="output")
    p_s.add_argument("--n", type=int, default=120)
    p_s.add_argument("--seed", type=int, default=42)
    p_s.add_argument("--out-dir", type=Path, required=True)

    p_c = sub.add_parser("compile")
    p_c.add_argument("--key", type=Path, required=True)
    p_c.add_argument("--sheet-a", type=Path, required=True)
    p_c.add_argument("--sheet-b", type=Path, default=None)
    p_c.add_argument("--out", type=Path, default=None)
    p_c.add_argument("--latex-out", type=Path, default=None)

    p_c.add_argument("--rater-a-id", help="Operator-attested pseudonymous identifier for human annotator A")
    p_c.add_argument("--rater-b-id", help="Operator-attested pseudonymous identifier for human annotator B")
    args = parser.parse_args()
    try:
        return cmd_sample(args) if args.command == "sample" else cmd_compile(args)
    except (KeyError, TypeError, ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
