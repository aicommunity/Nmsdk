"""Independent scalar recurrence for integrated channels and negative controls."""
from channel_timing import base,sha,cases,additional
from channel_study import source,path,sdk,write,read
import csv,math

def load(mode,case):
    p=base/'runs'/mode/'1'/case
    with (p/'timing.tsv').open() as f:return list(csv.DictReader(f,delimiter='\t'))

def oracle(case,kind):
    rise=.001
    decay=.005
    for cycle,hz in enumerate([2000,2000,20000,8000,2000]):
        x=y=0.
        v=-1.
        length=hz//1000
        for t in range(hz//200+1):
            if case=='change':
                if t==2:rise=.001 if cycle%2 else .002
                if t==length+1:decay=.005 if cycle%2 else .003
            u=int(0<t<=length)
            w=int(2*length<t<=3*length)
            x+=(u-x)/(hz*(rise if u else decay))
            y+=(w-y)/(hz*(rise if w else decay))
            def current(state,level):
                if case!='inhibition' or kind=='C':return state/2e7
                gate=1-2*state
                if gate<0:gate=.05 if level else 0.
                return 8*state*gate/2e7
            g=current(x,u)
            if case!='ports':g+=current(y,w)
            if case in ('average','mixedavg'):g/=2.
            tau=1e-9/(g+1e-7)
            drive=-1. if t>1 else 0.
            if t:v+=(drive-v*(1+1e7*g))/(hz*tau)
            a,b=(0.,0.) if case=='ports' else (y,0.) if case.startswith('mixed') else (x,y)
            exp=dict(cycle=cycle,hz=hz,tick=t,ready=1,rise_s=rise,decay_s=decay,
                     rise_ticks=rise*hz,decay_ticks=decay*hz,count=0 if not t else 1 if case=='ports' else 2,
                     drive=drive,state1=a,state2=b,potential=v,reported_S=g,tau_s=tau)
            if case=='ports':exp['port_sum']=x/2e7
            elif not case.startswith('mixed'):exp.update(input1=u,input2=w)
            yield exp

def analyze():
    logs=[];results=[];limits=[];controls=[]
    for mode in ('Current','Source','Reset','Parallel','Final'):
        for case in cases+(additional if mode=='Final' else []):
            left=base/'runs'/mode/'1'/case
            right=base/'runs'/mode/'2'/case
            buf=(left/'timing.tsv').read_bytes()
            assert buf==(right/'timing.tsv').read_bytes()
            exe=(left/'program.sha256').read_text()
            assert exe==(right/'program.sha256').read_text()
            rows=load(mode,case)
            logs.append([mode,case,len(rows),exe,sha(buf)])
            if case=='limits':
                assert len(rows)==32
                for r in rows:
                    limits.append([mode,*r.values()])
                    if mode=='Final':assert r['rejected']==r['unchanged']==r['ready']=='1'
                continue
            assert len(rows)==350
            if mode=='Final' and case in ('constant','change','average','inhibition','mixed','mixedavg','legacy'):
                other,scenario={'mixed':('Final','constant'),'mixedavg':('Final','average'),
                                'legacy':('Current','constant')}.get(case,('Parallel',case))
                keys='potential count drive'.split()
                if not case.startswith('mixed'):keys+=['state1','state2']
                if case.startswith('mixed'):keys+=['reported_S','tau_s']
                pairs=[(l,r) for l,r in zip(rows,load(other,scenario),strict=True)
                       if case!='legacy' or l['cycle']=='0']
                for key in keys:
                    error=max(abs(float(l[key])-float(r[key])) for l,r in pairs)
                    controls.append([case,other,scenario,key,len(pairs),error])
                    assert error<1e-21 if key.endswith('_S') else error<1e-14,(case,key,error)
            if case=='legacy':continue
            for kind in ['P','C']:
                observed=[r for r in rows if r['type']==kind]
                for cycle in range(5):
                    pairs=[(r,s) for r,s in zip(observed,oracle(case,kind),strict=True) if s['cycle']==cycle]
                    fail=[]
                    maxerr={}
                    for row,ref in pairs:
                        for k,v in ref.items():
                            error=abs(float(row[k])-v)
                            assert math.isfinite(error)
                            maxerr[k]=max(maxerr.get(k,0.),error)
                            if error>dict(reported_S=1e-21,port_sum=1e-21,tau_s=1e-15).get(k,1e-13):
                                fail.append((ref['tick'],k))
                    numerical=[f for f in fail if f[1] not in ('reported_S','tau_s')]
                    results.append([mode,case,kind,cycle,pairs[0][1]['hz'],len(pairs),*(numerical or [('-','-')])[0],
                                    len(numerical),len(fail),*[maxerr[k] for k in ('state1','state2','potential','reported_S','tau_s')]])
                    if mode=='Final':assert not fail,(case,kind,cycle,fail[:3],maxerr)
                    if mode=='Parallel' and case!='ports':assert not numerical,(case,kind,cycle,numerical[:3])
    write('Channels-Repeat','mode case rows exe_sha256 both_tsv_sha256',logs)
    write('Channels-Limits','mode type property value rejected unchanged ready',limits)
    write('Channels-Control','case source compared property rows max_abs',controls)
    write('Channels-Steps','mode case type cycle hz rows first_tick first_field differences with_observations state1 state2 potential_au G_S tau_s',results)
    versions=[r for r in read('Channels-Sources') if r['mode']!='Final']
    write('Channels-Sources','mode base file_sha256',[[*r.values()] for r in versions]+[
        ['Final',source,sha((sdk/path).read_bytes().replace(b'\r\n',b'\n'))]])
    print(len(logs),sum(r[2] for r in logs),len(results),len(controls))
if __name__=='__main__':analyze()
