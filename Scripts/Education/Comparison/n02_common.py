"""FF50 whole-group control at the same solver settings for all four cells."""
from n02_body import grid, dest, setup, keys
from inertia import run, traces, checksum
from campaign import root, table, np, json, csv, Path, sys
from itertools import combinations

target=dest/'Common'
hz=256000
name='FF50'

def design():
    s=json.loads((grid/'Grid.json').read_text())
    b,=[x for x in s['batches'] if x['group']==name]
    b.update(hz=[hz])
    s.update(batches=[b],method='PulseLib S4 with exponential generator integration for linear drive, NArticleNeuron RK4. MATLAB ode45 RelTol 1e-9, controls 1e-7 and 1e-11.',
             signals='Stimulus, both output onsets, relay levels, soma channels, reference soma potential and both generator filters.',
             measurement='All spikes and mean soma potential at MATLAB output times. Pairwise limits 0.25 ms, 1%, 0.0005 dimensionless.')
    return s

def observe(raw,b,rate):
    for c,(uid,data) in zip(b['cases'],traces(raw,b,rate),strict=True):
        assert c['id']==uid
        data['channels']=np.column_stack([raw[k+'.Output'][:,0] for k in keys(c)])
        data['ref_filter']=raw[uid+'.GeneratorTrace'][:,0]
        if uid=='L2P4':
            file=f'{name}-{uid}-{rate}.npz'
            for folder in [root/'Model-History/Timing',dest/'Fine']:
                with np.load(folder/file) as prior:
                    for k in prior:assert np.array_equal(data[k],prior[k]),k
        yield uid,data

def collect(work):
    target.mkdir(exist_ok=True)
    spec=target/'Grid.json'
    spec.write_text(json.dumps(design(),indent=2)+'\n',encoding='utf8')
    run(work,spec,target,setup,observe)

def compare():
    with (target/'Repeat.csv').open(encoding='utf-8-sig') as f:
        logs=list(csv.DictReader(f))
    assert json.loads((target/'Grid.json').read_text())==design()
    pairs=[];summary=[];event_rows=[]
    for c in design()['batches'][0]['cases']:
        uid=c['id']
        with np.load(target/f'{name}-{uid}-{hz}.npz') as raw:
            x=dict(raw)
        log=[r for r in logs if r['cell']==uid]
        assert [r['trial'] for r in log]==['1','2']
        assert all(r['numeric_sha256']==checksum(x) and int(r['Hz'])==hz for r in log)
        assert np.array_equal(x['input'],(np.arange(hz)%(hz//50)<hz//1000))
        end=x['end_s']
        assert np.array_equal(end,np.arange(1,hz+1)/hz)
        p=x['channels'].sum(axis=1)/c['Ns']
        a=x['ref_body_au']
        def onsets(mask,offset):
            return 1000*(end[mask]-1/hz+offset[mask])
        pe=onsets(x['on_s']>=0,x['on_s'])
        ae=onsets(x['ref_event']>0,x['ref_offset_s'])
        for e in [7,9,11]:
            path=dest/f'{name}-{uid}-Simulink.npz' if e==7 else dest/'Tolerance'/f'{name}-{uid}-e{e}.npz'
            with np.load(path) as raw:
                t=raw['time_s']
                m=raw['potential_sum']/c['Ns']
                me=t[np.diff(raw['output'],prepend=0)>.5]*1000
            assert t[0]==0 and t[-1]==1 and np.all(np.diff(t)>=0)
            assert len(me)==len(pe)==len(ae)>1
            spikes=dict(MATLAB=me,PulseLib=pe,Article=ae)
            assert all(np.all(np.diff(v)>0) for v in spikes.values())
            for i,ev in enumerate(zip(me,pe,ae),1):
                event_rows.append([uid,e,i,*ev,max(ev)-min(ev)])
            edge=max(np.ptp(np.stack([me,pe,ae]),axis=0))
            f=[1000*(len(v)-1)/(v[-1]-v[0]) for v in spikes.values()]
            spread=100*(max(f)/min(f)-1)
            def sample(v):return np.interp(t,np.r_[0,end],np.r_[0,v])
            common=dict(MATLAB=m,PulseLib=sample(p),Article=sample(a))
            maximum=[]
            for left,right in combinations(common,2):
                diff=np.abs(common[left]-common[right])
                assert np.isfinite(diff).all()
                maximum.append(diff.max())
                pairs.append([uid,e,left,right,len(t),diff.max(),np.sqrt(np.mean(diff**2)),1000*t[diff.argmax()],
                              np.sum(diff>.0005),max(abs(spikes[left]-spikes[right]))])
            cpp=max(abs(p-a))
            ok=max(*maximum,cpp)<=.0005 and edge<=.25 and spread<=1
            summary.append([uid,e,hz,len(me),edge,spread,*maximum,cpp,max(abs(x['filter_au']-x['ref_filter'])),ok])
            print(uid,e,edge,max(maximum),cpp,ok)
    folder=target.relative_to(root).as_posix()
    table(folder+'/Pairs','cell e left right samples maximum_au rms_au worst_ms outside max_edge_ms',pairs)
    table(folder+'/Events','cell e number MATLAB_ms PulseLib_ms Article_ms spread_ms',event_rows)
    table(folder+'/Comparison','cell e Hz count max_edge_ms frequency_pct MP MA PA cpp_all_ticks filter_all_ticks pass',summary)

def phase():
    rows=[]
    for rate in (64000,128000,256000):
        file=f'FF50-L2P4-{rate}.npz'
        folder=grid if rate==64000 else root/'Model-History/Timing'
        obs=dest if rate==64000 else dest/'Fine'
        with np.load(folder/file) as raw,np.load(obs/file) as extra:
            t=raw['end_s']*1000
            d=abs(extra['channels'].sum(axis=1)/2-raw['ref_body_au'])
            def times(mask,offset):
                return t[mask]+1000*(offset[mask]-1/rate)
            p=times(raw['on_s']>=0,raw['on_s'])
            a=times(raw['ref_event']>0,raw['ref_offset_s'])
        assert len(p)==len(a)==99
        i=np.argmax(abs(p-a))
        j=np.argmax(d)
        bad=np.flatnonzero(d>.0005)
        rows.append([rate,i+1,p[i],a[i],abs(p[i]-a[i]),t[j],d[j],
                     t[bad[0]] if len(bad) else None,len(bad)])
    table(target.relative_to(root).as_posix()+'/L2P4',
          'Hz worst_event PulseLib_ms Article_ms gap_ms worst_tick_ms maximum_au first_outside_ms outside',rows)

if __name__=='__main__':
    if len(sys.argv)>1:collect(Path(sys.argv[1]).resolve())
    compare()
    phase()
