"""C25. Reconstruct submitted projects and compare on the identical test panel."""
import json
import subprocess
import sys
from pathlib import Path
from . import allocate_c25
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
    return compare_trial(root,tmp,allocate_c25,'C25','C24')


def compare_trial(root,tmp,protocol,name,previous):
    c,d,h=sealed(root)
    nodes=protocol.NODES
    distance=protocol.verify(root,root.parent/previous)
    pred=protocol.forecast(root,tmp)
    require(pred==read(root/'prediction.json'),'forecast')
    methods,ref=protocol.selection(pred)
    exp=read(root/'experiment.json')
    require(read(root/'selection.json')==dict(native=methods,reference=ref) and
            exp['methods']==methods and exp['binary']==protocol.BINARY and
            all(c[k]==exp[k] for k in ('design','sealed')),'experiment')
    extra=middle_controls(d.target.ticks)
    require(bool(extra)==(root/'guard/plan.json').exists(),'middle controls')
    if extra:
        plan=read(root/'guard/plan.json')
        require(plan['diagnostic']==sha(root/'prediction.json') and
                plan['ticks']==list(extra[0].ticks) and plan['nodes']==nodes,'wrong supplement')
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
        if m in ('D-first','D-staged') and 'position' in pred[m]:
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
        if extra and m in nodes:r['guard']=guard_c20.verify(root,m,nodes)
    comparisons=[('A-S','A-RC'),('A-S','A-full'),('A-S','A-route'),('D-RC','D-restore'),
                ('D-full','D-restore'),('D-first','D-RC'),('D-first','D-restore'),('D-first','D-full'),
                ('D-first','A-S'),('D-first','A-route'),('D-scale','D-RC'),('D-scale','D-first'),
                ('D-scale','D-full'),('D-scale','A-S'),('D-scale','A-route')]
    if name in ('C26','C27','C28','C29','C30','C31'):
        comparisons.extend([('D-S','D-scale'),
                ('D-S','A-coupled'),('D-scale','A-coupled'),('D-full','A-full'),
                ('A-S','A-coupled'),('A-RC','A-coupled'),('A-full','A-coupled'),('A-route','A-coupled')])
    if name=='C27':
        comparisons.extend([('D-S','A-S'),('D-first','A-coupled'),('D-RC','A-RC')])
    if name=='C34':
        comparisons.extend([(m,'D-eighths') for m in ['D-S','D-RC','D-full','D-policy','D-capacity']])
        comparisons.append(('D-eighths','A-policy'))
    if name in ('C33','C34'):
        comparisons.extend([(m,'D-capacity') for m in ['D-S','D-RC','D-full','D-policy']])
        comparisons.append(('D-capacity','A-policy'))
    if name in ('C32','C33','C34','C35'):
        comparisons.extend([('D-S','A-S'),('D-RC','A-RC'),('D-full','A-full'),
                            ('D-policy','A-policy'),('D-S','D-policy'),('D-RC','D-policy'),('D-full','D-policy'),
                            ('A-S','A-policy'),('A-RC','A-policy'),('A-full','A-policy')])
    if name=='C31':
        comparisons.extend([(m,'D-displaced') for m in ['D-S','D-RC','D-full','D-staged']])
        comparisons.extend([('D-displaced','A-S'),('D-displaced','A-coupled')])
    if name=='C30':
        comparisons.extend([(m,'D-fixed') for m in ['D-S','D-RC','D-full','D-staged']])
        comparisons.extend([('D-fixed','A-S'),('D-fixed','A-coupled')])
    if name in ('C28','C29','C30','C31'):
        comparisons.extend([('D-S','A-S'),('D-RC','A-RC'),('D-S','D-staged'),
                            ('D-RC','D-staged'),('D-full','D-staged'),
                            ('D-staged','A-coupled'),('D-staged','A-route')])
    for m,n in comparisons:
        if not records.get(m) or not records.get(n):continue
        if m[0]==n[0]:
            q=pairwise(root,records,m,n)
            q['different_training_traces']=training_difference(root,m,n)
        else:q=changed(records[m],records[n])
        changes[m+' to '+n]=q
    if any(records.values()):
        output(tmp,dict.fromkeys(methods,name),results,records,free,next(v for v in records.values() if v))
    else:
        output(tmp,dict.fromkeys(methods,name),results,records,free,[])
    return dict(known_target=False,design=c['design'],sealed=c['sealed'],target=d.target.ticks,
                previous_inputs=len(h),distance=distance,results=results,changes=changes,controls=ref)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
