"""Compare the library synaptic current with end-of-step C++ conductances."""
import csv
import gzip
import hashlib
import sys
from pathlib import Path
import numpy as np

base = Path('Docs/Audit/Branch-History')
prefix = base/'Synapse-Gate-MATLAB'
if len(sys.argv)>1:
    src = Path(sys.argv[1])
    raw = (src/'trial1.csv').read_bytes()
    assert raw == (src/'trial2.csv').read_bytes()
    prefix.with_suffix('.csv.gz').write_bytes(gzip.compress(raw,mtime=0))
    prefix.with_suffix('.csv').write_bytes((src/'settings.csv').read_bytes().replace(b'\r\n',b'\n'))
with prefix.with_suffix('.csv').open(encoding='utf8') as f:
    settings = list(csv.DictReader(f))
assert len(settings)==3
with (base/'Synapse-Gate.csv').open(encoding='utf8') as f:
    records = list(csv.DictReader(f))
traces = np.load(base/'Synapse-Gate.npz')
data = np.loadtxt(prefix.with_suffix('.csv.gz'),delimiter=',')
assert data.shape==(8001,5)
assert np.allclose(data[:,0],np.arange(8001)/8000,atol=1e-14,rtol=0)
assert np.array_equal(np.flatnonzero(data[:,1]),np.arange(7680,7688))
rows = []
for j,params in enumerate(settings):
    k = float(params['k'])
    assert k == (1.5,2.,3.)[j] and params['enabled']=='on'
    assert params['solver']=='ode1' and params['block'].endswith('/CSNM Synapse')
    assert [float(params[p]) for p in ('step','R','weight','emf','secretion','decay')]==[1/8000,2e7,1.,-.07,.001,.005]
    scale = -float(params['emf'])*float(params['weight'])
    current = data[1:,2+j]
    matlab = current/scale
    for clip in (0,1):
        trace = traces[('clip' if clip else 'original')+str(int(k*10))]
        runs = [r for r in records if int(r['clipped'])==clip and float(r['k'])==k]
        assert sorted(r['trial'] for r in runs)==['1','2']
        assert all(r['traces_sha256']==hashlib.sha256(trace.tobytes()).hexdigest() for r in runs)
        u,p,a,rho,_ = trace.T
        assert np.array_equal(data[:-1,1],u)
        for label,x,y in [('Simulink-PulseLib',matlab,p),('Simulink-NArticleNeuron',matlab,a),
                          ('PulseLib-NArticleNeuron',p,a)]:
            delta = abs(x-y)
            bad = np.flatnonzero(delta>1e-19)
            expected = np.flatnonzero((k*rho>1)&(u>0)) if not clip and 'PulseLib' in label else []
            assert np.array_equal(bad,expected),(label,k,clip,max(delta),bad[:10])
            rows.append([k,clip,label,len(x),max(delta),np.sqrt(np.mean(delta**2)),
                         len(bad),int(bad[0])-7680 if len(bad) else '',max(delta)*scale])
with (base/'Synapse-Gate-Comparison.csv').open('w',encoding='utf8',newline='') as f:
    w = csv.writer(f,lineterminator='\n')
    w.writerow('k clipped pair samples maximum_S rms_S outside first_offset_ticks equivalent_current_error'.split())
    w.writerows(rows)
print('Largest clipped error',max(r[4] for r in rows if r[1]))
print('Largest reference error',max(r[4] for r in rows if r[2]=='Simulink-NArticleNeuron'))
