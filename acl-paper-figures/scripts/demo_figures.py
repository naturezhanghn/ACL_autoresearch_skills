"""Run all figure branches on labeled synthetic fixtures; never paper evidence."""
import argparse
import json
import subprocess
import sys
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Choose a fresh demonstration directory')
    a.output.mkdir(parents=True);s=Path(__file__).parent
    def save(name,rows):
        f=a.output/name;f.write_text(json.dumps(rows,indent=2)+'\n');return f
    def run(script,*args):
        v=subprocess.run([sys.executable,str(s/script),*map(str,args)],capture_output=True,text=True)
        if v.returncode:raise RuntimeError(script+': '+v.stderr)
    (a.output/'SYNTHETIC_ONLY.txt').write_text('All data here are deterministic synthetic test fixtures, NOT research results.\n')
    runs=save('runs.json',[{'method':m,'seed':str(i),'value':.55+i*.04+(0.08 if m=='proposed'else 0)}for m in ['baseline','proposed']for i in range(5)])
    pred=save('predictions.json',[{'id':str(i),'confidence':v,'correct':c,'gold':g,'prediction':p}for i,(v,c,g,p)in enumerate([(1,1,'A','A'),(.8,1,'B','B'),(.8,0,'A','B'),(.6,1,'A','A'),(.4,0,'B','A'),(.2,1,'B','B')])])
    for mode,src,out,opts in [
        ('mean',runs,'summary.json',['--group','method','--unit','seed','--value','value']),
        ('paired',runs,'delta.json',['--unit','seed','--value','value','--method','method','--baseline','baseline','--treatment','proposed']),
        ('reliability',pred,'reliability.json',['--unit','id','--score','confidence','--correct','correct','--bins','5']),
        ('risk-coverage',pred,'risk.json',['--unit','id','--score','confidence','--correct','correct']),
        ('confusion',pred,'confusion.json',['--unit','id','--truth','gold','--prediction','prediction','--labels','A','B'])]:
        run('analyze_results.py',mode,src,a.output/out,*opts,'--unit-description','synthetic test unit')
    summary=a.output/'summary.json';delta=json.loads((a.output/'delta.json').read_text());delta[0]['comparison']='proposed - baseline';save('delta_plot.json',delta)
    reliability=json.loads((a.output/'reliability.json').read_text());save('nonempty_bins.json',[r for r in reliability if r['count']>0]);save('bin_filter.json',{'rule':'count > 0','removed_empty_bins':sum(r['count']==0 for r in reliability)})
    trend=save('trend.json',[{'budget':i,'quality':.4+.1*i,'low':.38+.1*i,'high':.42+.1*i}for i in range(1,5)])
    charts=[('compare',summary,['--x','method','--y','estimate','--low','low','--high','high']),
        ('forest',a.output/'delta_plot.json',['--x','comparison','--y','estimate','--low','low','--high','high']),
        ('trend',trend,['--x','budget','--y','quality','--low','low','--high','high']),
        ('scatter',trend,['--x','budget','--y','quality']),
        ('hist',runs,['--x','value']),('ecdf',runs,['--x','value','--series','method']),
        ('box',runs,['--x','method','--y','value']),('violin',runs,['--x','method','--y','value']),
        ('heatmap',a.output/'confusion.json',['--row','truth','--x','prediction','--y','count']),
        ('reliability',a.output/'nonempty_bins.json',['--x','mean_confidence','--y','accuracy']),
        ('risk-coverage',a.output/'risk.json',['--x','coverage','--y','risk'])]
    for kind,source,opts in charts:
        run('render_data.py',kind,source,a.output/(kind+'.pdf'),*opts,'--note','SYNTHETIC FIXTURE ONLY')
    run('export_table.py',summary,a.output/'main.tex','--columns','method','estimate','low','high','n_units')
    print(json.dumps({'status':'passed','analyses':5,'plots':11,'tables':1,'output':str(a.output),'data':'synthetic'}))


if __name__=='__main__':main()
