"""Reproduce the 2022 grid and the N05 loop with updated TC setters."""
from midpoint import out,batches,prepare,trace,capture,exe,Path,np,sys,digest,csv
from history import write
from native_iteration_reload import relocate,ordered_hash,checksum,read_rows
from profile_full import dest,decode,sample,cells
from synapse_timing import sha

def regression(base,previous):
    results=[]
    version=digest(exe)
    with (out/'Repeat.csv').open(encoding='utf-8-sig',newline='') as f:
        recorded={(int(x['stage']),x['group'],x['case'],int(x['Hz']),x['trial']):x['sha256_numeric'] for x in csv.DictReader(f)}
    for stage,hz in [(4,8000),(4,32000)]:
        for b in batches:
            group=b['group']
            folder=base/group/str(hz)
            assert not folder.exists()
            prepare(folder,b,hz,stage)
            capture(exe,folder,round(hz*b['stop_s']))
            for case in b['cases']:
                uid=case['id']
                old=np.loadtxt(out/f'S{stage}/{group}-{uid}-{hz}.csv.gz',delimiter=',',skiprows=1)
                data=trace(folder,case,hz,stage)
                assert np.array_equal(old,data),(uid,hz)
                sig=sha(data.tobytes())
                assert {recorded[stage,group,uid,hz,k] for k in ('1','2')}=={sig}
                results.append([group,uid,hz,len(data),data.shape[1],sig,version])
            print(group,hz,flush=True)
    assert len(results)==72
    for hz in (8000,16000,32000):
        row,=[r for r in read_rows(dest/'Runs.csv') if r['Hz']==str(hz) and r['repeat']=='2']
        source=previous/str(hz)/'2'
        folder=base/'N05'/str(hz)
        assert digest(source/'trace.tsv')==row['trace_sha256']
        relocate(source,folder)
        data=capture(exe,folder,int(row['ticks']),in_memory=True)
        assert checksum(data)==row['arrays_sha256'] and len(data)==31
        assert ordered_hash(source/'trace.tsv',folder/'trace.tsv')[0]==row['trace_sha256']
        assert np.array_equal(sample(data,'Renshaw'),np.column_stack([data['ReturnLevel.Output'],data['ReturnTimes.Output']]))
        assert [tuple(map(len,decode(sample(data,k),hz))) for k in cells]==[(734,734),(2208,2207)]
        results.append(['N05','feedback',hz,row['ticks'],len(data),checksum(data),version])
        print('N05',hz,flush=True)
    for log in base.rglob('console.log'):
        assert not any(line.startswith(b'E') for line in log.read_bytes().splitlines()),log
    write('Timing-Compatibility','group case Hz ticks arrays_or_columns unchanged_sha256 exe_sha256',results)

if __name__=='__main__':regression(*[Path(s).resolve() for s in sys.argv[1:]])
