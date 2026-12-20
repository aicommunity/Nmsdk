"""C25. Reconstruct submitted projects and compare on the identical test panel."""
import json
import subprocess
import sys
from pathlib import Path
from .allocate_c25 import BINARY, verify, forecast, selection, NODES
from .compare_c16 import pair_ticks, check_replay
from .compare_c16r import changed, reconstruct
from .compare_c17 import replay, check_prediction, prefix
from .compare_c18 import axon, pairwise
from .compare_c21 import output, training_difference
from .compare_packet_families import native
from .compare_packet_restricted import freeze_lines
from .packet_family_study import require, read, sealed, sha
from .compare_split import measure_split
from .common_temporal_allocation import middle_controls
from . import guard_c20


def compare(root,tmp):
    c,d,h=sealed(root)
    distance=verify(root,root.parent/'C24')
    pred=forecast(root,tmp)
    require(pred==read(root/'prediction.json'),'forecast')
    methods,ref=selection(pred)
    exp=read(root/'experiment.json')
    require(read(root/'selection.json')==dict(native=methods,reference=ref) and
            exp['methods']==methods and exp['binary']==BINARY and
            all(c[k]==exp[k] for k in ('design','sealed')),'experiment')
    extra=middle_controls(d.target.ticks)
    require(bool(extra)==(root/'guard/plan.json').exists(),'middle controls')
    if extra:
        plan=read(root/'guard/plan.json')
        require(plan['diagnostic']==sha(root/'prediction.json') and
                plan['ticks']==list(extra[0].ticks) and plan['nodes']==NODES,'wrong supplement')
    results,records,free,changes={},{},{},{}
    for m in methods:
        r,rows=native(root,m)
        results[m]=r
        records[m]=rows
        check_prediction(pred[m],r)
        r['admitted']=bool(rows)
        if m=='D-first' and ('training' in pred[m]):
            model=r['model'] if rows else read(root/m/'training.json')['evidence']
            require(pred[m]['stage']==model['selected_baseline'],'wrong dispatch')
        if not rows:
            if 'pair' in r:r['peak_ticks']=pair_ticks(root/m/(m+'-train'),r['pair'])
            require(not (root/'guard'/m).exists(),'guard without admission')
            continue
        require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'test identity')
        if m=='D-first' and 'position' in pred[m]:
            free[m]=measure_split(tmp,pred[m],r,rows)
        elif m.startswith('D-'):
            free[m]=replay(root,tmp,m,r,rows)
            if m=='D-full':r['prefix']=prefix(root,d)
        elif m=='A-RC':
            free[m]=reconstruct(root,m,r,rows,tmp,pred[m])
        else:
            free[m]=axon(root,tmp,m,r,rows,d)
            if m=='A-route':
                text=freeze_lines(root,m,r,rows)
                obs=[list(map(int,t.split()[4:8])) for t in text.splitlines()[1:]]
                require(obs==r['timing']['test'],'recorded starts')
                check_replay(rows,subprocess.check_output([tmp/'replay_packet_restricted'],
                             input=text,text=True,timeout=240))
                r['timing']['measured_test']=True
        if extra and m in NODES:r['guard']=guard_c20.verify(root,m,NODES)
    for m,n in [('A-S','A-RC'),('A-S','A-full'),('A-S','A-route'),('D-RC','D-restore'),
                ('D-full','D-restore'),('D-first','D-RC'),('D-first','D-restore'),('D-first','D-full'),
                ('D-first','A-S'),('D-first','A-route'),('D-scale','D-RC'),('D-scale','D-first'),
                ('D-scale','D-full'),('D-scale','A-S'),('D-scale','A-route')]:
        if not records.get(m) or not records.get(n):continue
        if m[0]==n[0]:
            q=pairwise(root,records,m,n)
            q['different_training_traces']=training_difference(root,m,n)
        else:q=changed(records[m],records[n])
        changes[m+' to '+n]=q
    if any(records.values()):
        output(tmp,dict.fromkeys(methods,'C25'),results,records,free,next(v for v in records.values() if v))
    else:
        output(tmp,dict.fromkeys(methods,'C25'),results,records,free,[])
    return dict(known_target=False,design=c['design'],sealed=c['sealed'],target=d.target.ticks,
                previous_inputs=len(h),distance=distance,results=results,changes=changes,controls=ref)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
