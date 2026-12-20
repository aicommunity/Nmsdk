"""Development audit D335/A275. Read training tasks only. No timing or cutoff search."""
import json
import subprocess
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

PLAN={
    'C16':('C16R/D-gap','C16/A-S'),
    'C17':('C17R/D-tip','C17R/A-joint'),
    'C18':('C18/D-tip','C18/A-S'),
    'C19':('C19/D-gap','C19/A-S'),
    'C20':('C20R/D-pair','C20R/A-edges'),
    'C21':('C21R/D-early','C21/A-S'),
}


def inputs(base,method):
    t=json.loads((base/(method+'-train.json')).read_bytes())
    if not (t['train'] and len(t['calibration'])==16 and not t['inputs'] and not t['model']):
        raise ValueError('training data required')
    return [t['target'],*t['calibration']]


def assess(rows,tool,m):
    txt=''.join(' '.join(map(str,row))+'\n' for row in rows)
    run=subprocess.run([tool,m],input=txt,text=True,capture_output=True,timeout=240)
    if run.returncode not in (0,2):raise ValueError(run.stderr)
    return dict(s.split(' ',1) for s in run.stdout.splitlines())


def review(root,tools,case,method):
    dend=method=='D-early'
    ref=PLAN[case][int(not dend)]
    prev=root/ref
    rows=inputs(prev,prev.name)
    s=method[0]+'-S'
    base=inputs(root/case/s,s)
    if rows!=base:raise ValueError('different training inputs')
    fit=assess(rows,tools/'check_c21_fit',method)
    data=json.loads((root/case/'prediction.json').read_bytes())
    ref_fit=json.loads((prev.parent/'prediction.json').read_bytes())[prev.name]
    original=data[s]
    out=dict(reference=ref,target=rows[0],proposed=fit,structural=original)
    if 'refused' in fit:return out
    a=list(map(float,fit['settings'].split()))
    if 'settings' in ref_fit:
        p=list(map(float,str(ref_fit['settings']).split()))
        out['same_layout_and_RC']=a==p
    if 'accepted' in ref_fit:
        out['same_threshold']=abs(float(ref_fit['accepted'])-float(fit['accepted']))<1e-12
    if not dend:
        gain,level=map(float,fit['stem'].split())
        out['changes_stem']=[gain!=2.1598832842500046,level!=.019279869369902336]
        out['nominal_resistances']=all(v==86e6 for v in a[5:])
        out['collision']=int(fit['collision'].split()[0])
        out['edits']=int(fit['search'].split()[-1])
    else:
        out['changes_RC']=[x!=v for x,v in zip(a[5:],[86e6,86e6,1.,1.])]
        out['unchanged_geometry']=a[1:5]==list(map(float,original['settings'].split()))[1:5]
    return out


if __name__=='__main__':
    root,tools=map(Path,sys.argv[1:])
    jobs=[(c,m) for c in PLAN for m in ['D-early','A-route']]
    with ThreadPoolExecutor(max_workers=4) as pool:
        out=dict(zip((c+'/'+m for c,m in jobs),pool.map(lambda job:review(root,tools,*job),jobs)))
    print(json.dumps(out,sort_keys=True,allow_nan=False,indent=2))
