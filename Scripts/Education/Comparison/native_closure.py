"""Close N05 at finer resolution with the same two independent UNet schedules."""
from native_forced import (drive,Path,np,sys,digest,exe,checksum,table,json,cells,assess,
                           stats,sample,decode,write_spikes,check_input,protocol,mat)
from native_edges import prepare_case,capture,folder,directory
from native import read

target=folder/'Closure'
report=directory+'/Closure'
group='Y2021T200K2'

def settings(hz):
    plans=json.loads(protocol.read_text(encoding='utf8'))['batches']
    plan,=[b for b in plans if b['group']==group and b['hz']==[32000]]
    assert plan['return_ksi']==2 and plan['period_ms']==20
    return dict(plan,hz=[hz])

def run(base,hz):
    plan=settings(hz)
    binary=digest(exe)
    runs=[]
    def measure(mode,tag,wave=None):
        d=base/str(hz)/mode/tag
        marker=d/'checked.json'
        mean=mode=='mean'
        if marker.is_file():
            with np.load(d/'states.npz') as data:q=dict(data)
        else:
            if d.exists():raise FileExistsError(d)
            if wave is None:
                prepare_case(d,plan,hz,'mean' if mean else 'both')
                q=capture(exe,d,hz,in_memory=True)
            else:
                q=drive(d,plan,hz,wave,mean_return=mean,mean_forward=mean)
            np.savez_compressed(d/'states.npz',**q)
        assert check_input(q,plan,hz)==43
        assert np.array_equal(q['tick'][:,0],np.arange(hz))
        for filename in ['Model_00.xml','Parameters_00.xml']:
            doc=read(d/filename)
            for dst in ['NMotor.Dendrite1_3.InhSynapse1','NRenshaw.Soma1.ExcSynapse1']:
                node=doc.find('Model/Components/'+dst.replace('.','/Components/'))
                assert int(node.findtext('Parameters/UseMeanConductance'))==int(mean)
        for k in cells:decode(sample(q,k),hz)
        result=sample(q,'Renshaw')
        first=changed=entered=''
        if wave is not None:
            assert len(q)==31
            actual=np.column_stack([q['ReturnLevel.Output'],q['ReturnTimes.Output']])
            assert np.array_equal(actual,wave)
            diff=np.flatnonzero(np.any(wave!=result,axis=1))
            changed=len(diff)
            first=int(diff[0]) if changed else ''
            entered=checksum({'return':wave})
        else:assert len(q)==29
        row=[hz,mode,tag,changed,first,entered,checksum({'return':result}),binary,
             checksum(q),digest(d/'trace.tsv'),digest(d/'Model_00.xml'),digest(d/'Parameters_00.xml')]
        if marker.exists():assert row==json.loads(marker.read_text())
        else:marker.write_text(json.dumps(row))
        runs.append(row)
        print(hz,mode,tag,changed,first,flush=True)
        return q,result,changed
    for mode in ('middle','mean'):
        prior,feedback,_=measure(mode,'direct')
        measure(mode,'direct-repeat')
        assert runs[-1][8:]==runs[-2][8:]
        delayed=np.vstack([[0.,-1.,-1.],feedback[:-1]])
        control,_,_=measure(mode,'delay',delayed)
        assert all(np.array_equal(v,control[k]) for k,v in prior.items())
        if mode=='middle':seed=feedback
        wave=seed
        for n in range(1,81):
            q,wave,bad=measure(mode,str(n),wave)
            if n>1:assert runs[-1][5]==runs[-2][6]
            if not bad:break
        else:raise RuntimeError('No fixed point after 80 passes')
        _,_,bad=measure(mode,'repeat',wave)
        assert not bad and runs[-1][5:10]==runs[-2][5:10]
    return runs

def analyze(base,src,hz,runs):
    references={batch:ev for batch,name,ev in mat(src) if name==group}
    assert set(references)=={'newlong','n05precision'}
    results=[];spikes=[]
    for mode in ('middle','mean'):
        for tag in ('direct','repeat'):
            with np.load(base/str(hz)/mode/tag/'states.npz') as q:
                for k in cells:
                    on,off=decode(sample(q,k),hz)
                    for i,t in enumerate(on):
                        spikes.append([group,hz,k,mode+'-'+tag,i+1,t,off[i] if i<len(off) else ''])
                    for ref,ev in references.items():
                        m=assess(ev[k][::2],on,.15,1.)
                        results.append([ref,hz,mode,tag,k,*m])
                        print(ref,hz,mode,tag,k,m[:2],m[8:10],flush=True)
    table(report+f'/Runs-{hz}','Hz mode step changed first_tick input_sha256 output_sha256 exe_sha256 arrays_sha256 trace_sha256 model_sha256 parameters_sha256',runs)
    table(report+f'/Comparison-{hz}','batch Hz mode step cell '+stats,results)
    write_spikes(spikes,target/f'Spikes-{hz}.csv.gz')

if __name__=='__main__':
    dest,source=[Path(p).resolve() for p in sys.argv[1:3]]
    rate=int(sys.argv[3])
    analyze(dest,source,rate,run(dest,rate))
