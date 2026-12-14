"""Quantify the common Euler bias independently of pairwise agreement."""
import csv
import gzip
import hashlib
import sys
from pathlib import Path
import numpy as np

out = Path('Docs/Audit/Neuron-Models-Comparison/Convergence/Synapse')
out.mkdir(parents=True,exist_ok=True)
rates = (2000,4000,8000,16000,32000,64000)
coeff = (1.5,2.,3.)
def save(name,fields,rows):
    with (out/name).open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(fields.split())
        w.writerows(rows)

if len(sys.argv)>1:
    matlab,cpp,delayed = map(Path,sys.argv[1:])
    records=[]
    settings=[]
    clocks=[]
    for hz in rates:
        folder=matlab/str(hz)
        raw=(folder/'trial1.csv').read_bytes()
        assert raw==(folder/'trial2.csv').read_bytes()
        (out/f'M{hz}.csv.gz').write_bytes(gzip.compress(raw,mtime=0))
        records.append([hz,'MATLAB','all',hashlib.sha256(raw).hexdigest()])
        with (folder/'settings.csv').open() as f:
            for row in csv.DictReader(f):
                fields=list(row)
                settings.append([hz,*row.values()])
        trials={}
        delayed_data={}
        for k in coeff:
            label=str(int(k*10))
            a,b=[np.load(cpp/str(hz)/label/f'{trial}.npy') for trial in (1,2)]
            assert a.tobytes()==b.tobytes() and a.shape==(hz//25,5)
            original=delayed/str(hz)/label
            for trial in (1,2):
                time=np.loadtxt(original/str(trial)/'trace.tsv',skiprows=1,usecols=(0,1))
                sample=np.load(original/f'{trial}.npy')
                if trial==1:
                    delayed_data[label]=sample
                    delayed_data['clock']=time[:,1]
                assert np.array_equal(sample,delayed_data[label])
                u=sample[:,0]
                ticks=np.flatnonzero(u)
                assert np.array_equal(time[:,0],np.arange(hz))
                assert np.allclose(time[:,1],(time[:,0]+1)*(1000000//hz)/1e6,atol=1e-12,rtol=0)
                clocks.append([hz,k,trial,1000000//hz,time[-1,1],int(ticks[0]) if ticks.size else '',ticks.size,
                               hashlib.sha256(u.tobytes()).hexdigest()])
            trials[label]=a
            records.append([hz,'C++',k,hashlib.sha256(a.tobytes()).hexdigest()])
        np.savez_compressed(out/f'D{hz}.npz',**delayed_data)
        np.savez_compressed(out/f'C{hz}.npz',**trials)
    save('Clock.csv','Hz k trial clock_step_us end_clock_s first_tick active_ticks input_sha256',clocks)
    save('Repeat.csv','Hz implementation k sha256',records)
    save('Settings.csv','Hz '+' '.join(fields),settings)

with (out/'Repeat.csv').open() as f:
    hashes={(int(r['Hz']),r['implementation'],r['k']):r['sha256'] for r in csv.DictReader(f)}
with (out/'Settings.csv').open() as f:
    settings=list(csv.DictReader(f))
assert len(hashes)==24 and len(settings)==18
rows=[]
previous={}
for hz in rates:
    raw=gzip.decompress((out/f'M{hz}.csv.gz').read_bytes())
    assert hashlib.sha256(raw).hexdigest()==hashes[hz,'MATLAB','all']
    m=np.loadtxt(raw.splitlines(),delimiter=',')
    assert m.shape==(hz+1,5) and np.allclose(m[:,0],np.arange(hz+1)/hz,rtol=0,atol=1e-14)
    start=hz*96//100
    length=hz//1000
    assert np.array_equal(np.flatnonzero(m[:,1]),np.arange(start,start+length))
    t=np.arange(1,hz-start+1)*1000/hz
    rho=np.where(t<=1,1-np.exp(-t),(1-np.exp(-1))*np.exp(-(t-1)/5))
    with np.load(out/f'C{hz}.npz') as c, np.load(out/f'D{hz}.npz') as delayed_data:
        for j,k in enumerate(coeff):
            info,=[s for s in settings if int(s['Hz'])==hz and float(s['k'])==k]
            assert info['solver']=='ode1' and float(info['step'])==1/hz and info['enabled']=='on'
            assert [float(info[key]) for key in ('R','weight','emf','secretion','decay')]==[2e7,1,-.07,.001,.005]
            a=c[str(int(k*10))]
            assert hashlib.sha256(a.tobytes()).hexdigest()==hashes[hz,'C++',str(k)]
            delayed=delayed_data[str(int(k*10))]
            if delayed[:,0].any():
                first=np.argmax(delayed[:,0])
                n=min(len(delayed)-first,len(a))
                assert np.array_equal(delayed[first:first+n,:4],a[:n,:4])
            else:
                assert hz==64000
            assert np.array_equal(a[:,0],m[start:-1,1])
            y=np.column_stack([m[start+1:,2+j]/.07,a[:,1],a[:,2]])
            spread=np.max(np.ptp(y,axis=1))
            assert spread<1e-19 and np.all(m[:start+1,2+j]==0)
            exact=np.maximum(0,4*k*rho*(1-k*rho))/2e7
            diff=np.abs(y-exact[:,None])
            peak=diff.max()
            order=np.log2(previous[k]/peak) if k in previous else ''
            previous[k]=peak
            cut=-np.log1p(-1/k)
            zero=np.flatnonzero(y[:length,1]==0)
            rows.append([hz,k,spread,*diff.max(axis=0),np.sqrt(np.mean(diff[:,1]**2)),order,
                         cut if cut<=1 else '', t[zero[0]] if len(zero) else '',len(zero)])
            print(hz,k,round(peak*1e9,5),rows[-1][-2:],flush=True)
save('Errors.csv','Hz k spread_S matlab_max_S pulse_max_S reference_max_S pulse_rms_S order exact_cut_ms pulse_cut_ms zero_ticks',rows)
