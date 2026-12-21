"""D443/A370. A single contact subdivision and one fixed correction on known inputs."""
import json
from pathlib import Path
import sys
from .compare_placement import run
from .packet_family_study import require,read,sha
from .common_temporal_allocation import training_controls


def training(job):
    require(not job['inputs'] and not job['model'] and job['train'] and
            len(job['calibration'])==16,'training only')
    t=job['target']
    return [t,*[q.ticks for q in training_controls(t)]]


def eight(base,tmp,ref):
    row=read(base/'D441/summary.json')['tasks']['C33']
    f=base/'C33/D-S/D-S-train.json'
    require(row['job']==sha(f) and ref['D']['C33']['fractional']['gap']>8e-10,'transfer')
    job=read(f)
    panel=training(job)
    z=row['D']
    _,_,s,e=z['geometry']
    u,v=[int(2*x+.5) for x in z['estimate']]
    def peaks(rows,level=.99):
        records=run(tmp/'eight_contacts',[[s,e,u,v,level],*rows])
        return [line.split() for line in records]
    actual=peaks(panel)
    grouped=run(tmp/'share_pair',[[s,e,u/2,v/2],*panel])
    for a,b in zip(actual,grouped,strict=True):
        require(a[0]==b.split()[0] and abs(float(a[1])-float(b.split()[1]))<1e-10,'contact sum')
    high=float(actual[0][1])
    lows=[float(actual[0][2]),*[float(a[1]) for a in actual[1:]]]
    low=max(lows)
    q=dict(tip=u,middle=v,end=e,site=s,high=high,low=low,gap=high-low,limiter=lows.index(low))
    if high-low<=8.e-10:return q
    values=peaks(job['calibration'])
    low=max(low,max(float(a[1]) for a in values))
    q['calibrated_gap']=high-low
    if high-low>8.e-10:
        level=low+(high-low)/2
        q.update(threshold=level,first=int(peaks(panel[:1],level)[0][3]))
        require(q['first']>=520,'first crossing')
    return q


def correction(target,other):
    dx,dy,dz=[b-a for a,b in zip(target[1:],other[1:])]
    if dz:
        if not dx and dy==dz and abs(dy)==1:return [0,0,dy,0]
        return [0]*4
    if dx==dy and abs(dx)==1:return [0,dx,dy,0]
    sign=lambda x:(x>0)-(x<0)
    return [0,sign(dx),0,0] if abs(dx)>=abs(dy) else [0,0,sign(dy),0]


def fit(tmp,c,job):
    rows=training(job)
    def score(links,rows):
        data=[z.split() for z in run(tmp/'replay_c18_axon',[[*links,*c,.99],*rows])]
        return [float(z[1]) for z in data],[list(map(int,z[2:6])) for z in data]
    _,first=score([40]*4,rows[:1])
    t=first[0]
    d=[40+t[-1]-v for v in t]
    peaks,starts=score(d,rows)
    g=peaks[0]-max(peaks[1:])
    i=peaks.index(max(peaks[1:]),1)
    q=dict(initial=d,starts=t,initial_gap=g,limiter=i,other=starts[i],links=d,training=g)
    if g<=8e-10 and starts[i]!=t and starts[i][0]==t[0]:
        step=correction(t,starts[i])
        if any(step):
            revised=[a+b for a,b in zip(d,step)]
            require(all(x>y for x,y in zip(revised,revised[1:])),'order')
            trial,_=score(revised,rows)
            q['trial']=trial[0]-max(trial[1:])
            if q['trial']>8e-10:
                peaks=trial
                q.update(links=revised,training=q['trial'])
    if q['training']>8e-10:
        cal,_=score(q['links'],job['calibration'])
        lower=max(peaks[1:]+cal)
        q['gap']=peaks[0]-lower
        if q['gap']>8e-10:q['threshold']=lower+q['gap']/2
    return q


def compare(base,tmp):
    f=base/'D442/summary.json'
    old=read(f)
    require(old['prior']==sha(base/'D441/summary.json'),'D441')
    out=dict(prior=sha(f),D=eight(base,tmp,old),A={})
    for k,path in [('C25','C25R/A-coupled'),('S25/S25-N','C16R2/S25-NR/A-coupled'),('C24','C24/A-route')]:
        prev=old['A']['rows'][k]
        src=base/k/'A-S/A-S-train.json'
        require(sha(src)==prev['job'],'A369')
        q={m:fit(tmp,prev[m]['constants'],read(src)) for m in ['nominal','transfer']}
        original=base/path/'training.json'
        model=json.loads(read(original)['model'])
        r=model['request']
        require(prev['nominal']['constants']==[r['gain'],r['turn_on']] and
                q['nominal']['links']==r['unit_links'] and
                abs(q['nominal']['threshold']-model['threshold'])<1e-10,'prior fit')
        q['source']=sha(original)
        out['A'][k]=q
    return out


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
