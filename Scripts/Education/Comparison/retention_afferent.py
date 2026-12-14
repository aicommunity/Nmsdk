"""Frequency and duty of the sustained Multistate response in the NEU12 controls."""
from retention_cycle import src,read,write,dest,periodic,Path,hashlib,sys,np

neu=src.parent/'NEU12'

def response(q):
    _,_,on,off,_=periodic(q,1)
    return [q,1/(on+off),1000*on,1000*off,on/(on+off)]

def scan():
    curve=[response(i/100) for i in range(1,201)]
    k=max(range(len(curve)),key=lambda i:curve[i][1])
    assert np.all(np.diff(curve,axis=0)[:,[2,4]]>0)
    assert np.all(np.diff(curve[:k+1],axis=0)[:,1]>0)
    assert np.all(np.diff(curve[k:],axis=0)[:,1]<0)
    left,right=curve[k-1][0],curve[k+1][0]
    for _ in range(32):
        a,b=(2*left+right)/3,(left+2*right)/3
        if response(a)[1]<response(b)[1]:left=a
        else:right=b
    peak=response((left+right)/2)
    assert peak[1]>=curve[k][1]
    write('Response','Q hz high_ms low_ms duty',curve)
    write('Maximum','Q hz high_ms low_ms duty',[peak])
    print(peak)

def main(folder):
    scan()
    rows=[]
    def test(mode,model,hz,t,q,on,off):
        assert len(off)<=len(on)<=len(off)+1
        assert np.all(off>on[:len(off)]) and np.all(off[:len(on)-1]<on[1:])
        assert t[-1]==3.2 and np.ptp(q[t>=2.2])<1e-10
        if mode=='Aff_000_tol':
            assert not len(on) and abs(q[-1])<1e-12
            return
        start=on[on>=2.2]
        n=len(start)-1
        assert n>190
        # Include only complete rise-to-rise cycles for the duty factor.
        dt=np.diff(start)
        width=off[(off>=start[0])&(off<start[-1])]-start[:-1]
        assert len(width)==n and np.all(width>0) and np.all(width<dt)
        _,freq,high,low,duty=response(q[-1])
        actual=1/dt.mean()
        measured=1000*width.mean()
        frac=width.sum()/dt.sum()
        rows.append([mode,model,hz,q[-1],n,freq,actual,100*(actual/freq-1),high,measured,measured-high,duty,frac,frac-duty])
    for m in read(neu/'Measurements.csv'):
        if m['cell']!='MS_Linked':continue
        mode=m['mode']
        def trace(port):
            r,=[r for r in read(neu/'Signals.csv') if r['cell']=='MS_Linked' and r['mode']==mode and int(r['port'])==port]
            for i in [1,2]:
                p=folder/r['folder']/'015'/f'{mode}_0_{i}'/r['file']
                assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256_both']
            return np.loadtxt(p,delimiter=',').T
        t,v=trace(1)
        tq,q=trace(3)
        assert np.array_equal(t,tq) and set(v)<={0.,1.}
        on=t[1:][np.diff(v)>0]
        assert len(on)==int(m['count'])
        test(mode,'Simulink',0,t,q,on,t[1:][np.diff(v)<0])
    d=neu/'Corrected'
    for level in [25,50,100]:
        group=f'NEU12_{level}'
        for hz in [8000,16000,32000]:
            with np.load(d/f'{group}-Multi-{hz}.npz') as raw:
                key=hashlib.sha256()
                for k in sorted(raw):
                    key.update(k.encode())
                    key.update(raw[k].tobytes())
                assert [r['numeric_sha256'] for r in read(d/'Repeat.csv')
                        if r['group']==group and int(r['Hz'])==hz]==[key.hexdigest()]*2
                t=raw['end_s']
                edges=[]
                for name in ['on_s','off_s']:
                    v=raw[name]
                    edges.append(t[v>=0]-1/hz+v[v>=0])
                test(group,'PulseLib',hz,t,raw['distal_au'],*edges)
                on=raw['ref_event']>0
                test(group,'ArticleEndOfTick',hz,t,raw['ref_distal_au'],
                     t[on]-1/hz+raw['ref_offset_s'][on],t[np.diff(raw['ref_level'],prepend=0)<0])
    assert len(rows)==24 and all(abs(r[7])<.1 for r in rows)
    assert all(abs(r[10])<=(1000/r[2]+.001 if r[1]=='ArticleEndOfTick' else .003) for r in rows)
    write('Afferent','mode model Hz Q cycles predicted_hz measured_hz freq_error_pct predicted_ms measured_ms width_error_ms predicted_duty measured_duty duty_error',rows)
    for name in ['Simulink','PulseLib','ArticleEndOfTick']:
        print(name,*[max(abs(r[i]) for r in rows if r[1]==name) for i in [7,10,13]])

if __name__=='__main__':main(Path(sys.argv[1]))
