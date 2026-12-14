"""Independent PulseLib profile channels on the N05 network. One console process per pass."""
from closure_analysis import source
from native_closure import (settings,Path,sys,digest,checksum,table,np,group,folder,directory,
    cells,decode,sample,assess,stats,mat,write_spikes,exe,drive,json,check_input)
from native_forced import make_signal,read_rows
from native import setp,read

report=directory+'/Profile'
target=folder/'Profile'
stages=('curve','filter','full')

def configure(comp,stage):
    assert stage in stages
    def channel(mem,typ,component):
        key=typ+'Channel'
        setp(mem,**{key+'ClassName':component})
        mem.find('Components/'+key).set('Class',component)
    for name in ('NMotor','NRenshaw'):
        cell=comp.find(name)
        motor=name=='NMotor'
        mem=cell.find('Components/'+('Dendrite1_3' if motor else 'Soma1'))
        setp(mem,SynapseClassName='NPulseSynapseProfile')
        for typ in ('Exc','Inh'):
            mem.find('Components/'+typ+'Synapse1').set('Class','NPulseSynapseProfile')
            if motor or typ=='Exc':channel(mem,typ,'NPulseChannelProfile')
        if stage in ('filter','full'):
            setp(cell,LTZoneClassName='NPulseLTZoneProfile')
            cell.find('Components/LTZone').set('Class','NPulseLTZoneProfile')
    if stage=='full':
        for name in ('Dendrite1_2','Dendrite1_1','Soma1'):
            mem=comp.find('NMotor/Components/'+name)
            for typ in ('Exc','Inh'):channel(mem,typ,'NPulseChannelCascade')

def measure(base,src,hz,stage,forced=False):
    refs={tag:sig for tag,g,sig in mat(src) if g==group}
    assert set(refs)=={'newlong','n05precision'}
    key=stage+('-forced' if forced else '-loop')
    plan=settings(hz)
    if forced:wave=make_signal(refs['n05precision']['Renshaw'],hz)
    else:
        path,expected=source(max(hz,32000),'middle-direct')
        with np.load(path) as a:
            assert checksum(a)==expected
            wave=sample(a,'Renshaw')
            if hz<32000:
                # The same archived native seed for every grid. Only
                # split absolute times into tick and offset again.
                on,off=decode(wave,32000)
                wave=make_signal(np.sort(np.r_[on,off]),hz)
    rows=[];spikes=[];pairs=[]
    binary=digest(exe)
    def run(tag,wave):
        d=base/str(hz)/key/tag
        marker=d/'checked.json'
        if marker.is_file():
            with np.load(d/'states.npz') as data:q=dict(data)
        else:
            if d.exists():raise FileExistsError(d)
            q=drive(d,plan,hz,wave,mean_return=True,mean_forward=True,configure=lambda comp:configure(comp,stage))
            np.savez_compressed(d/'states.npz',**q)
        assert not any(line.startswith(b'E') for line in (d/'console.log').read_bytes().splitlines()),d
        assert np.array_equal(np.column_stack([q['ReturnLevel.Output'],q['ReturnTimes.Output']]),wave)
        assert len(q)==31 and check_input(q,plan,hz)==43
        for file in ('Model_00.xml','Parameters_00.xml'):
            doc=read(d/file)
            for cls,count in [('NPulseChannelProfile',3),('NPulseSynapseProfile',4),('NPulseChannelCascade',6*(stage=='full')),
                              ('NPulseLTZoneProfile',2*(stage!='curve'))]:
                assert len(doc.findall(f'.//*[@Class="{cls}"]'))==count,(cls,file)
        for k in ('NMotor.Dendrite1_3','NMotor.Soma1','NRenshaw.Soma1'):
            assert q[k+'.ExcChannel.Output'].min()<-.99 and q[k+'.InhChannel.Output'].max()>.99,k
        for k in cells:decode(sample(q,k),hz)
        result=sample(q,'Renshaw')
        diff=np.flatnonzero(np.any(wave!=result,axis=1))
        row=[hz,key,tag,len(diff),int(diff[0]) if len(diff) else '',checksum({'return':wave}),
             checksum({'return':result}),binary,checksum(q),digest(d/'trace.tsv'),digest(d/'Model_00.xml'),digest(d/'Parameters_00.xml')]
        if marker.is_file():assert row==json.loads(marker.read_text())
        else:marker.write_text(json.dumps(row))
        rows.append(row)
        print(hz,key,tag,*row[3:5],flush=True)
        return q,result,len(diff)
    for i in range(1,81):
        q,returned,changes=run(str(i),wave)
        if forced or not changes:break
        wave=returned
    else:raise RuntimeError('No fixed point')
    q,_,_=run('repeat',wave)
    assert rows[-1][3:10]==rows[-2][3:10]
    for k in cells:
        on,off=decode(sample(q,k),hz)
        for i,t in enumerate(on):spikes.append([group,hz,k,key,i+1,t,off[i] if i<len(off) else ''])
        for tag,ev in refs.items():
            first=assess(ev[k][::2],on,.15,1.)
            last=assess(ev[k][1::2],off,.15,1.)
            pairs.append([hz,key,tag,k,*first,last[0],last[1],last[8],last[9]])
            print(k,tag,first[1],first[8],first[9],last[8],flush=True)
    label=report+f'/{hz}-{key}/'
    table(label+'Runs','Hz mode step changed first_tick input_sha256 output_sha256 exe_sha256 arrays_sha256 trace_sha256 model_sha256 parameters_sha256',rows)
    table(label+'Comparison','Hz mode batch cell '+stats+' ends1 ends2 paired_ends max_ends_ms',pairs)
    write_spikes(spikes,target/f'{hz}-{key}/Spikes.csv.gz')

if __name__=='__main__':
    dest,src=[Path(p).resolve() for p in sys.argv[1:3]]
    for job in sys.argv[3:]:
        rate,stage,mode=job.split('-')
        assert mode in ('forced','loop')
        measure(dest,src,int(rate),stage,mode=='forced')
