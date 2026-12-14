"""Validate afferent levels, paired exports, XML controls and matched event trains."""
from neu12_replay import *
from multistate_results import rows

def record(name,headers,data):
    table('Results/NEU12/'+name,headers,data)

def regression():
    tests=[]
    keys=('source','position','membrane_average','channel_average')
    def read_case(suffix):
        records=rows(dest/('Startup'+suffix+'.csv'))
        values={tuple(r[k] for k in keys):r for r in records}
        assert len(values)==len(records)==16
        return values
    before=read_case('MissingBefore')
    after=read_case('MissingAfter')
    baseline=read_case('PresentBefore')
    check=read_case('PresentAfter')
    for key,ref in baseline.items():
        assert ref['sha256']==check[key]['sha256']==after[key]['sha256']
        changed=ref['sha256']!=before[key]['sha256']
        assert changed==(key[-1]=='0')
        tests.append([*key,ref['first_au'],before[key]['first_au'],after[key]['first_au'],changed,True])
    record('Regression','source position membrane_average channel_average expected_au old_au corrected_au old_differs identical_80_ticks',tests)

def run(base):
    regression()
    measured={};signals=[];summary=[];checks=[];comparison=[];events=[]
    for group in ('aff1','aff2'):
        folder=base/group/'015'
        mapping=rows(folder/'ports.csv')
        ports={(r['block'].split('/')[-1],int(r['port'])):r['key']+'.csv' for r in mapping}
        for a in sorted(folder.glob('Aff_*_0_1')):
            mode=a.name[:-4]
            level=int(mode.split('_')[1])/1000
            b=folder/(mode+'_0_2')
            settings,=rows(a/'settings.csv')
            again,=rows(b/'settings.csv')
            assert dict(again,Repeat='1')==settings and again['Repeat']=='2' and settings['Solver']=='ode45'
            step=json.loads(settings['Metadata'])['MaxStepSize']
            assert step==(.001 if group=='aff1' else .001/32) and float(settings['RelTol'])==1e-9
            assert rows(a/'masks.csv')==rows(b/'masks.csv') and rows(a/'treatment.csv')==rows(b/'treatment.csv')
            assert {p.name for p in a.glob('b*p*.csv')}==set(ports.values())=={p.name for p in b.glob('b*p*.csv')}
            for (name,port),file in ports.items():
                key=hashlib.sha256((a/file).read_bytes()).hexdigest()
                assert hashlib.sha256((b/file).read_bytes()).hexdigest()==key
                signals.append([group,mode,name,port,file,key])
            def signal(name,port):
                return np.loadtxt(a/ports[name,port],delimiter=',').T
            t,v=signal('ErrorSignal',1)
            assert t[-1]==3.2 and set(v)=={0.,level}
            if level:assert np.allclose(t[1:][np.diff(v)!=0],[.2,1.2],rtol=0,atol=1e-10)
            for cell in ['Afferent1','MS_Linked','Simple Cell MembraneCap','Simple Cell MembraneCap[2]']:
                t,x=signal(cell,1)
                tv,v=signal(cell,3)
                assert np.array_equal(t,tv) and set(x)<={0.,1.} and not x[0]
                e=t[1:][np.diff(x)>.5]
                z=t[1:][np.diff(x)<-.5]
                assert len(e)-len(z)==int(x[-1])
                assert (len(e)>0)==(level>0)
                for i,on in enumerate(e):
                    events.append([mode,cell,i+1,on,z[i] if i<len(z) else None])
                duty=np.dot(np.diff(np.maximum(t,2.2)),x[:-1])
                tail=e[e>=2.2]
                widths=(z-e[:len(z)])[e[:len(z)]>=2.2]
                summary.append([mode,step,level,cell,len(e),sum(e>1.2),e[0] if len(e) else None,e[-1] if len(e) else None,
                    max(v),v[-1],len(tail),1/np.mean(np.diff(tail)) if len(tail)>1 else None,
                    1000*np.mean(widths) if len(widths) else None,duty])
                measured[mode,cell]=(e,t,v)
                if group=='aff2':
                    ec,tc,vc=measured[mode.replace('fine','tol'),cell]
                    assert len(ec)==len(e)
                    checks.append([level,cell,len(e),max(abs(ec-e))*1000,max(abs(np.interp(tc,t,v)-vc))])
    assert len(signals)==105 and len(summary)==28 and len(checks)==12
    record('Signals','folder mode cell port file sha256_both',signals)
    record('Measurements','mode max_step_s level cell count after_release first_s last_s peak_au final_au tail_count tail_hz tail_width_ms tail_duty',summary)
    record('Convergence','level cell count worst_time_ms max_au_at_coarse_samples',checks)
    record('Events','mode cell event onset_s end_s',events)
    for batch in json.loads(plan.read_text())['batches']:
        mode=batch['mode']
        ref,t,v=measured[mode,'MS_Linked']
        for hz in batch['hz']:
            for phase,d in [('before',dest),('corrected',dest/'Corrected')]:
                group=batch['group']
                reports=[r for r in rows(d/'Repeat.csv') if r['group']==group and int(r['Hz'])==hz]
                with np.load(d/f'{group}-Multi-{hz}.npz') as raw:
                    assert [r['numeric_sha256'] for r in reports]==[inertia.checksum(raw)]*2
                    edges=np.flatnonzero(np.diff(raw['input'],prepend=0))/hz
                    target=np.array(batch['fronts_s'])
                    assert len(edges)==len(target) and max(abs(edges-target))<=.5/hz
                    start=edges[0]
                    grid=raw['end_s']
                    if phase=='before':
                        previous_input=raw['input'];previous_ref=raw['ref_channels']
                    else:
                        assert np.array_equal(previous_input,raw['input']) and np.array_equal(previous_ref,raw['ref_channels'])
                    for method,e,pre in zip(['PulseLib','NArticleNeuron'],relay_events(raw,hz),['','ref_']):
                        y=raw[pre+'distal_au']
                        delta=np.interp(t-target[0],np.r_[0,grid]-start,np.r_[0,y])-v
                        first=1000*((e[0]-start)-(ref[0]-target[0]))
                        freq=100*(np.mean(np.diff(ref))/np.mean(np.diff(e))-1)
                        peak=max(y)-max(v)
                        passed=len(e)==len(ref) and abs(first)<=.25 and abs(freq)<=1 and abs(peak)<=.0005
                        comparison.append([mode,hz,phase,method,max(abs(edges-target))*1000,1000*np.diff(edges-target)[::2].sum(),
                            len(ref),len(e),first,freq,peak,max(abs(delta)),np.sqrt(np.mean(delta**2)),y[-1],passed])
    record('Comparison','mode Hz phase method input_max_ms input_width_sum_delta_ms sim_count count first_ms frequency_pct peak_delta_au max_au rms_au final_au passed',comparison)
    print(len(comparison),'checks',len(signals),'signal pairs')
if __name__=='__main__':run(Path(sys.argv[1]))
