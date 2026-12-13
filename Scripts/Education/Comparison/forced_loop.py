"""Confirm on a closed pair using an initial waveform from PulseLib only."""
from native_forced import (jobs,drive,Path,np,sys,digest,exe,checksum,table,report,target,
                           json,cells,assess,stats,sample,decode,write_spikes,check_input)

def run(dest,src,prior):
    version=digest(exe)
    runs=[];tests=[];spikes=[]
    for batch,name,b,hz,events,_ in jobs(src):
        if batch!='n05precision' or hz!=32000:continue
        # Same seed as the earlier fixed point with both midpoint synapses.
        with np.load(prior/name/f'{hz}-both-1/signals.npz') as data:
            wave=sample(data,'Renshaw')
        repeat=False
        for n in range(1,82):
            tag='repeat' if repeat else str(n)
            path=dest/str(hz)/tag
            marker=path/'checked.json'
            if marker.exists():
                with np.load(path/'states.npz') as raw:q=dict(raw)
            else:
                if path.exists():raise FileExistsError(path)
                q=drive(path,b,hz,wave,mean_return=True,mean_forward=True)
                np.savez_compressed(path/'states.npz',**q)
            other=sample(q,'Renshaw')
            entered=np.column_stack([q['ReturnLevel.Output'],q['ReturnTimes.Output']])
            assert np.array_equal(entered,wave) and check_input(q,b,hz)==43
            bad=np.flatnonzero(np.any(wave!=other,axis=1))
            stamp=[name,hz,tag,len(bad),int(bad[0]) if len(bad) else '',checksum({'return':wave}),
                   checksum({'return':other}),version,checksum(q),digest(path/'trace.tsv')]
            if marker.exists():assert stamp==json.loads(marker.read_text())
            else:marker.write_text(json.dumps(stamp))
            runs.append(stamp)
            print(tag,len(bad),stamp[4],flush=True)
            if repeat:
                assert not len(bad) and stamp[5:]==runs[-2][5:]
                break
            repeat=not len(bad)
            wave=other
        else:raise RuntimeError('No verified fixed point in 80 iterations')
        for k in cells:
            on,off=decode(sample(q,k),hz)
            for i,t in enumerate(on):spikes.append([name,hz,k,'mean-fixed',i+1,t,off[i] if i<len(off) else ''])
            for ref,group,plan,rate,output,_ in jobs(src):
                if group==name and rate==hz:
                    vals=assess(output[k][::2],on,.15,1.)
                    print(ref,k,vals[:2],vals[8:10],flush=True)
                    tests.append([ref,hz,'mean-fixed',k,*vals])
    assert len(tests)==4 and all(a[6]==b[5] for a,b in zip(runs,runs[1:]))
    table(report+'/Mean-Iterations','group Hz step changed first_tick input_sha256 output_sha256 exe_sha256 arrays_sha256 trace_sha256',runs)
    table(report+'/Mean-Loop','batch Hz mode cell '+stats,tests)
    write_spikes(spikes,target/'Mean-Spikes.csv.gz')

if __name__=='__main__':run(*[Path(p).resolve() for p in sys.argv[1:]])
