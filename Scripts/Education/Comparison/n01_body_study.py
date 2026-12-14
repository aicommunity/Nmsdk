"""Cross the N01 solver tolerance with the native grid; keep every signed event difference."""
from n01_body import (target,folder,batches,rows,signal,checksum,out,relay_events,events,table,
                      Path,csv,digest,sys,hashlib,np,gzip)

fine=target/'Fine'
dest=fine/'Solver'
cases=[('SimpleNeuronTest','Small1'),('NeuronSizeActivity','Small4'),('PresynapticInhibition','Small4')]

def archive(base):
    dest.mkdir(exist_ok=True,parents=True)
    records=[];settings=[]
    for mid in ['003','004','005']:
        blocks=[r for r in rows(target/'Blocks.csv') if r['source']==mid]
        model=blocks[0]['model']
        src=base/'N01 Simple neuron activity tests (old model)'/(model+'.mdl')
        assert digest(src)==blocks[0]['model_sha256']
        assert digest(base/'NeuroModelerLibrary.mdl')==blocks[0]['library_sha256']
        with (base/(model+'-settings.csv')).open(encoding='utf-8-sig') as f:
            (version,solver,e,step),=csv.reader(f)
        assert e=='9' and solver=='ode45' and step in ('auto','0.001')
        ts=np.loadtxt(base/f'{model}-1-stimulus.csv',delimiter=',',usecols=0)
        settings.append([mid,model,version,solver,e,step,np.diff(ts).max()])
        with (base/(model+'-ports.csv')).open(encoding='utf-8-sig') as f:
            assert list(csv.reader(f))==[[r[k] for k in ('sid','cell','reference','gain_block','gain')] for r in blocks]
        for r in rows(target/'Repeat.csv'):
            if r['source']!=mid:continue
            key=r['key']
            a,b=[base/f'{model}-{j}-{key}.csv' for j in [1,2]]
            assert digest(a)==digest(b)
            raw=a.read_bytes()
            (dest/f'{mid}-{key}.csv.gz').write_bytes(gzip.compress(raw,mtime=0))
            records.append([mid,key,len(raw.splitlines()),digest(a),digest(b)])
    assert len(records)==55
    table(folder+'Fine/Solver/Settings','source model version solver e max_step_setting max_logged_step_s',settings)
    table(folder+'Fine/Solver/Repeat','source key samples first_sha256 second_sha256',records)

def trace(mid,key,e):
    if e==7:return signal(mid,key)
    r,=[r for r in rows(dest/'Repeat.csv') if r['source']==mid and r['key']==key]
    data=gzip.decompress((dest/f'{mid}-{key}.csv.gz').read_bytes())
    assert hashlib.sha256(data).hexdigest()==r['first_sha256']==r['second_sha256']
    t,x=np.loadtxt(data.splitlines(),delimiter=',').T
    assert np.isfinite(x).all() and np.all(np.diff(t)>=0) and len(t)==int(r['samples'])
    return t,x

def load(g,c,hz):
    uid=c['id']
    d=out if hz<=32000 else fine
    with np.load(d/f'{g}-{uid}-{hz}.npz') as raw:x=dict(raw)
    log=[r for r in rows(d/'Repeat.csv') if (r['group'],r['cell'],r['Hz'])==(g,uid,str(hz))]
    assert [r['trial'] for r in log]==['1','2'] and {r['numeric_sha256'] for r in log}=={checksum(x)}
    if d==out:
        n=c['Ns']
        x['body_au']=x['channels'].reshape(len(x['input']),2,n+4)[:,:,4:].sum(axis=(1,2))/n
    return x

