"""Evaluate the one-at-a-time change on two already measured adjacent stimuli."""
from pathlib import Path
import json
import subprocess
import sys
from .packet_family_study import require, read, sealed


def evaluate(base,exe):
    inputs=[]
    path=base/'C26/development/adjacent'
    previous=read(path/'results.json')
    for task in ('C17','C19'):
        root=base/task
        _,d,_=sealed(root)
        t=list(d.target.ticks)
        observed=previous[task]
        neighbour=observed['D-full']['ticks']
        inputs.extend([[task],t,read(root/'guard/plan.json')['ticks'],neighbour])
        for method in ('D-RC','D-full'):
            r=read(root/method/'training.json')
            q=json.loads(r['model'])['request']
            require(q['ticks']==t and 'tip' not in q,'geometry')
            inputs.append([q['site'],q['length'],q.get('middle_contacts',2),q['resistance'],
                           q['shared_resistance'],q['middle_scale'],q['distal_scale']])
        inputs.extend(x.ticks for x in d.calibration[1:])
    stream=''.join(' '.join(map(str,row))+'\n' for row in inputs)
    raw=subprocess.run([exe],input=stream,text=True,check=True,timeout=300,capture_output=True)
    records={k:{} for k in previous}
    for line in raw.stdout.splitlines():
        task,m,high,basic,worst,res,initial,relative,margin,bound,delta,peak,*links=line.split()
        record=dict(target=float(high),basic=float(basic),worst=int(worst),
                    resistance=int(res),initial=float(initial) if m.startswith(("D-","R-")) else None,
                    relative=float(relative),
                    with_controls=float(margin),limiting=int(bound),
                    target_minus_neighbour=float(delta),neighbour=float(peak),links=list(map(int,links)))
        if m in previous[task]:
            old=previous[task][m]
            require(abs(record['target']-old['target'])<1e-12,'target')
            # A firing neuron can reset before its free maximum.
            if not old['spikes']:
                require(abs(record['neighbour']-old['peak'])<1e-12,'peak')
            else:
                require(record['neighbour']>old['threshold'],'crossing')
        require(m not in records[task],'duplicate result')
        records[task][m]=record
    for task,rows in records.items():
        require(set(rows)=={'D-tip-step','D-RC','R-only','D-full','A-sync','A-joint'},'scope')
        path=base/('C17R' if task=='C17' else task)/'D-tip/training.json'
        fit=read(path)
        v=rows['D-tip-step']
        if not fit['error']:
            require(json.loads(fit['model'])['request']['shared_resistance']==v['resistance'],'step')
        accepted=v['relative']>=v['initial'] and v['with_controls']>8e-10
        require(accepted==(not fit['error']),'training outcome')
        old=previous[task]['A-joint']
        fit=read(base/old['folder']/'A-joint/training.json')
        require(rows['A-joint']['links']==json.loads(fit['model'])['request']['unit_links'],'path')
    return records


if __name__=='__main__':
    print(json.dumps(evaluate(Path(sys.argv[1]),sys.argv[2]),sort_keys=True,allow_nan=False,indent=2))
