"""Paired pulse comparison of a library synapse and two NeuroModeler components."""
from synapse_gate import run, freq, Path, sys, json, np, hashlib, csv, root
import gzip

dest = root/'Convergence/Synapse/Pair'
dest.mkdir(exist_ok=True)
rates = (8000,32000)
periods = (2,5,10,20)
coeffs = (1.5,2.,3.)
def save(name,header,rows):
    with (dest/name).open('w',encoding='utf8',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(header.split())
        writer.writerows(rows)

if len(sys.argv)>1:
    matlab,base = map(Path,sys.argv[1:])
    base=base.resolve()
    base.mkdir()
    batch=next(b for b in json.loads(freq.description.read_text())['batches'] if b['group']=='FF20')
    repeats=[]
    settings=[]
    for hz in rates:
        template=base/str(hz)/'template'
        freq.prepare(template,batch,hz)
        for period in periods:
            label=f'{hz}-{period}'
            folder=matlab/label
            raw=(folder/'trial1.csv').read_bytes()
            assert raw==(folder/'trial2.csv').read_bytes()
            (dest/f'M{label}.csv.gz').write_bytes(gzip.compress(raw,mtime=0))
            repeats.append([hz,period,'all','Simulink',hashlib.sha256(raw).hexdigest()])
            with (folder/'settings.csv').open() as f:
                for r in csv.DictReader(f):
                    fields=list(r)
                    settings.append([hz,period,*r.values()])
            traces={}
            for k in coeffs:
                key=str(int(10*k))
                for trial in (1,2):
                    data=run(base/label/key/str(trial),k,True,template,hz,immediate=True,
                             fractional=True,period_ms=period)
                    assert data.tobytes()==traces.setdefault(key,data).tobytes()
                repeats.append([hz,period,k,'C++',hashlib.sha256(data.tobytes()).hexdigest()])
                print(label,k,np.flatnonzero(np.diff(data[:,0])>0)+1,flush=True)
            np.savez_compressed(dest/f'C{label}.npz',**traces)
    save('Repeat.csv','Hz period_ms k engine sha256',repeats)
    save('Settings.csv','Hz period_ms '+' '.join(fields),settings)

def read(name):
    with (dest/name).open(encoding='utf8') as f:
        return list(csv.DictReader(f))

hashes={(int(r['Hz']),int(r['period_ms']),r['k']):r['sha256'] for r in read('Repeat.csv')}
settings=read('Settings.csv')
assert len(hashes)==32 and len(settings)==24
rows=[]
for hz in rates:
    length=hz//1000
    dt=1/length
    for period in periods:
        label=f'{hz}-{period}'
        n=length*period
        raw=gzip.decompress((dest/f'M{label}.csv.gz').read_bytes())
        assert hashlib.sha256(raw).hexdigest()==hashes[hz,period,'all']
        m=np.loadtxt(raw.splitlines(),delimiter=',')
        assert m.shape==(2*n+1,5)
        assert np.allclose(m[:,0],np.arange(2*n+1)/hz,rtol=0,atol=1e-14)
        u=(np.arange(2*n)%n<length).astype(float)
        assert np.array_equal(u,m[:-1,1])
        exact=np.empty(2*n)
        rho=0.
        for i,value in enumerate(u):
            rho=value+(rho-value)*np.exp(-dt/(1 if value else 5))
            exact[i]=rho
        rest=(1-np.exp(-1))*np.exp(-(period-1)/5)
        assert abs(exact[n-1]-rest)<1e-13
        with np.load(dest/f'C{label}.npz') as c:
            for j,k in enumerate(coeffs):
                params,=[s for s in settings if int(s['Hz'])==hz and int(s['period_ms'])==period and float(s['k'])==k]
                assert params['solver']=='ode1' and float(params['step'])==1/hz and params['enabled']=='on'
                assert [float(params[p]) for p in ('R','weight','emf','secretion','decay')]==[2e7,1,-.07,.001,.005]
                x=c[str(int(k*10))]
                assert hashlib.sha256(x.tobytes()).hexdigest()==hashes[hz,period,str(k)]
                assert np.array_equal(x[:,0],u)
                y=np.column_stack([m[1:,2+j]/.07,x[:,1:3]])
                spread=np.ptp(y,axis=1).max()
                assert spread<1e-19
                g=np.maximum(0,4*k*exact*(1-k*exact))/2e7
                cut=max(0.,np.log((1-rest)/(1-1/k)))
                zero=np.flatnonzero(y[n:n+length,1]==0)
                rows.append([hz,period,k,rest,x[n-1,3],exact[n+length-1],x[n+length-1,3],
                             cut if cut<=1 else '',(zero[0]+1)*dt if len(zero) else '',len(zero),
                             max(y[n:n+length,1]),max(abs(y[n:,1]-g[n:])),spread])
save('Comparison.csv','Hz period_ms k exact_rest euler_rest exact_peak_rho euler_peak_rho exact_cut_ms '
     'first_zero_end_ms zero_ticks second_max_S second_period_error_S spread_S',rows)
print('maximum pairwise spread',max(r[-1] for r in rows))
