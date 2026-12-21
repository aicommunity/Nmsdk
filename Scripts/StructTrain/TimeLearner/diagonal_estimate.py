"""D440 / A367. Predict a mixed response without using either withheld diagonal."""
import json
from pathlib import Path
import sys
import time
from .threshold_origin import replay
from .packet_family_study import require,read,digest,training,write

TRAIN=((0,0),(-1,0),(0,1),(1,0),(0,-1),(-1,-1),(1,1))
OPPOSITE=((-1,1),(1,-1))


def estimate(v):
    start,left,up,right,down,minus,plus=v
    term=((plus-right-up+start)+(minus-left-down+start))/2
    return dict(term=term,additive=[left+up-start,right+down-start],
                corrected=[left+up-start-term,right+down-start-term])


def inputs(target,offsets):
    a,b,c,d=target
    return [dict(ticks=[a,b+x,c+y,d]) for x,y in offsets]


def learn(tmp,m,report):
    model=json.loads(report['model'])
    r=model['request']
    level=model['threshold']
    target=r.get('ticks',r.get('center'))
    panel=inputs(target,TRAIN)
    # The equation reader expects 33 inputs. Pad with copies of the target only.
    v=replay(tmp,r,None,level,panel+[panel[0]]*26,m)
    peaks=[x for _,x in v[:7]]
    require(abs(peaks[0]-model['late_max'])<1.e-10 and
            max(peaks[1:])<level<peaks[0] and all(t<0 for t,_ in v[1:7]),'training replay')
    return dict(model=digest(model),method=m,threshold=level,training=peaks,target=target,
                **estimate(peaks))


def before(root,m,tmp):
    f=root/m
    require(not (f/'forecast.json').exists() and not (f/'training.json').exists() and
            not (f/(m+'-part0.json')).exists(),'prediction must precede release')
    report=training(root,m)
    if report['error']:return
    q=learn(tmp,m,report)
    write(f/'forecast.json',dict(saved=time.time(),estimate=q))


def evaluate(folder,m,tmp,prospective):
    f=folder/m
    report=read(f/'training.json')
    if report['error']:
        require(not (f/'forecast.json').exists(),'forecast without model')
        return dict(error=report['error'])
    q=learn(tmp,m,report)
    if prospective:
        frozen=read(f/'forecast.json')
        require(frozen['estimate']==q and frozen['saved']<=report['released'],'prospective estimate')
    r=read(f/'result.json')
    require(r['complete'] and r['cold_equal'] and r['admission']==digest(report['proof']),'admission')
    records=r['classified']
    request=json.loads(report['model'])['request']
    level=q['threshold']
    raw=replay(tmp,request,None,level,records,m)
    rows=[]
    for i,x in enumerate(inputs(q['target'],OPPOSITE)):
        j,=[k for k,z in enumerate(records) if z['ticks']==x['ticks']]
        t,peak=raw[j]
        actual=records[j]
        require(t==(actual['spikes'] or [-1])[0] and (t>=0 or abs(peak-actual['peak'])<1.e-10),
                'recorded first crossing')
        a,b=q['additive'][i],q['corrected'][i]
        improvement=abs(a-peak)-abs(b-peak)
        rows.append(dict(input=x['ticks'],peak=peak,first=t,additive=a,corrected=b,
                         better=0 if abs(improvement)<1.e-12 else (1 if improvement>0 else -1),
                         mistakes=[(u>=level)!=(t>=0) for u in (a,b)]))
    return dict(prospective=prospective,prediction=q,rows=rows)


def prior(base,tmp):
    return {k+'/'+m:evaluate(base/k,m,tmp,False) for k,m in
            [('C16','A-S'),('C21R','D-early'),('C32','D-policy'),('C32','A-policy')]}


if __name__=='__main__':
    print(json.dumps(prior(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
