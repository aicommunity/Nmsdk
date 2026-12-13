"""Direct three-way comparison on N03 including every event, no time correction."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
from retention_cycle import dest,read,write,measured,signal_input,periodic

def phase_check(t,times,x,pre,body):
    """Single-cycle prediction from Q and recorded onset. No fitted delay."""
    q=x[pre+'distal_au'][-1]
    v,w,on,off,_=periodic(q,body)
    valid=times[times>=7.5]
    start=np.searchsorted(valid,t,side='right')-1
    keep=(start>=0)&(start<len(valid)-1)
    elapsed=t[keep]-valid[start[keep]]
    active=elapsed<on
    dt=np.where(active,elapsed,elapsed-on)
    tau=np.where(active,.1*body,.01*body)
    u=np.where(active,q-3.4,q)
    v0=np.where(active,v,w)
    z0=np.where(active,.001,0.)
    a=np.exp(-dt/tau)
    b=np.exp(-dt/.005)
    calculated_v=u+(v0-u)*a
    calculated_z=u+(z0-u)*b+(v0-u)*tau/(tau-.005)*(a-b)
    actual_v=x[pre+'channels'][keep][:,[2,5]].sum(axis=1)
    actual_z=x[pre+'filter_au'][keep]
    return [len(elapsed),np.max(abs(actual_v-calculated_v)),np.max(abs(actual_z-calculated_z)),
            np.sqrt(np.mean((actual_v-calculated_v)**2)),np.sqrt(np.mean((actual_z-calculated_z)**2))]

def main(folder):
    spec=json.loads((dest/'N03.json').read_text())
    repeats=read(dest/'Repeat.csv')
    cycles={r['block']:r for r in read(dest/'Cycle.csv')}
    manifest=[]
    pairs=[]
    timing=[]
    spikes=[]
    widths=[]
    phase=[]
    def pulse_width(block,model,hz,on,off):
        assert len(off)<=len(on)<=len(off)+1
        assert np.all(on[:len(off)]<off) and np.all(off[:len(on)-1]<on[1:])
        mask=(on[:len(off)]>=7.5)
        durations=(off-on[:len(off)])[mask]
        assert len(durations)>1
        expected=float(cycles[block]['on_s'])
        widths.append([block,model,hz,len(durations),len(on)-len(off),expected*1000,
                       1000*durations.mean(),1000*np.max(abs(durations-expected))])
    tm,stim=signal_input(folder)
    origin=tm[np.flatnonzero(stim)[0]]
    def record(block,model,hz,events):
        for i,e in enumerate(events,1):
            spikes.append([block,model,hz,i,e,e-(origin if model=='Simulink' else 5.)])
    for b in spec['batches']:
        block=b['group']
        row=cycles[block]
        assert int(row['body_nF'])==b['body_nF']
        period=float(row['on_s'])+float(row['off_s'])
        t,y,mat=measured(folder,row['case'],block,b['body_nF'])
        record(block,'Simulink',0,mat)
        mode='MS_grid_tol'
        relay,=[r['file'] for r in read(dest.parents[1]/'Signals.csv') if r['mode']==mode and
                r['block'].endswith('/'+block) and r['port']=='1']
        tr,values=np.loadtxt(folder/'ms01MS_grid/015/MS_grid_tol_0_1'/relay,delimiter=',').T
        assert set(values)=={0.,1.} and np.array_equal(t,tr)
        pulse_width(block,'Simulink',0,mat,t[1:][np.diff(values)<0])
        for hz in b['hz']:
            path=dest/f'{block}-Multi-{hz}.npz'
            with np.load(path) as data:
                key=hashlib.sha256()
                for k in sorted(data):
                    key.update(k.encode())
                    key.update(data[k].tobytes())
                runs=[r for r in repeats if r['group']==block and int(r['Hz'])==hz]
                assert [r['trial'] for r in runs]==['1','2']
                assert [r['numeric_sha256'] for r in runs]==[key.hexdigest()]*2
                manifest.append([path.name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest(),key.hexdigest()])
                ct=data['end_s']
                assert np.array_equal(ct,np.arange(1,hz*10+1)/hz)
                expected=np.zeros_like(ct)
                for start in b['exc']:expected[round(start*hz):round(start*hz)+hz//1000]=1
                assert np.array_equal(data['input'],expected) and not data['second'].any()
                curves=[('Simulink',mat-origin,y)]
                for model,pre in [('PulseLib',''),('NArticleNeuron','ref_')]:
                    active=data['ref_event']>0 if pre else data['on_s']>=0
                    offset=data['ref_offset_s'] if pre else data['on_s']
                    times=ct[active]-1/hz+offset[active]
                    record(block,model,hz,times)
                    x=data[pre+'distal_au']
                    curves.append((model,times-5,np.interp(t,np.r_[0.,ct],np.r_[0.,x])))
                    isi=np.diff(times[times>=7.5])
                    assert len(isi)>1
                    if not pre:
                        stop=data['off_s']
                        pulse_width(block,model,hz,times,ct[stop>=0]-1/hz+stop[stop>=0])
                    else:
                        # Only the rising offset is public in this version. Bound widths from levels.
                        fall=ct[np.diff(data['ref_level'],prepend=0)<0]
                        pulse_width(block,'ArticleEndOfTick',hz,times,fall)
                    phase.append([block,hz,model,*phase_check(ct,times,data,pre,b['body_nF'])])
                    tail=times[times>=7.5]
                    observed=periodic(x[-1],b['body_nF'])
                    effective=sum(observed[2:4])
                    drift=tail[-1]-tail[0]-period*len(isi)
                    from_q=(effective-period)*len(isi)
                    other=tail[-1]-tail[0]-effective*len(isi)
                    assert abs(drift-from_q-other)<1e-14
                    timing.append([block,hz,model,len(isi),1000*period,1000*isi.mean(),
                                   1000*max(abs(isi-period)),100*(period/isi.mean()-1),x[-1],
                                   np.ptp(x[ct>=7.5]),1000*effective,1000*drift,1000*from_q,1000*other])
                for i,j in [(0,1),(0,2),(1,2)]:
                    a,u,q=curves[i]
                    m,v,z=curves[j]
                    diff=abs(q-z)
                    same=len(u)==len(v)
                    delta=1000*abs(u-v) if same else None
                    first=1000*abs(u[0]-v[0])
                    f=100*(np.diff(u).mean()/np.diff(v).mean()-1)
                    peak=abs(q.max()-z.max())
                    passed=same and first<=.25 and abs(f)<=1 and peak<=.0005
                    bad=np.flatnonzero(delta>.25) if same else []
                    pairs.append([block,hz,a,m,len(u),len(v),first,f,peak,diff.max(),
                                  np.sqrt(np.mean(diff**2)),t[diff.argmax()],
                                  delta.max() if same else '',int(bad[0])+1 if len(bad) else '',
                                  bool(passed),bool(passed and delta.max()<=.25 and diff.max()<=.0005)])
    assert len(manifest)*2==len(repeats) and len(pairs)==3*len(manifest)
    assert len(manifest)==15 and len(phase)==len(timing)==30 and len(widths)==35
    assert all(r[-2] for r in pairs)
    assert all(r[-1] for r in pairs if r[1]==32000)
    assert all(max(r[4:6])<=.0005 for r in phase)
    assert all(abs(r[7])<=1 and r[9]<1e-7 for r in timing)
    assert all(r[-1]<=(1000/r[2]+.001 if r[1]=='ArticleEndOfTick' else .002) for r in widths)
    write('Raw','file bytes file_sha256 numeric_sha256',manifest)
    write('Events','block model Hz index absolute_s from_front_s',spikes)
    write('Comparison','block Hz left right left_count right_count first_ms frequency_pct peak_au max_au rmse_au max_at_s worst_ms first_outside standard strict',pairs)
    write('Periods','block Hz model intervals predicted_ms mean_ms max_error_ms freq_error_pct final_Q Q_span effective_ms drift_ms from_Q_ms residual_ms',timing)
    write('Phase','block Hz model samples max_V max_z rms_V rms_z',phase)
    write('Widths','block model Hz completed censored predicted_ms mean_ms max_error_ms',widths)
    for r in pairs:
        if not r[-1]:print(*r[:6],r[9],r[12],r[13],r[-2])
    print(len(manifest),sum(r[-2] for r in pairs),sum(r[-1] for r in pairs))

if __name__=='__main__':main(Path(sys.argv[1]))
