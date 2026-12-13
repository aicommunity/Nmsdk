"""N01 v0.1. Independent nonlinear channel, exact synapse half steps and fractional switching."""
from campaign import read,root,table,Path,np,sys,csv,setp,json
from matlab_results import Run,events,compare
import n01,midpoint,inertia,n02_frequency as freq
from pacemaker_results import relay_events

out=root/'Results/N01-Nonlinear'
protocol=root/'Experiments/N01-Nonlinear.json'
def design():
    spec=json.loads(n01.spec.read_text())
    spec.update(method='PulseLib NPulseChannelV01Midpoint, NPulseSynapseMidpoint, NPulseLTZoneMidpoint and NPulseRestSource. NArticleNeuron RK4. MATLAB A original solver. No shift of response times.',
        measurement='Actual rising input edge. Fractional relay onsets, event count, inverse mean interval. Thresholds for timing: counts equal, first 0.25 ms, frequency 1%. Filter is evaluated separately in the original dimensionless range.',
        signals='Time, input, event offsets, levels, filters, ionic outputs and conductance. Native conductance at midpoint. Reference concentration and conductance at interval end.')
    for b in spec['batches']:
        b['kind']='v01'
        b['clock']='Map the gate length in ticks to integer microseconds of Rdk clock. End is exclusive. No change of frequency, integration step or pulse width.'
        # Use the same input waveform on the two grids for the burst patterns.
        if b['matlab_index']!=5:b['hz']=[8000,32000]
    protocol.write_text(json.dumps(spec,indent=2)+'\n')

