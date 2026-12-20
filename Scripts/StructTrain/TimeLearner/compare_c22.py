"""C22 audit. No fitted values may change during diagnostics."""
import json
import subprocess
import sys
from pathlib import Path
from .allocate_c22 import BINARY, verify, forecast, selection
from .compare_c16 import pair_ticks, check_replay
from .compare_c16r import changed
from .compare_c17 import replay, check_prediction, prefix
from .compare_c18 import axon, pairwise
from .compare_c21 import output, training_difference
from .compare_packet_families import native
from .compare_packet_restricted import freeze_lines, table
from .packet_family_study import require, read, sealed, sha
from . import controls_c22, predict_opposite


def diagnostic(folder,tmp,records,free,d):
    item=read(folder/'diagnostic/forecast.json')
    require(sha(Path(__file__).parent/'predict_opposite.py')==item['source'],'diagnostic changed')
    pred=predict_opposite.forecast(folder,tmp/'predict_opposite')
    require(pred==item['predictions'],'risk reconstruction')
    rows=[]
    for m,p in pred.items():
        admission=read(folder/m/'training.json')
        if not records[m]:continue
        require(item['time']<admission['released'],'after release '+m)
        model=json.loads(admission['model'])
        require(abs(p['level']-model['threshold'])<1e-12,'different level')
        for k,dx in enumerate([1,-1]):
            x=list(d.target.ticks)
            x[1]+=dx
            x[2]-=dx
            i,=[i for i,z in enumerate(records[m]) if list(z['ticks'])==x]
            r=records[m][i]
            obs=bool(r['spikes'])
            require(obs==(free[m][i]>=model['threshold']),'crossing')
            rows.append([m,dx,-dx,p['level'],p['opposite'][k],free[m][i],
                         free[m][i]-p['opposite'][k],p['alarm'][k],obs])
    table(rows,tmp/'diagnostic.csv',
          'method dx dy threshold estimate measured residual estimated_spike observed_spike'.split())
    return rows


def compare(root,tmp):
    c,d,h=sealed(root)
    distance=verify(root,root.parent/'C21R')
    pred=forecast(root,tmp)
    require(pred==read(root/'prediction.json'),'forecast')
    methods,ref=selection(pred)
    exp=read(root/'experiment.json')
    require(read(root/'selection.json')==dict(native=methods,reference=ref) and
            exp['methods']==methods and exp['binary']==BINARY and
            all(c[k]==exp[k] for k in ('design','sealed')) and
            not (root/'guard/plan.json').exists(),'experiment')
    prior=controls_c22.equations(root/'development/open',tmp)
    require(prior==read(root/'development/open/transfer.json'),'open transfer')
    recovery=controls_c22.recovery(root/'development',root.parent/'C16R')
    results,records,free,changes={},{},{},{}
    for m in methods:
        r,rows=native(root,m)
        results[m]=r
        records[m]=rows
        check_prediction(pred[m],r)
        r['admitted']=bool(rows)
        if not rows:
            if 'pair' in r:r['peak_ticks']=pair_ticks(root/m/(m+'-train'),r['pair'])
            continue
        require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'test identity')
        if m.startswith('D-'):
            free[m]=replay(root,tmp,m,r,rows)
            if m=='D-full':r['prefix']=prefix(root,d)
        else:
            free[m]=axon(root,tmp,m,r,rows,d)
            if m=='A-route':
                text=freeze_lines(root,m,r,rows)
                obs=[list(map(int,t.split()[4:8])) for t in text.splitlines()[1:]]
                require(obs==r['timing']['test'],'recorded starts')
                check_replay(rows,subprocess.check_output([tmp/'replay_packet_restricted'],
                             input=text,text=True,timeout=240))
                r['timing']['measured_test']=True
    for m,n in [('A-S','A-RC'),('A-S','A-full'),('A-S','A-route'),('D-RC','D-restore'),
                ('D-full','D-restore'),('D-restore','A-route')]:
        if not records[m] or not records[n]:continue
        if m[0]==n[0]:
            q=pairwise(root,records,m,n)
            q['different_training_traces']=training_difference(root,m,n)
        else:
            q=changed(records[m],records[n])
        changes[m+' to '+n]=q
    risk=diagnostic(root,tmp,records,free,d)
    output(tmp,dict.fromkeys(methods,'C22'),results,records,free,next(v for v in records.values() if v))
    return dict(known_target=False,design=c['design'],sealed=c['sealed'],target=d.target.ticks,
                previous_inputs=len(h),distance=distance,open_controls=prior,recovery=recovery,
                results=results,changes=changes,controls=ref,diagnostic=risk)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
