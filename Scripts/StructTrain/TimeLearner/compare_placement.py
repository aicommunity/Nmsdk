"""D441 and A368. Test paired geometry and one stem transfer. Training inputs only."""
from pathlib import Path
import json
import subprocess
import sys
from .common_temporal_allocation import training_controls
from .fixed_active_segment import fixed
from .packet_family_study import require,read,sha


def run(cmd,rows):
    text=''.join(' '.join(map(str,row))+'\n' for row in rows)
    return subprocess.check_output([cmd],input=text,text=True,timeout=240).splitlines()


def separation(values):
    a,b,w=values
    return dict(low=float(a),high=float(b),limiter=int(w),gap=float(b)-float(a))


def check(q,values):
    require(abs(values[0]-q['high'])<1e-10 and abs(max(values[1:])-q['low'])<1e-10,
            'placement replay')


def branch(tmp,t,cal,old):
    d=dict(previous=separation(old['training'].split()))
    for line in run(tmp/'paired_placement',[t,*cal]):
        k,*v=line.split()
        if k in ('geometry','placement','contacts'):d[k]=list(map(int,v))
        elif k in ('initial','training','checked'):d[k]=separation(v)
        elif k=='refused':d[k]=' '.join(v)
        elif k=='estimate':d[k]=list(map(float,v))
        elif k=='threshold':d[k]=float(v[0])
        else:raise ValueError(k)
    a,b,site,end=d['geometry']
    panel=[t,*[q.ticks for q in training_controls(t)]]
    def peaks(n,contacts,rows):
        require(len(contacts)==12 and max(contacts)==n,'fixed synapses')
        return [float(z.split()[1]) for z in run(tmp/'replay_fixed',[[n,.99,*contacts],*rows])]
    check(d['initial'],peaks(end,[1]*4+[site]*4+[end]*4,panel))
    if 'refused' in d:return d
    u,v,n=d['placement']
    if 'estimate' in d:
        require(all(abs(x-y)<=.5 for x,y in zip(d['estimate'],[u,v])),'quarter displacement')
    train=peaks(n,d['contacts'],panel)
    check(d['training'],train)
    d['improved']=d['training']['gap']>d['previous']['gap']
    if 'checked' in d:
        require(d['training']['gap']>8.e-10,'premature calibration')
        check(d['checked'],train+peaks(n,d['contacts'],cal))
    return d


def compare(base,tmp):
    f=base/'C32/A-policy/training.json'
    a=read(f)
    model=json.loads(a['model'])
    r=model['request']
    constants=[r['gain'],r['turn_on']]
    require(model['policy_source']==7 and a['windows']==51 and not a['error'],'prior record')
    result=dict(source=sha(f),tasks={})
    for k in ('C32','C33'):
        file=base/k/'D-S/D-S-train.json'
        job=read(file)
        require(not job['model'] and not job['inputs'] and job['train'] and
                len(job['calibration'])==16,'training only')
        t,cal=job['target'],job['calibration']
        pred=read(base/k/'prediction.json')
        d=branch(tmp,t,cal,pred['D-displaced'])
        ax=fixed(tmp,constants,t,cal)
        if k=='C32':
            require(ax.get('links')==r['unit_links'] and abs(ax['threshold']-model['threshold'])<1.e-12,
                    'original settings')
        else:
            orig=fixed(tmp,[2.1598832842500046,.019279869369902336],t,cal)
            require(abs(orig['threshold']-float(pred['A-policy']['accepted']))<1e-12,'nominal calibration')
            ax['nominal']=orig
        result['tasks'][k]=dict(job=sha(file),prediction=sha(base/k/'prediction.json'),D=d,A=ax)
    return result


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
