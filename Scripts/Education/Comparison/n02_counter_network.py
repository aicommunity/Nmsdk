"""Validate every N02 counter increment against the actual Detect Increase output."""
from campaign import root, np, csv, table, Path, sys
import gzip

folder = 'Results/N02-frequency/'
def read(p):
    with p.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def main(baseline, measured, observer):
    records = []
    comp = read(root / folder / 'Comparison.csv')
    for num, model in enumerate(('FFCharacteristic','FFCharacteristicBySize'),7):
        meta = read(measured / (model+'.csv'))
        assert len(meta)==9 and meta==read(baseline / (model+'.csv'))
        for r in meta:
            sid, source = r['SID'], r['source']
            def load(key):
                def file(path, trial):
                    return (path / f'{model}-{trial}-{key}{sid}.csv').read_bytes()
                raw=file(observer,1)
                assert raw==file(observer,2)
                if key=='z':
                    return np.loadtxt(raw.splitlines(),delimiter=',').T
                assert raw==file(measured,1)
                assert raw==file(measured,2)
                if key!='d':
                    assert raw==file(baseline,1)==file(baseline,2)
                return np.loadtxt(raw.splitlines(),delimiter=',').T
            t,x=load('x')
            u,y=load('y')
            v,d=load('d')
            assert np.array_equal(t,u) and t[0]==0 and t[-1]==1
            assert np.all(np.isin(x,[0,1])) and np.all(np.isin(d,[0,1]))
            assert np.all(np.diff(t)>=0) and np.all(np.diff(v)>=0) and v[0]==0
            held=d if np.array_equal(t,v) else d[np.searchsorted(v,t,side='right')-1]
            assert np.array_equal(np.diff(y),held[:-1]) and y[0]==0, (model,sid,len(v),len(t))
            rises=np.diff(x,prepend=0)>0
            w,z=load('z')
            assert np.array_equal(w,t) and np.array_equal(z,np.cumsum(rises)),(model,sid)
            count=int(sum(rises & (t<1)))
            matches=[a for a in comp if int(a['series'][:3])==num and a['cell']==source]
            if matches:
                assert all(int(a['matlab_count'])==count for a in matches)
            else:
                assert source=='Two-output Pulse Generator'
            records.append([model,sid,source,len(t),len(v),count,int(rises[-1]),int(y[-1]),int(z[-1]),
                            int(sum((held[:-1]>0)&~rises[:-1])),int(sum((held[:-1]==0)&rises[:-1])),len(matches)])
            target=root/folder/'Counters'
            target.mkdir(exist_ok=True)
            with (target/f'{num}-{sid}.csv.gz').open('wb') as f:
                with gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as stream:
                    np.savetxt(stream,np.column_stack((t,x,held,y,z)),delimiter=',',fmt='%.17g',
                               header='s,input,detect_held,memory,observer',comments='')
    table(folder+'Network-Counters','model SID source samples detector_samples rises_before_1s rise_final reading observer extra missed matched_rows',records)
    print(len(records),sum(r[-1] for r in records))
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
