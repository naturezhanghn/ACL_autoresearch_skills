"""Export the exact plotted summary records as a booktabs LaTeX table."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
from analyze_results import load
from figure_receipt import displayed


def escape(value):
    replacements = {'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#',
                    '_':r'\_','{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}'}
    return ''.join(replacements.get(c,c) for c in str(value))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--columns',nargs='+',required=True);p.add_argument('--digits',type=int,default=3)
    a=p.parse_args();receipt=a.output.with_suffix('.tex.json')
    if a.output.suffix!='.tex' or a.output.exists() or receipt.exists():p.error('Choose a fresh .tex output')
    if not 0<=a.digits<=12:p.error('digits must be 0..12')
    try:rows,raw=load(a.input)
    except (ValueError,TypeError,OSError) as e:p.error(str(e))
    if any(c not in r for r in rows for c in a.columns):p.error('Missing selected column')
    lines=[r'\begin{tabular}{'+'l'*len(a.columns)+'}',r'\toprule',
           ' & '.join(map(escape,a.columns))+r' \\',r'\midrule']
    for row in rows:
        cells=[]
        for c in a.columns:
            v=row[c]
            if isinstance(v,(dict,list,bool)):p.error('Invalid table cell')
            if isinstance(v,float) and not math.isfinite(v):p.error('Non-finite table value')
            if isinstance(v,str) and v.strip().lower() in {'nan','inf','+inf','-inf','infinity','+infinity','-infinity'}:p.error('Non-finite table value')
            if isinstance(v,float) or isinstance(v,str) and re.fullmatch(r'[+-]?(?:(?:[0-9]+\.[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?|[0-9]+[eE][+-]?[0-9]+)',v.strip()):
                try:
                    v = displayed(v, a.digits)
                except ValueError as exc:
                    p.error(str(exc))
            cells.append('--' if v is None else escape(v))
        lines.append(' & '.join(cells)+r' \\')
    lines.extend([r'\bottomrule',r'\end{tabular}'])
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x') as f:f.write('\n'.join(lines)+'\n')
    try:
        with receipt.open('x') as f:json.dump({'source_sha256':hashlib.sha256(raw).hexdigest(),
            'output_sha256':hashlib.sha256(a.output.read_bytes()).hexdigest(),'rows':len(rows),
            'columns':a.columns,'digits':a.digits,'missing':'--','rounding':'ROUND_HALF_UP'},f,indent=2)
    except OSError:a.output.unlink();raise


if __name__=='__main__':main()
