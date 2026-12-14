"""Default TimeConstant=0 must leave all 36 existing S4 traces unchanged."""
from midpoint import out,batches,prepare,trace,capture,exe,table,Path,np,sys,digest

def run(base):
    records=[]
    sha=digest(exe)
    for hz in [8000,32000]:
        for b in batches:
            group=b['group']
            folder=base/group/str(hz)
            assert not folder.exists()
            prepare(folder,b,hz,4)
            capture(exe,folder,round(hz*b['stop_s']))
            for c in b['cases']:
                uid=c['id']
                previous=np.loadtxt(out/f'S4/{group}-{uid}-{hz}.csv.gz',delimiter=',',skiprows=1)
                result=trace(folder,c,hz,4)
                assert np.array_equal(previous,result),(uid,hz)
                records.append([group,uid,hz,len(result),result.shape[1],sha,'identical'])
            print(group,hz,flush=True)
    assert len(records)==72
    table('Results/Inertia/Instantaneous','group cell Hz steps columns console_sha256 status',records)

if __name__=='__main__':run(Path(sys.argv[1]).resolve())
