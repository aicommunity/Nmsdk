"""C32. Two intermediate states, two existing endpoints. No held-out rows."""
from pathlib import Path
import json
import subprocess
import sys
from .common_temporal_allocation import training_controls
from .packet_family_study import require, read, sha


def run(cmd,rows):
    data=''.join(' '.join(map(str,row))+'\n' for row in rows)
    out=subprocess.check_output([cmd],input=data,text=True,timeout=150)
    values=[line.split() for line in out.splitlines()]
    require(len(values)==8,'length')
    return values


def branch(tmp,t,values):
    site,length,ext,n,*rc=values
    require(ext==0 and n==1 and len(rc)==4,'three contacts')
    require(all(int(i)==i for i in [site,length,*rc[:2]]),'integer fields')
    v=run(tmp/'exchange_sites',[t,[int(site),int(length),int(rc[0]),int(rc[1]),*rc[2:]]])
    a=[dict(early=int(i),pre=float(x),late=int(j),post=float(y)) for i,x,j,y in v]
    peaks=[a[0]['pre'],*[max(r['pre'],r['post']) for r in a[1:]]]
    high=a[0]['post']
    return dict(levels=a,settings=values,limiter=peaks.index(max(peaks)),high=high,
                low=max(peaks),gap=high-max(peaks))


def stem(tmp,panel,links,gain,on):
    rows=run(tmp/'replay_c18_axon',[[*links,gain,on,.99],*panel])
    observations=[]
    for f,h,*edges in rows:
        require(int(f)<0 and len(edges)==8,'onsets')
        observations.append(dict(peak=float(h),rises=list(map(int,edges[:4])),falls=list(map(int,edges[4:]))))
    peaks=[r['peak'] for r in observations]
    low=max(peaks[1:])
    return dict(levels=observations,gain=gain,on=on,links=links,high=peaks[0],low=low,
                limiter=peaks[1:].index(low)+1,gap=peaks[0]-low)


def same(q,p):
    x,y,j=map(float,p['training'].split())
    require(abs(q['high']-y)<1.e-12 and abs(q['low']-x)<1.e-12 and q['limiter']==j,'common training panel')


def paths(a,b):
    require(a[:4]!=b[:4] and a[2:4]==b[2:4]==[0,1] and a[4:]==[86e6,86e6,1,1],'matched contacts')
    return dict(baseline=a,sites=b[:4]+a[4:],parameters=a[:4]+b[4:],final=b)


def forecast(base,tmp):
    folder=base/'C32'
    x=read(folder/'prediction.json')
    t=read(folder/'D-S/D-S-train.json')['target']
    panel=[t,*[list(z.ticks) for z in training_controls(t)]]
    require(t==[20,249,293,520] and x['D-policy']['failed']==18 and x['D-policy']['selected']==0,'scope')
    settings=[list(map(float,x[m]['settings'].split()[1:])) for m in ['D-S','D-policy']]
    d={k:branch(tmp,t,v) for k,v in paths(*settings).items()}
    same(d['baseline'],x['D-S'])
    same(d['final'],x['D-policy'])
    q=x['D-displaced']
    lo,hi,j=map(float,q['training'].split())
    d['displaced']=dict(placement=q['placement'],low=lo,high=hi,limiter=int(j),gap=hi-lo)
    e=read(folder/'A-S/training.json')['evidence']['request']
    ref=x['A-policy']
    g,on=map(float,ref['stem'].split())
    a=e['unit_links']
    require(e['turn_on']==on and e['gain']!=g and ref['policy_source']==7 and
            ref['settings']==x['A-RC']['settings']==x['A-S']['settings'] and
            list(map(float,ref['settings'].split()))==[0,*a,*[86e6]*4],'only gain changes')
    ax=dict(baseline=stem(tmp,panel,a,e['gain'],on),final=stem(tmp,panel,a,g,on))
    same(ax['baseline'],x['A-S'])
    same(ax['final'],ref)
    return dict(panel=panel,source=sha(folder/'prediction.json'),D=d,A=ax)


def verify(base,tmp):
    info=forecast(base,tmp)
    folder=base/'C32'
    records={}
    for m in ['D-S','D-policy','A-S','A-RC','A-policy','A-full','D-full']:
        f=folder/m/'training.json'
        x=read(f)
        initial=m in ('D-S','A-S','A-RC')
        e=x['evidence'] if initial else json.loads(x['model'])
        ref=info[m[0]]['baseline' if initial else 'final']
        q=e['request']
        s=e['stability']
        if initial:
            require(x['error']=='packet_training_gap' and x['windows']==2 and
                    x['pair']['control']==info['panel'][ref['limiter']] and
                    abs(x['pair']['gap']-ref['gap'])<1e-10,'observed failed pair')
        else:
            require(not x['error'] and x['windows']==51 and abs(e['late_max']-ref['high'])<1e-10,'admission')
        require(abs(s['low']-ref['low'])<1e-12 and abs(s['high']-ref['high'])<1e-12,'signals')
        if m[0]=='A':
            require(q.get('unit_links',q.get('delays'))==ref['links'] and
                    q['gain']==ref['gain'] and q['turn_on']==ref['on'] and
                    q.get('synapse_ohms',[86e6]*4)==[86e6]*4,'matched paths')
        else:
            require([q['site'],q['length'],q.get('tip',0),q.get('middle_contacts',2),q['resistance'],
                     q.get('shared_resistance',86e6),q['middle_scale'],q['distal_scale']]==ref['settings'],'matched branch')
        records[m]=sha(f)
    return dict(info,records=records)


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
