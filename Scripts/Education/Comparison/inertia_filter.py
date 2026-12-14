"""Verify the ramp response on each event-free interval against the native soma."""
from inertia import json,protocol,out,np,Path,sys,hashlib,table

def bodies(file,b):
    with file.open(encoding='ascii') as f:
        names=f.readline().strip().split('\t')
        widths=[len(v.split()) for v in f.readline().strip().split('\t')]
    assert len(names)==len(widths)
    indices=np.cumsum([0]+widths)
    cells=[c['id'] for c in b['cases']]
    keys=[f'N{uid}.Soma1.{sign}Channel.Output' for uid in cells for sign in ['Exc','Inh']]
    data=np.loadtxt(file,skiprows=1,usecols=[indices[names.index(k)] for k in keys])
    return data[:,::2]+data[:,1::2]

def verify(folder):
    rows=[]
    for b in json.loads(protocol.read_text())['batches']:
        if b['kind']!='capacity':continue
        for hz in b['hz']:
            group=b['group']
            file=out/f'{group}-Soma-{hz}.npz'
            if folder:
                def load(rep):return bodies(folder/group/f'{hz}-{rep}'/'trace.tsv',b)
                a=load(1)
                assert np.array_equal(a,load(2))
                np.savez_compressed(file,**{c['id']:a[:,i] for i,c in enumerate(b['cases'])})
            for c in b['cases']:
                uid=c['id']
                with np.load(file) as s,np.load(out/f'{group}-{uid}-{hz}.npz') as trace:
                    x=s[uid];z=trace['filter_au']
                    assert len(x)==len(z)
                    x0=np.r_[0.,x[:-1]];z0=np.r_[0.,z[:-1]]
                    keep=(trace['on_s']<0)&(trace['off_s']<0)
                    # Explicit solution of T*y' + y = x0 + slope*t
                    # with initial value z0, evaluated at the end of one tick.
                    T=c['properties']['GeneratorTimeConstant']
                    slope=(x-x0)*hz
                    exact=x-T*slope+(z0-x0+T*slope)*np.exp(-1/(T*hz))
                    error=abs(exact[keep]-z[keep])
                    assert error.max()<1.e-12
                    rows.append([group,uid,hz,T,len(x),keep.sum(),error.max(),hashlib.sha256(x.tobytes()).hexdigest()])
    table('Results/Inertia/Filter','group cell Hz tau_s ticks event_free max_abs_error_au soma_sha256',rows)
    print(sum(r[5] for r in rows),'event-free intervals, worst error',max(r[6] for r in rows))

if __name__=='__main__':verify(Path(sys.argv[1]) if len(sys.argv)>1 else None)