def analyze():
    data=[];spikes=[];summary=[];levels=[];brackets=[]
    for b in batches:
        g=b['group'];mid=f"{b['matlab_index']:03d}"
        for c in b['cases']:
            uid=c['id']
            row,=[r for r in rows(target/'Blocks.csv') if r['source']==mid and r['cell']==c['matlab_cell']]
            key='x'+row['sid']+'_'
            hzs=b['hz']+([64000,128000,256000] if (g,uid) in cases else [])
            for hz in hzs:
                x=load(g,c,hz)
                end=x['end_s']
                pe,ae=relay_events(x,hz)
                for e in [7,9]:
                    t,stim=trace(mid,'stimulus',e)
                    assert t[-1]==end[-1]
                    on=events(t,stim,50)
                    off=events(t[t>=on[0]],-stim[t>=on[0]],-50)
                    assert np.max(abs(off-on-.001))<1e-10
                    assert np.max(abs(events(end,x['input'])-1/hz-on))<1e-10
                    tt,relay=trace(mid,key+'2',e)
                    assert np.array_equal(t,tt)
                    me=events(t,relay,50)
                    assert len(me)==len(pe)==len(ae)
                    prefix=[g,uid,hz,e]
                    seq=np.stack([me,pe,ae])*1000
                    gap=np.ptp(seq,axis=0)
                    for i,(m,p,a) in enumerate(seq.T,1):
                        spikes.append(prefix+[i,m,p,a,p-m,a-m,p-a])
                    f=(len(me)-1)*1000/(seq[:,-1]-seq[:,0])
                    pct=100*(max(f)/min(f)-1)
                    summary.append(prefix+[len(me),gap.max(),gap.argmax()+1,pct,gap.max()<=.25 and pct<=1])
                    fall=events(t[t>=me[0]],-relay[t>=me[0]],-50)
                    mask=x['off_s']>=0
                    pf=end[mask]-1/hz+x['off_s'][mask]
                    af=end[np.diff(x['ref_level'],prepend=0)<0]
                    assert len(fall)==len(me)==len(pf)==len(af)
                    assert np.all(fall>me) and np.all(pf>pe) and np.all(af>ae)
                    for i,(wm,wp,wa) in enumerate(zip(fall-me,pf-pe,af-ae),1):
                        levels.append(prefix+[i,wm*1000,wp*1000,max(0,wa-1/hz)*1000,wa*1000])
                    for k,kind in [('0','body'),('3','filter')]:
                        tt,m=trace(mid,key+k,e)
                        assert np.array_equal(tt,t)
                        p=x[kind+'_au'];a=x['ref_'+kind+'_au']
                        def sample(y):return np.interp(t,np.r_[0,end],np.r_[0,y])
                        pn=sample(p);an=sample(a)
                        d=np.ptp(np.stack([m,pn,an]),axis=0)
                        pre=(t>=on[0])&(t<seq[:,0].min()/1000-1/hz)
                        j=d.argmax()
                        if kind=='body':
                            i=np.argmin(abs(me-t[j]))
                            # Record both ends of the C++ step containing the MATLAB maximum error.
                            k=np.searchsorted(end,t[j],side='right')
                            assert 0<k<len(end)
                            for model,v,sp in [('PulseLib',p,pe),('NArticleNeuron',a,ae)]:
                                brackets.append(prefix+[model,i+1,t[j],me[i],sp[i],end[k-1],end[k],
                                                        end[k-1]<=sp[i]<=end[k],m[j],v[k-1],v[k],
                                                        np.interp(t[j],end,v),abs(m[j]-np.interp(t[j],end,v))])
                        delta=abs(p-a)
                        data.append(prefix+[kind,max(abs(m-pn)),max(abs(m-an)),max(abs(pn-an)),d[j],t[j],
                                            max(d[pre]),delta.max(),end[delta.argmax()],min(abs(me-t[j]))*1000,
                                            np.sqrt(np.mean(d*d)),np.sum(d>.0005)])
    assert len(summary)==66
    head='group cell Hz e '
    table(folder+'Fine/Comparison',head+'signal MP MA PA spread_au worst_s before_au cpp_all_ticks_au cpp_worst_s nearest_onset_ms rms_spread_au outside',data)
    table(folder+'Fine/SpikeTiming',head+'count spread_ms event frequency_pct pass_events',summary)
    table(folder+'Fine/Bracket',head+'model nearest_event worst_s matlab_event_s cpp_event_s left_s right_s contains_cpp_event MATLAB_au cpp_left_au cpp_right_au interpolated_au error_au',brackets)
    table(folder+'Fine/Events',head+'event MATLAB_ms PulseLib_ms Article_ms PM_ms AM_ms PA_ms',spikes)
    table(folder+'Fine/Duration',head+'event MATLAB_ms PulseLib_ms Article_lower_ms Article_upper_ms',levels)
    for r in data:
        if r[2]==256000:print(*r[:5],*[round(v,8) for v in r[5:13]])

if __name__=='__main__':
    if len(sys.argv)>1:archive(Path(sys.argv[1]))
    analyze()
