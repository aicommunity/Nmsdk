"""Require simultaneous agreement in all three pairs for the 2022 S4 replay."""
import gzip
from midpoint_results import Path, readrows, out, process, hashlib, np, table


def archive(folder):
    import shutil
    base=out/'Dense'
    target=base/'Relay'
    ports=readrows(folder/'ports.csv')
    original=readrows(base/'ports.csv')
    assert len(ports)==73 and all(r in ports for r in original)
    assert len({r['key'] for r in ports})==73
    target.mkdir(exist_ok=True)
    records=[]
    for r in ports:
        key=r['key']
        a,b=[(folder/f'{i}-{key}.csv').read_bytes() for i in [1,2]]
        assert a==b,key
        if r in original:
            assert a==gzip.decompress((base/(key+'.csv.gz')).read_bytes()),key
        else:
            assert r['port']=='3'
            (target/(key+'.csv.gz')).write_bytes(gzip.compress(a,mtime=0))
        records.append([key,len(a.splitlines()),hashlib.sha256(a).hexdigest()])
    shutil.copyfile(folder/'ports.csv',target/'ports.csv')
    table('Results/Midpoint/Dense/Relay/Repeat','key samples sha256',records)


class Dense:
    mode='B_matrix'
    key='dense'
    def __init__(self):
        folder=out/'Dense'
        self.ports=readrows(folder/'Relay/ports.csv')
        hashes={r['key']:r for r in readrows(folder/'Relay/Repeat.csv')}
        self.values={}
        for port in self.ports:
            key=port['key']
            location=folder/'Relay' if port['port']=='3' else folder
            data=gzip.decompress((location/(key+'.csv.gz')).read_bytes())
            assert hashlib.sha256(data).hexdigest()==hashes[key]['sha256']
            a=np.loadtxt(data.splitlines(),delimiter=',')
            assert a.shape==(int(hashes[key]['samples']),2) and np.isfinite(a).all()
            self.values[port['block'].partition('/')[2].strip(),int(port['port'])]=a.T
        assert len(self.values)==len(hashes)==73
        passive=[signal for (name,k),signal in self.values.items()
                 if k==3 and name.startswith(('Fig6_','Fig7_'))]
        assert len(passive)==26 and all(not np.any(x[1]) for x in passive)

    def read(self,name,port=1):
        return self.values[name,port]


def assess(left,right):
    # Each tuple is pre-count, count, peak, first onset and mean frequency.
    pre,n,v,t,f=left
    pre2,n2,v2,t2,f2=right
    dv=abs(v-v2)
    dt=abs(t-t2) if n and n2 else None
    df=100*abs(f2-f)/f if n>1 and n2>1 else None
    ok=(pre==pre2 and n==n2 and dv<=.0005 and (not n or dt<=.25)
        and (n<=1 or df<=1))
    return [pre,pre2,n,n2,dv,dt,df,bool(ok)]


def main():
    dense=Dense()
    replay=readrows(out/'Replay2022.csv')
    hashes={(r['group'],r['cell'],int(r['Hz']),int(r['trial'])):r for r in replay}
    assert len(hashes)==len(replay)==360
    waves={(r['group'],r['cell'],int(r['Hz']),r['pair']):r
           for r in readrows(out/'Dense/Waveforms.csv') if r['solver_grid']=='dense'}
    assert len(waves)==324
    rows=[]
    summary=[]
    for hz in [2000,4000,8000,16000,32000]:
        pairs=[]
        process(dense,[],pairs,[],'Midpoint/S4',hz)
        assert len(pairs)==72
        results=[]
        for i in range(0,len(pairs),2):
            p,a=pairs[i:i+2]
            assert p[:4]==a[:4] and p[4]=='PulseLib' and a[4]=='NArticleNeuron'
            _,group,cell,_=p[:4]
            key=(group,cell,hz)
            x=np.loadtxt(out/f'S4/{group}-{cell}-{hz}.csv.gz',delimiter=',',skiprows=1)
            for trial in [1,2]:
                r=hashes.pop((*key,trial))
                assert r['archive_sha256']==r['current_sha256']==hashlib.sha256(x.tobytes()).hexdigest()
            m=(p[7],p[9],p[17],p[11],p[14])
            def cpp(z):return z[8],z[10],z[18],z[12],z[15]
            cut=(x[:,1]>1e-8)&(x[:,1]<=100+1e-8)
            assert cut.sum()==hz//10
            diff=abs(x[cut,3]-x[cut,5])
            checks=[]
            for tag,left,right,err in [('MP',m,cpp(p),p[21]),('MA',m,cpp(a),a[21]),
                                       ('PA',cpp(p),cpp(a),diff.max())]:
                score=assess(left,right)
                if tag!='PA':
                    z=p if tag=='MP' else a
                    assert score[-1]==bool(z[-1] and z[7]==z[8])
                if hz>=8000:
                    old=waves.pop((*key,tag))
                    assert np.isclose(err,float(old['maximum_au']),rtol=0,atol=1e-14)
                rows.append([*key,tag,*score,err,err<=.0005])
                checks.append((score[-1],err<=.0005))
            results.append([all(r[0] for r in checks),all(r[1] for r in checks)])
        passed=np.array(results)
        summary.append([hz,len(results),*passed.sum(axis=0),passed.all(axis=1).sum()])
        print(summary[-1])
    assert not hashes and not waves
    table('Results/Midpoint/Dense/Pairs','group cell Hz pair prior_left prior_right count_left count_right peak_abs_au latency_abs_ms frequency_abs_pct response_pass waveform_max_au waveform_pass',rows)
    table('Results/Midpoint/Dense/Pairs-Summary','Hz cases response waveform both',summary)


if __name__=='__main__':
    import sys
    if len(sys.argv)>1:archive(Path(sys.argv[1]))
    main()
