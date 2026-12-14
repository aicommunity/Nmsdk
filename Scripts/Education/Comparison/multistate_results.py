"""Verify every MATLAB export twice, then compare the matched channels and spike events."""
from multistate import *
import hashlib

def rows(path):
    with path.open(encoding='utf-8-sig') as file:return list(csv.DictReader(file))

def put(name,header,values):
    table('Results/Multistate/'+name,header,values)

def run(base):
    log=[]; controls=[]; comparison=[]; windows=[]; spikes=[]
    spec=json.loads(protocol.read_text())
    studies={b['mode']:b for b in spec['batches']}
    folders={'MS_orig':'ms02MS_orig','MS_tol':'ms01MS','MS_grid_tol':'ms01MS_grid','MS_loop_tol':'ms03loop'}
    folders.update({k:'ms03reset' for k in studies})
    for mode,folder in folders.items():
        reset=mode in studies
        src=base/folder/('014' if reset else '015')
        a,z=[src/f'{mode}_0_{i}' for i in [1,2]]
        settings,=rows(a/'settings.csv')
        again,=rows(z/'settings.csv')
        assert settings['Repeat']=='1' and again['Repeat']=='2' and dict(again,Repeat='1')==settings
        assert settings['Solver']=='ode45' and float(settings['RelTol'])==(1e-3 if mode=='MS_orig' else 1e-9)
        assert rows(a/'masks.csv')==rows(z/'masks.csv') and rows(a/'treatment.csv')==rows(z/'treatment.csv')
        ports={}
        assert {f.name for f in a.glob('b*p*.csv')}=={f.name for f in z.glob('b*p*.csv')}=={
            r['key']+'.csv' for r in rows(src/'ports.csv')}
        for row in rows(src/'ports.csv'):
            file=row['key']+'.csv'
            key=hashlib.sha256((a/file).read_bytes()).hexdigest()
            assert key==hashlib.sha256((z/file).read_bytes()).hexdigest()
            log.append([mode,row['block'],row['port'],file,key])
            label=row['block'].split('/')
            if len(label)==2:ports[label[1],int(row['port'])]=a/file
        def readsignal(cell,j):
            return np.loadtxt(ports[cell,j],delimiter=',',ndmin=2).T
        def edges(t,y):
            return t[1:][np.diff((y>.5).astype(int))>0]
        for j,fronts in enumerate(([studies[mode]['exc'],studies[mode]['inh']] if reset else [5+.3*np.arange(7)]),1):
            t,y=readsignal('Two-output Pulse Generator',j)
            assert set(np.unique(y)) <= {0.,1.}
            begin=edges(t,y)
            finish=edges(t,1-y)
            assert len(begin)==len(fronts) and np.allclose(begin,fronts,atol=1e-10,rtol=0)
            assert np.allclose(finish-begin,.001,atol=1e-10,rtol=0)
        if not reset:
            for label,j in ports:
                if j!=3 or not label.startswith(('MS_','Simple Cell')):continue
                t,y=readsignal(label,1)
                ev=edges(t,y)
                t,v=readsignal(label,3)
                assert t[-1]==10
                controls.append([mode,label,len(ev),ev[0],ev[-1],sum(ev>7),v.max(),v[-1]])
            continue
        name='Multistate Membrane Cell'
        t,y=readsignal(name,2)
        mat=edges(t,y)
        t,v=readsignal(name,3)
        assert t[-1]==.7
        def report(impl,hz,e):
            for i,x in enumerate(e,1):spikes.append([mode,impl,hz,i,x])
            windows.append([mode,impl,hz,len(e),e[0],e[-1],*[sum((e>=l)&(e<r)) for l,r in
                            [(.15,.25),(.25,.30),(.30,.35),(.35,.45),(.45,.50),(.50,.70)]]])
        report('Simulink',0,mat)
        for hz in studies[mode]['hz']:
            group=studies[mode]['group']
            with np.load(out/f'{group}-Multi-{hz}.npz') as data:
                assert [r['numeric_sha256'] for r in rows(out/'Repeat.csv') if r['group']==group and int(r['Hz'])==hz]==[inertia.checksum(data)]*2
                for e,impl,pre in zip(relay_events(data,hz),['PulseLib','NArticleNeuron'],['','ref_']):
                    report(impl,hz,e)
                    x=data[pre+'distal_au']
                    delta=np.interp(t,np.r_[0,data['end_s']],np.r_[0,x])-v
                    freq=100*(np.mean(np.diff(mat))/np.mean(np.diff(e))-1)
                    peak=x.max()-v.max()
                    first=1000*(e[0]-mat[0])
                    worst=1000*max(abs(e-mat)) if len(e)==len(mat) else None
                    passed=len(e)==len(mat) and abs(first)<=.25 and abs(freq)<=1 and abs(peak)<=.0005
                    comparison.append([mode,impl,hz,len(mat),len(e),first,worst,freq,peak,max(abs(delta)),np.sqrt(np.mean(delta**2)),passed])
    put('Signals','mode block port file sha256_both',log)
    put('N03','mode block count first_s last_s after_7s peak_au final_au',controls)
    put('Comparison','mode implementation Hz sim_count count first_ms max_event_error_ms frequency_error_pct peak_delta_au max_error_au rms_au passed',comparison)
    put('Windows','mode implementation Hz count first_s last_s n150_250 n250_300 n300_350 n350_450 n450_500 n500_700',windows)
    put('Events','mode implementation Hz number time_s',spikes)
    print(len(log),'verified signal pairs;',sum(r[-1] for r in comparison),'of',len(comparison),'pass')
    return folders

if __name__=='__main__':run(Path(sys.argv[1]))
