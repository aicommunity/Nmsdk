"""N03 protocol on the archived cell, with a direct overlap check against the console."""
from bin2012_n03 import out,settings,table,cpp,measured,interval,checksum
from n03_ratio import read_rows,root
import numpy as np
from pathlib import Path
import subprocess,sys,hashlib,io,zipfile

def reference(archive):
    hashes={r['signal']:r for r in read_rows(root/'MATLAB/Direct/Resolution-Repeat.csv')
            if r['series']=='015-D_9_8-0'}
    with zipfile.ZipFile(archive) as z:
        def port(k,n=1):
            tag=f'b{k:05}p{n:03}'
            data=z.read(f'n03resolution/015/D_9_8_0_1/{tag}.csv')
            r=hashes[tag]
            assert hashlib.sha256(data).hexdigest()==r['first_sha256']==r['second_sha256']
            return np.loadtxt(io.BytesIO(data),delimiter=',').T
        start,end=measured(*port(9))
        assert np.allclose(start,5+.3*np.arange(7),atol=1e-10,rtol=0)
        assert np.allclose(end-start,.001,atol=1e-10,rtol=0)
        for k,cap in [(7,1),(8,100)]:
            spikes,_=measured(*port(k))
            yield cap,(spikes,*port(k,3))

def run(folder,adapter,archive):
    cfg=settings()
    repeat=read_rows(out/'Repeat.csv')
    rows,events,checks,controls=[],[],[],[]
    def compare(method,hz,gain,spikes,t,y):
        delta=(spikes[:min(len(ref),len(spikes))]-ref[:min(len(ref),len(spikes))])*1000
        same=len(ref)==len(spikes)
        peak=y.max()-ym.max()
        freq=100*(interval(spikes)/interval(ref)-1)
        err=y-np.interp(t,tm,ym)
        def first(x):return int(x[0])+1 if len(x) else None
        crossed=first(np.flatnonzero(abs(err)>.0005))
        ok=same and abs(delta[0])<=.25 and abs(peak)<=.0005 and abs(freq)<=1
        rows.append([cap,method,hz,gain,len(ref),len(spikes),delta[0],1000*(spikes[-1]-ref[-1]),
                     peak,freq,abs(err).max(),np.sqrt(np.mean(err**2)),t[crossed-1] if crossed else None,
                     abs(delta).max() if same else None,first(np.flatnonzero(abs(delta)>.25)),
                     ok,same and abs(delta).max()<=.25])
        for i,s in enumerate(spikes):
            events.append([cap,method,hz,gain,i+1,s,s-5.,delta[i] if i<len(delta) else None])
    for cap,(ref,tm,ym) in reference(archive):
        compare('Simulink',0,1.7,ref,tm,ym)
        cell='SPNeuron' if cap==1 else 'SPNeuron2'
        for hz in cfg['adapter_Hz']:
            if hz in cfg["console_Hz"]:
                for name,args in cpp(cap,hz):
                    compare('PulseLib-S4' if name=='PulseLib' else name,hz,1.7,*args)
            for gain in cfg['feedback']:
                path=folder/f'{hz}-{gain}-{cap}.bin'
                subprocess.run([adapter,'n03',str(hz),{1:'1e-9',100:'1e-7'}[cap],str(gain),path],check=True)
                a=np.memmap(path,dtype='<f8',mode='r',shape=(10*hz,3))
                level,filt,v=a.T
                digest=hashlib.sha256(a).hexdigest()
                if hz in cfg["console_Hz"]:
                    with np.load(folder/f'{hz}-{gain}.npz') as q:
                        assert [i['sha256'] for i in repeat if int(i['Hz'])==hz and
                                float(i['feedback'])==gain]==[checksum(q)]*2
                        for key,signal in zip(('level','filter','v'),a.T):
                            assert np.array_equal(q[cell+'_'+key],signal),(cap,hz,gain,key)
                else:
                    other=folder/'repeat.bin'
                    subprocess.run([adapter,'n03',str(hz),{1:'1e-9',100:'1e-7'}[cap],str(gain),other],check=True)
                    assert digest==hashlib.sha256(other.read_bytes()).hexdigest()
                t=np.arange(10*hz)/hz+1/hz
                spikes,_=measured(t,level)
                checks.append([cap,hz,gain,len(t),hz<=32000,digest])
                if gain==2.:
                    prev=a
                    onset=spikes[0]
                else:
                    assert onset==spikes[0] and np.array_equal(prev[:,2],v)
                    controls.append([cap,hz,onset,0,t[np.flatnonzero(filt!=prev[:,1])[0]],
                                     t[np.flatnonzero(level!=prev[:,0])[0]]])
                compare('Bin2012' if hz in cfg["console_Hz"] else 'Methods2012',hz,gain,spikes,t,v)
                print(cap,hz,gain,len(spikes),rows[-1][-4:],flush=True)
    table('Comparison','nF method Hz feedback ref_count count first_ms last_ms peak_au frequency_pct max_abs_au rms_au first_potential_over_s max_event_ms first_rank_over standard all_events',rows)
    table('Events','nF method Hz feedback rank s from_input_s same_rank_error_ms',events)
    table('Verification','nF Hz feedback samples console_overlap adapter_sha256',checks)
    table('Feedback','nF Hz first_spike_s dendrite_max_difference_au first_filter_difference_s first_level_difference_s',controls)

if __name__=='__main__':run(*map(Path,sys.argv[1:]))
