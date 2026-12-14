"""Cross solver tolerance with the native grid without shifting responses."""
from campaign import root, csv, table, Path, json, np, sys
from itertools import combinations

folder='Results/N02-frequency/Grid64/Body/'
body=root/folder
dest=body/'Tolerance'
dest.mkdir(exist_ok=True)
def read(file):
    with (root/file).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

sid={r['source']:r['SID'] for r in read('Results/N02-frequency/Network-Counters.csv')
     if r['model']=='FFCharacteristic'}
prior=read('Model-History/Timing/Events.csv')
rows=[]
for b in json.loads((body.parent/'Grid.json').read_text())['batches']:
    group=b['group']
    if group not in ('FF10','FF50'):continue
    for c in b['cases']:
        uid=c['id']
        key=group+'-'+uid
        for e in [7,9,11]:
            if e==7:
                with np.load(body/(key+'-Simulink.npz')) as d:
                    t,m,y=d['time_s'],d['potential_sum'],d['output']
            else:
                def port(k):
                    def file(j):
                        return Path(sys.argv[1]+str(e))/f"FFCharacteristic-{j}-x{sid[c['cell']]}_{k}.csv"
                    assert file(1).read_bytes()==file(2).read_bytes()
                    return np.loadtxt(file(1),delimiter=',').T
                t,m=port(3)
                u,y=port(1)
                assert np.array_equal(t,u)
                np.savez_compressed(dest/f'{key}-e{e}.npz',time_s=t,potential_sum=m,output=y)
            assert t[0]==0 and t[-1]==1 and np.all(np.diff(t)>=0) and np.isfinite(m).all()
            m=m/c['Ns']
            edges=t[np.diff(y,prepend=0)>.5]
            old=[float(r['time_ms']) for r in prior if r['group']==group and r['case']==uid and int(r['reltol_exponent'])==e]
            if old:
                assert len(old)==len(edges) and np.allclose(old,edges*1000,rtol=0,atol=1e-8)
            for hz in ([64000,128000,256000] if key=='FF50-L2P4' else [64000]):
                f=f'{key}-{hz}.npz'
                series=body.parent if hz==64000 else root/'Model-History/Timing'
                with np.load(series/f) as base,np.load((body if hz==64000 else body/'Fine')/f) as obs:
                    end=base['end_s']
                    def sample(v):return np.interp(t,np.r_[0,end],np.r_[0,v])
                    p=sample(obs['channels'].sum(axis=1)/c['Ns'])
                    a=sample(base['ref_body_au'])
                    def onset(mask,offset):return (end[mask]-1/hz)+offset[mask]
                    ns=onset(base['on_s']>=0,base['on_s'])
                    rs=onset(base['ref_event']>0,base['ref_offset_s'])
                assert len(edges)==len(ns)==len(rs)>0
                dt=np.ptp(np.stack([edges,ns,rs]),axis=0)*1000
                diff=[abs(x-z) for x,z in combinations([m,p,a],2)]
                spread=np.maximum.reduce(diff)
                peak=np.argmax(spread)
                rows.append([group,uid,e,hz,len(t),len(edges),max(dt),int(np.argmax(dt))+1,
                             *map(max,diff),t[peak]*1000,np.sqrt(np.mean(spread**2)),
                             int(sum(spread>.0005)),max(spread)<=.0005 and max(dt)<=.25])
assert len(rows)==30
table(folder+'Tolerance/Comparison','group cell e Hz samples spikes max_edge_ms worst_edge MP MA PA worst_time_ms rms_spread outside pass',rows)
for r in rows:
    if not r[-1] or r[:2]==['FF50','L2P4']:
        print(*r[:4],round(r[6],6),r[7],*[round(v,8) for v in r[8:11]],r[-2])
