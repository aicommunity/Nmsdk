"""Compare dimensionless potentials on the original Simulink time points."""
from campaign import root,table,csv,json,np,Path,sys
from itertools import combinations

base=Path(sys.argv[1])
folder='Results/N02-frequency/Grid64/Body/'
dest=root/folder
def read(name):
    with (root/name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

sid={(r['model'],r['source']):r['SID'] for r in read('Results/N02-frequency/Network-Counters.csv')}
refs={(r['group'],r['cell']):r['matlab_events_ms'] for r in read('Results/Inertia/Comparison.csv')
      if 'tol' in r['series'] and r['group'].startswith('FF')}
results=[]
for b in json.loads((dest.parent/'Grid.json').read_text())['batches']:
    group=b['group']
    mdl={'007':'FFCharacteristic','008':'FFCharacteristicBySize'}[b['source']]
    for c in b['cases']:
        uid=c['id']
        n=c['Ns']
        assert c['properties']['UseAveragePotential']
        def port(k):
            def file(j):return base/f"{mdl}-{j}-x{sid[mdl,c['cell']]}_{k}.csv"
            assert file(1).read_bytes()==file(2).read_bytes()
            return np.loadtxt(file(1),delimiter=',').T
        t,value=port(3)
        u,y=port(1)
        assert np.array_equal(t,u) and t[0]==0 and t[-1]==1 and np.all(np.diff(t)>=0)
        edges=t[np.diff(y,prepend=0)>.5]*1000
        prior=refs[group,uid]
        expected=np.fromstring(prior,sep=';') if prior else np.empty(0)
        assert len(edges)==len(expected) and np.allclose(edges,expected,rtol=0,atol=1e-8)
        stem=f'{group}-{uid}-64000.npz'
        with np.load(dest.parent/stem) as old,np.load(dest/stem) as obs:
            def at(x):
                return np.interp(t,np.r_[0,old['end_s']],np.r_[0,x])
            assert obs['channels'].shape==(64000,2*n)
            p=at(obs['channels'].sum(axis=1)/n)
            a=at(old['ref_body_au'])
            pairs=list(combinations([('Simulink',value/n),('PulseLib',p),('NArticleNeuron',a)],2))
            pairs.append((('PulseLib',at(old['filter_au'])),('NArticleNeuron',at(obs['ref_filter']))))
        np.savez_compressed(dest/f'{group}-{uid}-Simulink.npz',time_s=t,potential_sum=value,output=y)
        for i,((left,x),(right,z)) in enumerate(pairs):
            d=abs(x-z)
            peak=np.argmax(d)
            bad=np.flatnonzero(d>.0005)
            results.append([group,uid,n,len(t),'filter' if i==3 else 'body',left,right,
                            d[peak],np.sqrt(np.mean(d*d)),1000*t[peak],abs(x.max()-z.max()),
                            abs(x.min()-z.min()),len(bad),1000*t[bad[0]] if len(bad) else None,
                            max(abs(value-z)) if i<2 else None])
assert len(results)==64
table(folder+'Comparison','group cell Ns samples signal A B maximum rms peak_error_ms positive_peak_delta minimum_delta outside first_outside_ms unscaled_max',results)
for i in range(4):
    a=results[i::4]
    print(sum(r[12]==0 for r in a),max(a,key=lambda r:r[7]),max(r[10] for r in a),max(r[11] for r in a))


fine=[]
for hz in [64000,128000,256000]:
    stem=f'FF50-L2P4-{hz}.npz'
    series=dest.parent if hz==64000 else root/'Model-History/Timing'
    with np.load(series/stem) as old,np.load((dest if hz==64000 else dest/'Fine')/stem) as obs:
        with np.load(dest/'FF50-L2P4-Simulink.npz') as data:
            t=data['time_s']
            m=data['potential_sum']/2
        p=obs['channels'].sum(axis=1)/2
        a=old['ref_body_au']
        def sample(x):return np.interp(t,np.r_[0,old['end_s']],np.r_[0,x])
        errors=[abs(m-sample(p)),abs(m-sample(a)),abs(sample(p)-sample(a)),abs(p-a),
                abs(old['filter_au']-obs['ref_filter'])]
        fine.append([hz,*[max(x) for x in errors],*[sum(x>.0005) for x in errors]])
table(folder+'Fine/Comparison','Hz matlab_native matlab_reference cpp_sampled cpp_full filters_full outside_mp outside_ma outside_pa outside_full outside_filter',fine)
