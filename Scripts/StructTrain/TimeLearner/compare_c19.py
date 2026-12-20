"""Reproduce the C19 comparison and keep the separate middle-pair record distinct."""
import json
from pathlib import Path
import subprocess
import sys
from .allocate_c19 import BINARY, METHODS, verify, forecast, scheduled
from .controls_c19 import verify as controls
from .common_temporal_allocation import contrast_group
from .compare_c16 import pair_ticks
from .compare_c16r import changed
from .compare_c17 import replay, prefix, check_prediction
from .compare_c18 import axon, pairwise
from .compare_packet_families import native
from .compare_packet_restricted import table
from .guard_c19 import NODES, verify as guard
from .packet_family_study import read, require, sealed, sha


def training_probe(root,tmp,pred):
    a=read(root/'D-gap/D-gap-train.json')
    require(a['train'] and not a['inputs'],'training only')
    r=pred['D-gap']['settings'].split()
    data=' '.join(map(str,a['target']+r[1:3]+r[4:]))+'\n'
    require(data==(root/'tip.in').read_text(),'probe parameters')
    out=subprocess.check_output([tmp/'check_c17r_tip'],input=data,text=True,timeout=240)
    require(out==(root/'tip.txt').read_text(),'C19 probe diagnostic')
    before,after=[list(map(float,x.split())) for x in out.splitlines()]
    require(before[3]<0<after[3] and 0<after[4] and after[6]<after[7] and
            pred['D-tip']['refused']=='middle pair constraints','refusal cause')
    return dict(initial=before,proposed=after)


def compare(root,tmp):
    c,d,h=sealed(root)
    distance=verify(root,root.parent/'C18')
    for f,val in read(root/'declaration.json')['reader_versions'].items():
        require(sha(Path(__file__).parent/f)==val,'preregistered reader')
    prior=controls(root/'open',root.parent,tmp)
    require(prior==read(root/'open/results.json'),'prior controls')
    pred=forecast(root,tmp)
    require(pred==read(root/'prediction.json'),'forecast')
    diagnostic=training_probe(root,tmp,pred)
    methods=scheduled(pred)
    exp=read(root/'experiment.json')
    require(exp['methods']==methods and exp['binary']==BINARY and
            exp['design']==c['design'] and exp['sealed']==c['sealed'],'schedule')
    results,records,free={},{},{}
    for m in METHODS:
        if m not in methods:
            require(m=='A-if' and not (root/m).exists(),'missing run')
            results[m]=dict(alias='A-S',observed=0,fp=None)
            records[m]=[]
            continue
        r,rows=native(root,m)
        check_prediction(pred[m],r)
        results[m]=r
        records[m]=rows
        if not rows:
            if 'pair' in r:r['peak_ticks']=pair_ticks(root/m/(m+'-train'),r['pair'])
            continue
        require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'test identity')
        if m.startswith('D-'):
            free[m]=replay(root,tmp,m,r,rows)
            if m=='D-full':r['prefix']=prefix(root,d)
        else:
            free[m]=axon(root,tmp,m,r,rows,d)
    for m in NODES:
        require(m in free,'missing comparison model')
        results[m]['guard']=guard(root,m)
    contrasts={}
    for m,ref in [('D-tip','D-RC'),('D-gap','D-RC'),('D-full','D-RC'),
                  ('A-joint','A-S'),('A-sync','A-S'),('A-full','A-S'),('A-RC','A-S')]:
        if m in free and ref in free:
            contrasts[ref+' to '+m]=pairwise(root,records,ref,m)
    for m in ('D-gap','D-full'):
        contrasts[m+' to A-joint']=changed(records[m],records['A-joint'])

    def spikes(m,i):
        if m not in methods:return 'see A-S'
        return json.dumps(records[m][i]['spikes']) if records[m] else 'refused'
    table([[json.dumps(q.ticks),contrast_group(d.target,q),
            *[spikes(m,i) for m in METHODS],*[free[m][i] for m in free]]
           for i,q in enumerate(d.test)],tmp/'pairs.csv',
          ['ticks','group',*METHODS,*[m+' free peak' for m in free]])
    cols=('alias training_windows train_wall train_cpu error observed onsets fp threshold '
          'training_gap threshold_gap target_percent minimum_percent cpu').split()
    table([[m,*[results[m].get(k) for k in cols]] for m in METHODS],
          tmp/'comparison.csv',['method',*cols])
    return dict(design=c['design'],sealed=c['sealed'],target=d.target.ticks,distance=distance,
                excluded=len(h),results=results,contrasts=contrasts,controls=prior,tip_diagnostic=diagnostic)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
