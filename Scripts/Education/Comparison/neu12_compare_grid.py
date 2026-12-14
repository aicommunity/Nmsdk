"""Separate changes due to edge rounding from engine differences on a common input."""
from neu12_results import *
def run(base):
    records=[];signals=[]
    for batch in json.loads(plan.read_text())['batches']:
        original=batch['mode']
        for hz in batch['hz']:
            mode='Grid_%03d_%d_tol'%(round(batch['input_level']*1000),hz)
            folder=base/mode/'015'
            a,b=[folder/f'{mode}_0_{n}' for n in (1,2)]
            ports=rows(folder/'ports.csv')
            files={r['key']+'.csv' for r in ports}
            assert files=={p.name for p in a.glob('b*p*.csv')}=={p.name for p in b.glob('b*p*.csv')}
            settings,=rows(a/'settings.csv')
            again,=rows(b/'settings.csv')
            assert dict(again,Repeat='1')==settings and again['Repeat']=='2' and settings['Solver']=='ode45'
            assert float(settings['RelTol'])==1e-9 and json.loads(settings['Metadata'])['MaxStepSize']==.001
            for name in ['masks','treatment']:assert rows(a/(name+'.csv'))==rows(b/(name+'.csv'))
            for r in ports:
                file=r['key']+'.csv'
                key=hashlib.sha256((a/file).read_bytes()).hexdigest()
                assert key==hashlib.sha256((b/file).read_bytes()).hexdigest()
                signals.append([mode,r['block'],r['port'],file,key])
            def signal(cell,port):
                r,=[r for r in ports if r['block'].endswith('/'+cell) and int(r['port'])==port]
                return np.loadtxt(a/(r['key']+'.csv'),delimiter=',').T
            t,u=signal('RecordedInput',1)
            x=t[1:][np.diff(u)!=0]
            assert set(u)=={0.,1.} and np.array_equal(np.rint(x*hz),schedule(batch,hz))
            assert max(abs(x-schedule(batch,hz)/hz))<1e-10
            t,relay=signal('MS_Linked',1)
            ref=t[1:][np.diff(relay)>.5]
            tv,v=signal('MS_Linked',3)
            assert np.array_equal(t,tv) and t[-1]==3.2
            with np.load(dest/'Corrected'/f"{batch['group']}-Multi-{hz}.npz") as data:
                assert np.array_equal(np.flatnonzero(np.diff(data['input'],prepend=0)),schedule(batch,hz))
                for method,e,pre in zip(['PulseLib','NArticleNeuron'],relay_events(data,hz),['','ref_']):
                    y=data[pre+'distal_au']
                    delta=np.interp(t,np.r_[0,data['end_s']],np.r_[0,y])-v
                    first=1000*(e[0]-ref[0])
                    freq=100*(np.mean(np.diff(ref))/np.mean(np.diff(e))-1)
                    peak=max(y)-max(v)
                    worst=1000*max(abs(e-ref)) if len(ref)==len(e) else None
                    passed=len(e)==len(ref) and abs(first)<=.25 and abs(freq)<=1 and abs(peak)<=.0005
                    records.append([mode,hz,method,len(ref),len(e),max(v),max(y),first,worst,freq,peak,max(abs(delta)),np.sqrt(np.mean(delta**2)),passed])
    record('GridSignals','mode block port file sha256_both',signals)
    record('GridComparison','mode Hz method sim_count count sim_peak_au peak_au first_ms max_event_ms frequency_pct peak_delta_au max_au rms_au passed',records)
    print(len(signals),'pairs',sum(r[-1] for r in records),'of',len(records))
if __name__=='__main__':run(Path(sys.argv[1]))
