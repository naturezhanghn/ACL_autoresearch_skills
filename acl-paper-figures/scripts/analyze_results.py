"""Explicit, reproducible aggregation for figure and table inputs (no model calls)."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import tempfile
from pathlib import Path
import numpy as np


def load(path):
    raw = path.read_bytes()
    if path.suffix == '.json':
        rows = json.loads(raw)
    elif path.suffix in {'.csv', '.tsv'}:
        reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')),
                                delimiter='\t' if path.suffix == '.tsv' else ',')
        if len(set(reader.fieldnames or [])) != len(reader.fieldnames or []):
            raise ValueError('Duplicate column names')
        rows = list(reader)
    else:
        raise ValueError('Input must be CSV, TSV or a JSON record array')
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise ValueError('Expected non-empty records')
    return rows, raw


def field(row, key):
    v = row.get(key)
    if v is None or isinstance(v, (bool, list, dict)) or not str(v).strip():
        raise ValueError('Missing or invalid column: ' + key)
    return v


def num(row, key):
    v = float(field(row, key))
    if not math.isfinite(v):
        raise ValueError('Non-finite numeric input: ' + key)
    return v


def bootstrap(values, rng, repetitions, confidence):
    values = np.asarray(values, dtype=float)
    if len(values) < 2:
        raise ValueError('Intervals need at least two independent units')
    estimates = []
    # Bounded temporary allocation even for large evaluation tables.
    for _ in range(repetitions):
        estimates.append(float(rng.choice(values, len(values), replace=True).mean()))
    tail = (1-confidence)/2
    return np.quantile(estimates, [tail, 1-tail]).tolist()


def analyze(rows, a):
    rng = np.random.default_rng(a.seed)
    groups = {}
    for row in rows:
        key = tuple(str(field(row, c)) for c in a.group)
        groups.setdefault(key, []).append(row)
    output = []
    for key, subset in groups.items():
        base = dict(zip(a.group, key))
        if a.mode in {'mean', 'paired'}:
            units = {}
            if a.mode == 'mean':
                for row in subset:
                    u = str(field(row, a.unit))
                    if u in units:
                        raise ValueError('Duplicate independent unit; explicitly aggregate dependent observations first')
                    units[u] = num(row, a.value)
                values = list(units.values())
            else:
                arms = {a.baseline: {}, a.treatment: {}}
                for row in subset:
                    method = str(field(row, a.method))
                    if method not in arms:
                        raise ValueError('Unexpected method in paired input; provide the declared two-arm comparison')
                    u = str(field(row, a.unit))
                    if u in arms[method]:
                        raise ValueError('Duplicate paired unit')
                    arms[method][u] = num(row, a.value)
                if not arms[a.baseline] or set(arms[a.baseline]) != set(arms[a.treatment]):
                    raise ValueError('Paired comparison requires identical nonempty unit sets')
                values = [arms[a.treatment][u]-arms[a.baseline][u] for u in sorted(arms[a.baseline])]
                base.update(baseline=a.baseline, treatment=a.treatment)
            lo, hi = bootstrap(values, rng, a.bootstrap, a.confidence)
            output.append(dict(base, estimate=float(np.mean(values)), low=lo, high=hi,
                               n_units=len(values), interval='percentile bootstrap', confidence=a.confidence))
        elif a.mode in {'reliability', 'risk-coverage'}:
            seen = set()
            vals = []
            for row in subset:
                u = str(field(row, a.unit))
                if u in seen:
                    raise ValueError('Duplicate evaluation unit')
                seen.add(u)
                score, correct = num(row, a.score), num(row, a.correct)
                if not 0 <= score <= 1 or correct not in {0, 1}:
                    raise ValueError('Scores must be in [0,1]; correctness must be 0 or 1')
                vals.append((score, correct))
            if a.mode == 'reliability':
                bins = [[] for _ in range(a.bins)]
                for s, c in vals:
                    bins[min(int(s*a.bins), a.bins-1)].append((s, c))
                ece = sum(len(v)/len(vals)*abs(np.mean([s for s,c in v])-np.mean([c for s,c in v])) for v in bins if v)
                for i, v in enumerate(bins):
                    output.append(dict(base, bin=i, bin_low=i/a.bins, bin_high=(i+1)/a.bins,
                        mean_confidence=float(np.mean([s for s,c in v])) if v else None,
                        accuracy=float(np.mean([c for s,c in v])) if v else None,
                        count=len(v), n_total=len(vals), ece=float(ece)))
            else:
                # Complete score-tie blocks: never invent a reachable partial-tie policy.
                tie_groups = {}
                for s,c in vals:
                    tie_groups.setdefault(s, []).append(c)
                accepted = wrong = 0
                for threshold in sorted(tie_groups, reverse=True):
                    block = tie_groups[threshold];accepted += len(block);wrong += len(block)-sum(block)
                    output.append(dict(base, threshold=threshold, coverage=accepted/len(vals),
                        risk=wrong/accepted, wrong_returned_rate=wrong/len(vals),
                        accepted=accepted, wrong=int(wrong), n_total=len(vals)))
        else:
            labels = a.labels
            if len(set(labels)) != len(labels):
                raise ValueError('Duplicate class labels')
            counts = {(x,y): 0 for x in labels for y in labels}
            seen = set()
            for row in subset:
                u = str(field(row, a.unit))
                if u in seen:raise ValueError('Duplicate evaluation unit')
                seen.add(u)
                x,y = str(field(row,a.truth)), str(field(row,a.prediction))
                if (x,y) not in counts:raise ValueError('Observed label missing from declared label set')
                counts[x,y] += 1
            for (x,y), count in counts.items():
                denominator = sum(counts[x,z] for z in labels)
                output.append(dict(base, truth=x, prediction=y, count=count,
                    row_total=denominator, rate=count/denominator if denominator else None))
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=['mean','paired','reliability','risk-coverage','confusion'])
    p.add_argument('input', type=Path);p.add_argument('output', type=Path)
    p.add_argument('--group', nargs='*', default=[])
    p.add_argument('--unit', required=True, help='Independent unit / unique evaluated case ID')
    for k in ['value','method','baseline','treatment','score','correct','truth','prediction']:
        p.add_argument('--'+k)
    p.add_argument('--labels', nargs='+');p.add_argument('--bins', type=int, default=10)
    p.add_argument('--bootstrap', type=int, default=2000);p.add_argument('--confidence', type=float, default=.95)
    p.add_argument('--seed', type=int, default=2027)
    p.add_argument('--unit-description', required=True, help='E.g. independent training seed; one mean per report')
    a = p.parse_args()
    required = {'mean':['value'],'paired':['value','method','baseline','treatment'],
                'reliability':['score','correct'],'risk-coverage':['score','correct'],
                'confusion':['truth','prediction','labels']}[a.mode]
    if any(not getattr(a,k) for k in required):p.error('Missing mode-specific columns: '+', '.join(required))
    if a.mode == 'paired' and a.baseline == a.treatment:p.error('Baseline and treatment must differ')
    if not 0 < a.confidence < 1 or a.bootstrap < 100 or a.bins < 2:p.error('Invalid confidence, repetitions or bins')
    if len(set(a.group)) != len(a.group):p.error('Duplicate grouping fields')
    reserved = {'estimate','low','high','n_units','interval','confidence','baseline','treatment','bin','bin_low','bin_high','mean_confidence','accuracy','count','n_total','ece','threshold','coverage','risk','wrong_returned_rate','accepted','wrong','truth','prediction','row_total','rate'}
    if set(a.group)&reserved:p.error('Grouping column conflicts with output column')
    receipt = a.output.with_suffix(a.output.suffix+'.receipt.json')
    if a.output.exists() or receipt.exists() or a.output.suffix != '.json':p.error('Choose a fresh .json output')
    try:
        rows, raw = load(a.input);out = analyze(rows,a)
        a.output.parent.mkdir(parents=True,exist_ok=True)
        payload = (json.dumps(out,indent=2,allow_nan=False)+'\n').encode()
        meta = {'source_sha256':hashlib.sha256(raw).hexdigest(),'source_rows':len(rows),'output_rows':len(out),
                'output_sha256':hashlib.sha256(payload).hexdigest(),'options':vars(a),'numpy':np.__version__,
                'estimand':'equal-weight independent-unit mean/difference' if a.mode in {'mean','paired'} else 'pooled descriptive diagnostic; no guarantee or threshold tuning'}
        with tempfile.TemporaryDirectory(dir=a.output.parent) as td:
            f=Path(td)/'data';f.write_bytes(payload);m=Path(td)/'receipt';m.write_text(json.dumps(meta,default=str,indent=2)+'\n')
            os.link(f,a.output)
            try:os.link(m,receipt)
            except OSError:a.output.unlink();raise
    except (ValueError,TypeError,OSError) as e:p.error(str(e))
    print(json.dumps({'status':'saved','rows':len(out),'output':str(a.output)}))


if __name__ == '__main__':main()