def prepare(d,b,hz,align=True):
    n01.prepare(d,b,hz)
    tree=read(d/'Model_00.xml')
    comp=tree.find('Model/Components')
    gate=b['cases'][0]['stimulus']['pattern_s']
    if align and gate and 1000000%hz:
        # The timer compares elapsed integer microseconds. The center of
        # the gap between ticks N-1 and N places the falling edge at N.
        setp(comp.find('PGenerator'),PatternDuration=(round(hz*gate)-.5)*(1000000//hz)*1e-6)
    midpoint.configure(tree,b,hz,4)
    for c in b['cases']:
        parts=comp.find('N'+c['id']+'/Components')
        for part in parts:
            if not part.tag.startswith(('Soma','Dendrite')):continue
            for kind in ['ExcChannel','InhChannel']:
                key='NPulseChannelV01Midpoint'
                setp(part,**{kind+'ClassName':key})
                ch=part.find('Components/'+kind)
                ch.set('Class',key)
                setp(ch,UpstreamSegment=part.tag in ('Dendrite1_3','Dendrite1_1','Soma1'))
    midpoint.store_pair(tree,d)

def traces(raw,b,hz,align=True):
    for c,(uid,data) in zip(b['cases'],inertia.traces(raw,b,hz)):
        assert c['id']==uid
        starts=np.flatnonzero(np.diff(data['input'],prepend=0)>0)
        stim=c['stimulus']
        n=1 if not stim['pattern_s'] else int(np.ceil(stim['pattern_s']*stim['frequency']))
        if not align and hz==32000 and b['group']=='PresynapticInhibition':n+=1
        expected=np.rint((stim['start']+np.arange(n)/stim['frequency'])*hz).astype(int)
        assert np.array_equal(starts,expected),(uid,hz,starts,expected)
        assert np.array_equal(np.flatnonzero(data['input']),np.concatenate([np.arange(i,i+hz//1000) for i in expected]))
        tags=['Dendrite1_'+str(q) for q in range(4,0,-1)]+['Soma'+str(i+1) for i in range(c['Ns'])]
        data.update(ref_filter_au=raw[uid+'.GeneratorTrace'][:,0],ref_level=raw[uid+'.Signal'][:,0],
            ref_channels=raw[uid+'.Channels'],channels=np.column_stack([
                raw['N'+uid+'.'+tag+'.'+kind+'Channel.Output'][:,0] for kind in ('Exc','Inh') for tag in tags]),
            g_mid=raw['N'+uid+'.'+tags[c['site']-1]+'.ExcSynapse1.Output'][:,0],
            ref_g_end=raw[uid+'.Conductance'][:,c['site']-1],ref_rho=raw[uid+'.Transmitter'][:,0])
        assert data['channels'].shape==data['ref_channels'].shape
        assert data['g_mid'].max()>0 and data['ref_g_end'].max()>0
        a,r=relay_events(data,hz)
        print(hz,uid,len(a),len(r),a[:1],r[:1],flush=True)
        yield uid,data

def summarize(base,mode='A'):
    records=[];steps=[];filters=[];controls=[]
    with (out/'Repeat.csv').open(encoding='utf-8-sig') as f:repeat=list(csv.DictReader(f))
    for b in json.loads(protocol.read_text())['batches']:
        model=Run(base/f"{b['matlab_index']:03d}",mode,0)
        tx,amplitude=model.read('Two-output Pulse Generator')
        onset=events(tx,amplitude,50.)
        for c in b['cases']:
            uid=c['id']
            mat=events(*model.read(c['matlab_cell'],c['matlab_port']),50.)-onset[0]
            for hz in b['hz']:
                key=f"{b['group']}-{uid}-{hz}"
                with np.load(out/(key+'.npz')) as d:
                    checks=[x['numeric_sha256'] for x in repeat if x['group']==b['group'] and x['cell']==uid and int(x['Hz'])==hz]
                    assert checks==[inertia.checksum(d)]*2
                    t=d['end_s']
                    start=events(t,d['input'])-1/hz
                    assert abs(start[0]-onset[0])<=1.01/hz
                    assert np.count_nonzero(d['input'])==len(start)*hz//1000
                    assert len(start)==len(onset) and np.allclose(start-start[0],onset-onset[0],rtol=0.,atol=1.e-10),(start,onset)
                    a,r=relay_events(d,hz)
                    for impl,v,col in [('PulseLib',a,'filter_au'),('NArticleNeuron',r,'ref_filter_au')]:
                        row=compare(model.key,b['group'],uid,onset[0],hz,impl,mat,v-start[0])
                        passed=row[6]==row[7] and abs(row[10])<=.25 and abs(row[13])<=1.
                        records.append(row+[passed])
                        if b['matlab_index']==5:
                            u,w=model.read(c['matlab_cell'],3)
                            err=d[col]-np.interp(t-start[0],u-onset[0],w)
                            filters.append([b['group'],hz,impl,max(abs(err)),np.sqrt(np.mean(err**2))])
                    ref=root/'Results/Order/N01'/(key+'.csv.gz')
                    if ref.is_file():
                        old=np.genfromtxt(ref,delimiter=',',names=True)
                        assert np.array_equal(old['input'],d['input'])
                        for k1,k2 in [('reference_filter_au','ref_filter_au'),('event','ref_event'),
                                      ('offset_s','ref_offset_s'),('reference_body_au','ref_body_au')]:
                            assert np.array_equal(old[k1],d[k2]),(key,k1)
                        prev=events(t,old['native_level'])-start[0]
                        before=compare(model.key,b['group'],uid,onset[0],hz,'Euler',mat,prev)
                        after=records[-2]
                        controls.append([b['group'],uid,hz,len(mat),len(prev),len(a),before[10],after[10],before[13],after[13],after[-1]])
                    diff=d['filter_au']-d['ref_filter_au']
                    delta=np.abs(d['channels']-d['ref_channels'])
                    steps.append([b['group'],uid,hz,len(a),len(r),max(abs(a-r))*1000 if len(a)==len(r) else None,
                                  max(abs(diff)),np.sqrt(np.mean(diff**2)),delta.max(),np.unravel_index(delta.argmax(),delta.shape)[0]])
    for name,header,data in [('Comparison',freq.header+' timing_pass',records),
        ('Filter','group Hz implementation max_abs_au rms_au',filters),
        ('Control','group cell Hz matlab_count euler_count new_count euler_first_error_ms new_first_error_ms euler_frequency_error_pct new_frequency_error_pct timing_pass',controls),
        ('BetweenCpp','group cell Hz native_count reference_count max_event_difference_ms max_filter_au rms_filter_au max_ion_au ion_max_tick',steps)]:
        table('Results/N01-Nonlinear/'+name+('' if mode=='A' else '-Tight'),header,data)
    for hz in sorted({r[4] for r in records}):
        rows=[r for r in records if r[4]==hz]
        print(hz,len(rows),sum(r[-1] for r in rows),max(abs(r[10]) for r in rows),max(abs(r[13]) for r in rows))

def controlled(base):
    from matlab_results import digest,store,dest
    manifest=[];settings=[]
    for mid in ['003','004','005']:
        f=Run(base/'n01tol'/mid,'A_tol',0)
        old=Run(base/'baseline1'/mid,'A',0)
        assert f.ports==old.ports and f.model==old.model
        sig=f.verify()
        assert all(r[-1] for r in sig)
        assert [r[1] for r in sig]==[r[1] for r in old.verify()]
        manifest.extend(sig)
        for _,key,*_ in sig:
            path=f.folders[0]/(key+'.csv')
            data=np.loadtxt(path,delimiter=',',ndmin=2)
            assert np.isfinite(data).all() and np.all(np.diff(data[:,0])>=0)
            store(path,dest/'Signals'/f.key/(path.name+'.gz'))
        for rep,d in enumerate(f.folders):
            assert digest(d/'masks.csv')==digest(old.folders[rep]/'masks.csv')
            def params(p):
                with (p/'settings.csv').open(encoding='utf-8-sig') as file:
                    row,=list(csv.DictReader(file))
                return row
            s=params(d);prev=params(old.folders[rep])
            assert all(s[k]==prev[k] for k in s if k not in ('Mode','RelTol'))
            assert s['Mode']=='A_tol' and float(s['RelTol'])==1e-7 and float(prev['RelTol'])==1e-3
            info=json.loads(s['Metadata'])
            assert info['Solver']=='ode45' and info['Type']=='Variable-Step'
            settings.append([f.key,f.model,rep+1,s['Version'],info['Solver'],info['MaxStepSize'],prev['RelTol'],s['RelTol'],digest(d/'masks.csv'),len(sig)])
    assert len(manifest)==17
    table('MATLAB/Direct/N01-Repeat','series signal bytes first_sha256 second_sha256 identical',manifest)
    table('MATLAB/Direct/N01-Solver','series file repeat version solver max_step_s original_rel_tol control_rel_tol matching_mask_sha256 signals',settings)
    summarize(base/'n01tol','A_tol')

def input_control():
    folder=out/'Input-Control'
    rows=[]
    with (folder/'Repeat.csv').open(encoding='utf-8-sig') as file:repeats=list(csv.DictReader(file))
    # Other cases use the same time series, including the two 2.5 Hz pulses
    # inside the longer 0.6 s window. Only save the differing arrays twice.
    for p in sorted(out.glob('*.npz')):
        group,uid,h=p.stem.split('-')
        separate=(folder/p.name).exists()
        with np.load(p) as x,np.load(folder/p.name if separate else p) as y:
            checks=[r['numeric_sha256'] for r in repeats if (r['group'],r['cell'],r['Hz'])==(group,uid,h)]
            assert checks==[inertia.checksum(y)]*2
            if group!='PresynapticInhibition' or h!='32000':
                assert checks[0]==inertia.checksum(x)
                continue
            assert separate
            assert np.array_equal(np.flatnonzero(y['input']-x['input']),np.arange(17280,17312))
            for impl,a,b in zip(['PulseLib','NArticleNeuron'],relay_events(y,int(h)),relay_events(x,int(h))):
                assert len(a)==len(b)
                rows.append([uid,impl,len(a),len(b),(a[0]-b[0])*1000,max(abs(a-b))*1000])
    assert len(rows)==8
    table('Results/N01-Nonlinear/Input-Control/Effect','cell implementation raw_count aligned_count first_shift_ms max_shift_ms',rows)

if __name__=='__main__':
    if sys.argv[1]=='design':design()
    elif sys.argv[1]=='raw':
        inertia.run(Path(sys.argv[2]).resolve(),protocol,out/'Input-Control',
                    lambda *a:prepare(*a,align=False),lambda *a:traces(*a,align=False))
    elif sys.argv[1]=='input':input_control()
    elif sys.argv[1]=='report':summarize(Path(sys.argv[2]))
    elif sys.argv[1]=='tight':controlled(Path(sys.argv[2]))
    else:inertia.run(Path(sys.argv[1]).resolve(),protocol,out,prepare,traces)
