"""N05 for 14.5 s. A guessed schedule is never counted as a measurement."""
from native_profile import (settings,Path,sys,digest,checksum,table,np,group,cells,decode,sample,
    exe,drive,json,check_input,read_rows,configure,read,target,report)
import io,subprocess

grids=(8000,16000,32000)
stop=14.5
dest=target/'Full'
label=report+'/Full'

def predict(program,hz,count):
    raw=subprocess.check_output([str(program),str(hz),str(count)])
    a=np.loadtxt(io.BytesIO(raw))
    ticks=a[:,0].astype(int)
    assert a.shape[1]==8 and np.array_equal(a[:,0],ticks)
    assert np.all(np.diff(ticks)>0) and ticks[0]>=0 and ticks[-1]<count
    assert np.isin(a[:,7],[0,1]).all()
    signals={}
    for k,j in zip(cells,(1,4)):
        x=np.full((count,3),-1.)
        x[ticks,1:]=a[:,j+1:j+3]
        x[:,0]=np.cumsum((x[:,1]>=0).astype(int)-(x[:,2]>=0).astype(int))
        assert np.isin(x[:,0],[0.,1.]).all() and np.array_equal(x[ticks,0],a[:,j])
        assert np.all((x[:,1:]==-1.)|((x[:,1:]>=0)&(x[:,1:]<=1/hz)))
        decode(x,hz)
        signals[k]=x
    return raw,signals

def run(base,program,first,grids=grids):
    results=[]
    for hz in grids:
        plan=settings(hz)
        assert plan['stop_s']==stop and plan['motor_ksi']==.2 and plan['repeat']==2
        n=round(hz*stop)
        previous=read_rows(target/f'{hz}-full-loop/Runs.csv')[-1]
        assert previous['step']=='repeat' and previous['changed']=='0'
        with np.load(first/str(hz)/'full-loop/repeat/states.npz') as data:prefix=dict(data)
        assert checksum(prefix)==previous['arrays_sha256']
        for rep in (1,2):
            raw,guess=predict(program,hz,n)
            for k in cells:assert np.array_equal(sample(prefix,k),guess[k][:hz])
            wave=guess['Renshaw']
            d=base/str(hz)/str(rep)
            marker=d/'checked.json'
            if marker.exists():
                with np.load(d/'states.npz') as series:q=dict(series)
                assert raw==(d/'seed.txt').read_bytes()
            else:
                if d.exists():raise FileExistsError(d)
                q=drive(d,plan,hz,wave,mean_return=True,mean_forward=True,
                        configure=lambda c:configure(c,'full'),steps=n)
                (d/'seed.txt').write_bytes(raw)
            assert not any(line.startswith(b'E') for line in (d/'console.log').read_bytes().splitlines())
            assert len(q)==31 and set(q)==set(prefix) and check_input(q,plan,hz)==718
            assert np.array_equal(np.column_stack([q['ReturnLevel.Output'],q['ReturnTimes.Output']]),wave)
            for key,short in prefix.items():assert np.array_equal(q[key][:hz],short),key
            for k in cells:
                v=sample(q,k)
                diff=np.flatnonzero((v!=guess[k]).any(axis=1))
                assert not len(diff),(k,hz,len(diff),diff[:5])
                print(hz,rep,k,[len(x) for x in decode(v,hz)],flush=True)
            for file in ('Model_00.xml','Parameters_00.xml'):
                doc=read(d/file)
                for cls,num in [('NPulseChannelProfile',3),('NPulseSynapseProfile',4),('NPulseChannelCascade',6),
                                ('NPulseLTZoneProfile',2)]:
                    assert len(doc.findall(f'.//*[@Class="{cls}"]'))==num,(cls,file)
            row=[hz,rep,n,718,0,checksum({'return':wave}),checksum({'return':sample(q,'Renshaw')}),
                 checksum(prefix),digest(exe),digest(program),digest(d/'seed.txt'),checksum(q),digest(d/'trace.tsv'),
                 digest(d/'Model_00.xml'),digest(d/'Parameters_00.xml')]
            if marker.exists():assert row==json.loads(marker.read_text())
            else:
                np.savez_compressed(d/'states.npz',**q)
                marker.write_text(json.dumps(row))
            if rep==2:assert results[-1][2:13]==row[2:13]
            results.append(row)
    dest.mkdir(exist_ok=True,parents=True)
    table(label+'/Runs','Hz repeat ticks stimuli changed input_sha256 output_sha256 prefix_sha256 exe_sha256 seed_program_sha256 seed_sha256 arrays_sha256 trace_sha256 model_sha256 parameters_sha256',results)

if __name__=='__main__':
    if sys.argv[1]=='--reload':
        from forced_reload import replay
        base,folder,prod=[Path(p).resolve() for p in sys.argv[2:]]
        row,=[r for r in read_rows(dest/'Runs.csv') if r['Hz']=='8000' and r['repeat']=='2']
        replay(base/'8000/2',folder,prod,row,label,int(row['ticks']),['ReturnLevel','ReturnTimes'])
        for log in folder.rglob('*.log'):
            assert not any(line.startswith(b'E') for line in log.read_bytes().splitlines()),log
    else:run(*map(Path,sys.argv[1:]))
