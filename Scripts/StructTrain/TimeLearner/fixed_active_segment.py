"""Frozen RC groups on C32 and one forward transfer of the earlier stem."""
from pathlib import Path
import json
import subprocess
import sys
from .exchange_sites import branch
from .packet_family_study import require, read, sha


def fixed(tmp,constants,t,cal):
    text=''.join(' '.join(map(str,row))+'\n' for row in [constants,t,*cal])
    result=subprocess.check_output([tmp/'fixed_active_segment'],input=text,text=True,timeout=120)
    first,*other=result.splitlines()
    q=dict(starts=list(map(int,first.split())),constants=constants)
    for row in other:
        k,v=row.split(' ',1)
        if k=='collision':q[k]=int(v)
        elif k=='refused':q[k]=v
        elif k=='threshold':q[k]=float(v)
        else:
            require(k in ('fitted','checked'),'unknown field')
            a,b,i,*paths=v.split()
            q[k]=dict(gap=float(b)-float(a),low=float(a),high=float(b),limiter=int(i))
            if paths:q['links']=list(map(int,paths))
    require(('collision' in q or 'refused' in q) != ('checked' in q),'unexpected stage')
    return q


def reduce(tmp,target,cal,initial,full):
    require(initial[:4]==full[:4] and initial[4:]==[86e6,86e6,1,1] and
            all(a!=b for a,b in zip(initial[4:],full[4:],strict=True)),'two changed groups')
    result={}
    for name,p in [('R',full[:6]+initial[6:]),('C',initial[:6]+full[6:])]:
        q=branch(tmp,target,p)
        result[name]=q
        if q['gap']<=8e-10:continue
        command=[tmp/'exchange_sites','cal']
        row=[*map(int,p[:2]),*map(int,p[4:6]),*p[6:]]
        text=''.join(' '.join(map(str,z))+'\n' for z in [target,row,*cal])
        data=subprocess.check_output(command,input=text,text=True,timeout=120)
        peaks=list(map(float,data.split()))
        require(len(peaks)==16,'calibration')
        low=max(q['low'],max(peaks))
        q.update(calibration=q['high']-low,highest=max(peaks))
    return result


def compare(base,tmp):
    folder=base/'C32'
    ref=read(base/'D434/summary.json')
    x=read(base/'D430/C20/A-policy/training.json')
    old=json.loads(x['model'])
    r=old['request']
    constants=[r['gain'],r['turn_on']]
    require(old['policy_source']==7 and x['windows']==51 and not x['error'],'prior record')
    result=dict(source=sha(base/'D430/C20/A-policy/training.json'),A={})
    for k in ('C20','C32'):
        params=read(base/k/'A-S/A-S-train.json')
        require(not params['model'] and not params['inputs'] and params['train'] and
                len(params['calibration'])==16,'training only')
        t,cal=params['target'],params['calibration']
        a=fixed(tmp,constants,t,cal)
        if k=='C20':
            require(a.get('links')==r['unit_links'] and abs(a['threshold']-old['threshold'])<1e-12,
                    'earlier settings')
        result['A'][k]=a
    require(ref['source']==sha(folder/'prediction.json') and t==ref['panel'][0],'prior diagnostic')
    d=ref['D']
    result['D']=reduce(tmp,t,cal,d['sites']['settings'],d['final']['settings'])
    return result


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
