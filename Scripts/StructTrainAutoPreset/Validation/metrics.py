"""Read the independent traces. All times in s except columns labelled ms or us."""
from pathlib import Path
import math, json, statistics, csv
from run_matrix import work
from configs import keys

def rows(file):
    if file.exists():
        with file.open() as stream:
            return [list(map(float,r)) for r in csv.reader(stream)]
    return []

def graphs(p):
    data={}
    for state,*values in rows(p/'graph.csv'):
        data.setdefault(int(state),[]).append(values)
    return data

def shape(g):
    tips=[r for r in g if r[1]==r[2]]
    return {k:[int(r[i]) for r in tips] for k,i in [('D',2),('S',3)]}

def physical(g):
    return [r[:4]+r[5:] for r in g]

def identical(g,h):
    return len(g)==len(h) and all(len(a)==len(b) and all(math.isclose(x,y,rel_tol=1e-12,abs_tol=1e-30) for x,y in zip(a,b)) for a,b in zip(g,h))

def rms(a):return math.sqrt(statistics.mean(v*v for v in a))

def trace(p):
    result=[]
    for n,t,*v in rows(p/'iterations.csv'):
        d,s,tp,amp,ref,ds,ss=[v[j::7] for j in range(7)]
        result.append(dict(iteration=int(n),time=t,D=list(map(int,d)),S=list(map(int,s)),peakTimes=tp,
                           amp=amp,target=ref,dStatus=ds,sStatus=ss,dt_ms=max(abs(x-tp[-1]) for x in tp)*1000,
                           diff=max(abs(a-b) for a,b in zip(amp[:4],ref[:4]))))
    return result

def peaks(p):
    wave=rows(p/'wave.csv')
    result={}
    for phase in (1,2):
        data=[r for r in wave if r[0]==phase]
        assert len(data)==1333 and all(math.isfinite(x) for r in data for x in r),p
        samples=list(zip(*data))
        times=[]; amps=[]
        for a in samples[4:10]:
            value,tick=max(zip(a,samples[1]))
            times.append(tick/2000)
            amps.append(value)
        starts=[next((i/2000 for i,x in zip(samples[1],a) if x>0),None) for a in samples[10:]]
        assert len(starts)==5 and all(x is not None for x in starts),(p,starts)
        spikes=[r[1]/2000 for j,r in enumerate(data) if r[3]>0 and (not j or data[j-1][3]<=0)]
        result[phase]=dict(t=times[1:],a=amps[1:],sum=amps[0],sum_t=times[0],spikes=spikes,inputs=starts)
    return result

def metrics(p,unit):
    r=json.loads((p/'result.json').read_text())
    events=[x.split(',') for x in r['events']]
    start,stop=events[:2]
    graph=graphs(p)
    before,after=graph[0],graph[1]
    assert len(before)>=5 and len(after)>=5
    its=trace(p)
    ok=stop[0]=='stop'
    assert int(start[2])==(r['mode']!='B') and int(start[3])==(r['mode']!='A') and start[6]=='0' and float(start[8])==2000,(p,start)
    assert (r['mode']=='B')==(not its)
    rec=rows(p/'recommend.csv')
    applied='off' if r['mode']=='A' else ('none' if not rec else 'full' if all(x[15] for x in rec) else 'partial')
    r.update(state='complete' if ok else 'limit',preset=applied,builds=int(start[4]),preset_us=float(start[5]) if r['mode']!='A' else 0,
             train_s=round(float(stop[1])-float(start[1]),9),iterations=len(its),initial=shape(before),final=shape(after))
    # Also count the updates of the unfinished iteration on a censored run.
    seq=[r['initial']]+its+[r['final']]
    for field in 'DS':
        changes=[sum(abs(l[field][j]-h[field][j]) for l,h in zip(seq,seq[1:])) for j in range(5)]
        r['changes'+field]=changes
        r['edits'+field]=sum(changes)
    if r['mode']=='B':assert before==after
    if not ok:return r
    assert after==graph[2] and events[-1][2]==start[4]
    assert [float(x[3]) for x in events if x[0]=='window']==[100,0.0115]
    assert float(stop[2])==0.0115,(p,stop)
    resp=peaks(p)
    a=resp[1]['a']; t=resp[1]['t']
    refs=[x[4] for x in after if x[1]==1]
    assert len(refs)==5
    dt=[1000*(x-t[-1]) for x in t[:-1]]
    r.update(check_s=round(float(events[-1][1])-float(events[-2][2]),9),
             neutral=resp[1],working=resp[2],target=refs,dt=dt,max_ms=max(map(abs,dt)),rms_ms=rms(dt),
             span_ms=1000*(max(t)-min(t)),spike=int(bool(resp[2]['spikes'])))
    # The latest zero of a nonpositive trace can precede the generator pulse.
    # Preserve the formal maximum, but do not label it a response latency.
    r['no_peak']=[j+1 for j in range(5) if a[j]<=0 or t[j]<resp[1]['inputs'][j]]
    if r['no_peak']:
        r['formal_peak']={k:r[k] for k in ('dt','max_ms','rms_ms','span_ms')}
        for k in ('max_ms','rms_ms','span_ms'): r[k]=None
        r['dt']=[None if j+1 in r['no_peak'] or 5 in r['no_peak'] else v for j,v in enumerate(dt)]
    r['total_s']=r['train_s']+r['check_s']
    tau=rows(p/'channels.csv')
    r['tau_s']=[]
    for i in range(1,6):
        vals=[x[2] for x in tau if x[1]==i]
        assert len(vals)==1333
        r['tau_s'].append([min(vals),max(vals)])
    for tag,ref in [('own',refs),('unit',[unit]*5),('cal',[a[4]]*5)]:
        dif=[x-y for x,y in zip(a[:4],ref[:4])]
        rel=[x/y if y else None for x,y in zip(dif,ref)]
        r[tag]=dict(diff=dif,relative=rel,maximum=max(map(abs,dif)),rms=rms(dif),
                    relmax=max(map(abs,rel)) if None not in rel else None,relrms=rms(rel) if None not in rel else None)
    return r

def verify(label,key):
    base=work/label
    b,c=[graphs(base/f'{key}-{m}-1')[0] for m in 'BC']
    assert identical(b,c),(label,key,'BC')
    for m in 'ABC':
        p=base/f'{key}-{m}-1'
        native=json.loads((base/(p.name+'-stock')/'result.json').read_text())
        g=graphs(p)
        assert identical(native['graph'],g[1]),(p,'native mismatch',shape(native['graph']),shape(g[1]))
        assert (native['need']=='0')==(2 in g)
        print(label,key,m,'verified',shape(g[1]))
