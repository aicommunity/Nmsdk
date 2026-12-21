"""One-contact removal and classification of actual A-S edits at training time."""
from pathlib import Path
import subprocess
import sys
import json
from .packet_family_study import read, require


def calculate(root,tmp):
    samples={}
    lines=[]
    for task,m in [('C16R','D-gap'),('C26','D-first')]:
        model=json.loads(read(root.parent/task/m/'training.json')['model'])
        t=model['request']
        require(t.get('middle_contacts',2)==2 and not t.get('tip',0),'contact count')
        lines.append(['D',task,*t['ticks'],t['site'],t['length'],t['resistance'],
                      t['shared_resistance'],t['middle_scale'],t['distal_scale']])
        samples[task,m]=model
    for task in ['S25-N',*['C'+str(i) for i in range(16,28)]]:
        p=root.parent/('S25/S25-N' if task=='S25-N' else task)/'A-S'
        fit=read(p/'training.json')
        model=json.loads(fit['model']) if fit.get('model') else fit['evidence']
        require(model['baseline']==1,'changed mode')
        samples[task,'A-S']=model
        lines.append(['A',task,*model['request']['center']])
    raw=subprocess.check_output([tmp/'contact_step'],text=True,timeout=300,
                                input=''.join(' '.join(map(str,row))+'\n' for row in lines))
    records={'D':{},'A':{}}
    for ref,line in zip(lines,raw.splitlines(),strict=True):
        kind,task,*fields=line.split()
        require([kind,task]==ref[:2],'order')
        if kind=='D':
            model=samples[task,'D-gap' if task=='C16R' else 'D-first']
            require(abs(float(fields[0])-model['late_max'])<1e-10,'old dendrite')
            def segment(a,b,c,d):
                return dict(peak=float(a),aux_gap=float(b),panel_gap=float(c),limiter=int(d))
            result=dict(original=segment(*fields[:4]),removed=segment(*fields[4:]))
        else:
            model=samples[task,'A-S']
            def mode(v):
                return dict(paths=list(map(int,v[:4])),gap=float(v[4]),limiter=int(v[5]))
            initial,final=mode(fields[:6]),mode(fields[6:12])
            changed=int(fields[12])
            require(final['paths']==model['request']['unit_links'] and changed==model['edits'],'fit')
            measured=(model['late_max']-model['stability']['low'] if 'late_max' in model
                      else model['measured_target']-model['measured_limiter'])
            require(abs(final['gap']-measured)<1e-10,'measured gap '+task)
            label=('unchanged' if not changed else 'optional' if initial['gap']>8e-10
                   else 'required' if final['gap']>8e-10 else 'insufficient')
            result=dict(initial=initial,final=final,step=label)
        records[kind][task]=result
    return records


if __name__=='__main__':
    print(json.dumps(calculate(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
