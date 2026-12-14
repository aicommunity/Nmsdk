"""One-way and isolated responses of native N05 cells on the original MAT timings."""
from native_iteration import (Path,sys,exe,digest,drive,checksum,table,np,json,assess,cells,
                              stats,write_spikes,folder,directory)
from recurrent_frame import protocol,check_input,root
from native import read
from frame_results import read_rows,cut
import struct
from collections import defaultdict

target=folder/'Forced'
report=directory+'/Forced'
specification=json.loads((target/'Protocol.json').read_text(encoding='utf8'))
names={k:v['group'] for k,v in specification['series'].items()}
series={k:v['archive_key'] for k,v in specification['series'].items()}
assert root/specification['parent']==protocol and specification['repeat']==2
assert [specification[k] for k in ('start_s','stop_s_exclusive','period_s','pulse_s','match_s')]==[.15,1.,.02,.001,.00025]

def mat(base,stop=1.):
    assert 0<stop<=14.5
    records=defaultdict(list)
    for r in read_rows(base/'return-bits.csv'):
        value=float(r['time_s'])
        assert struct.pack('>d',value).hex()==r['bits']
        records[r['batch'],r['signal']].append((value,int(r['level'])))
    assert len(records)==15
    index={r['series']:r for r in read_rows(root/'MATLAB/Direct/Archive-Index.csv')}
    for batch,name in names.items():
        record=index[series[batch]]
        for k in ('run1','run2'):
            assert digest(base/record[k])==record[k+'_sha256']
        ports=read_rows(base/batch/series[batch][:3]/'ports.csv')
        signals={}
        for port in ports:
            code=batch,port['key']
            if code not in records:continue
            entries=records[code]
            assert all(t>0 and level==1-j%2 for j,(t,level) in enumerate(entries))
            times=np.array([t for t,_ in entries])
            assert np.all(np.diff(times)>0)
            signals[port['block'].split('/')[-1]]=times
        assert len(signals)==5
        stim=signals['Two-output Pulse Generator']
        assert np.max(abs(stim[::2]-np.arange(.15,14.5,.02)))<1e-10
        assert np.max(abs(stim[1::2]-stim[::2]-.001))<1e-10
        suffix='1' if name.endswith('K1') else ''
        yield batch,name,{k:cut(signals[p+suffix],0,stop) for k,p in zip(cells,['Size3 Cell','Simple Cell'])}

def make_signal(times,hz):
    ticks=(times*hz).astype(int)
    offsets=times-ticks/hz
    assert np.all((offsets>=0)&(offsets<1/hz))
    a=np.full((hz,3),-1.)
    a[:,0]=0.
    for i,(tick,offset) in enumerate(zip(ticks,offsets)):
        assert a[tick,1+i%2]<0
        a[tick,1+i%2]=offset
        a[tick,0]+=1-2*(i%2)
    a[:,0]=a[:,0].cumsum()
    assert np.all((a[:,0]==0)|(a[:,0]==1))
    return a

def sample(data,cell):
    tag='N'+cell+'.LTZone.'
    return np.column_stack([data[tag+'Output'],data[tag+'SwitchOffset']])

def decode(wave,hz):
    v,a,z=wave.T
    assert np.array_equal(np.diff(v,prepend=0.),(a>=0).astype(int)-(z>=0).astype(int))
    def timestamp(q):return np.flatnonzero(q>=0)/hz+q[q>=0]
    on,off=timestamp(a),timestamp(z)
    assert len(off)<=len(on)<=len(off)+1
    assert np.all(on[:len(off)]<off) and np.all(off[:len(on)-1]<on[1:])
    return on,off

def jobs(src):
    plan=json.loads(protocol.read_text(encoding='utf8'))['batches']
    for batch,name,events in mat(src):
        for hz in specification['series'][batch]['hz']:
            b,=[x for x in plan if x['group']==name and x['hz']==[min(hz,32000)]]
            b=dict(b,hz=[hz])
            waves={k:make_signal(x,hz) for k,x in events.items()}
            for k,t in events.items():
                for j,edges in enumerate(decode(waves[k],hz)):assert np.array_equal(edges,t[j::2])
            yield batch,name,b,hz,events,waves

def run(dest,src,prior):
    version=digest(exe)
    runs=[];measures=[];spikes=[]
    for batch,name,b,hz,events,waves in jobs(src):
        modes=['middle','mean']
        if batch!='n05precision':modes.insert(0,'self')
        if batch=='n05precision' and hz>=32000:modes.extend(['chain','chain-return','chain-forward','chain-both'])
        for mode in modes:
            feedback=waves['Renshaw']
            forward=waves['Motor']
            if mode=='self':
                prev=prior/name/str(hz)/'repeat/states.npz'
                with np.load(prev) as p:feedback,forward=sample(p,'Renshaw'),sample(p,'Motor')
            src_return,src_forward,r,f=specification['profiles'][mode]
            assert src_return==('PulseLib replay' if mode=='self' else 'MATLAB')
            if src_forward=='PulseLib':forward=None
            for rep in [1,2]:
                path=dest/batch/str(hz)/mode/str(rep)
                marker=path/'checked.json'
                if marker.exists():
                    with np.load(path/'states.npz') as data:q=dict(data)
                else:
                    if path.exists():raise FileExistsError(path)
                    q=drive(path,b,hz,feedback,forward=forward,mean_return=r,mean_forward=f)
                    np.savez_compressed(path/'states.npz',**q)
                for cfg in ['Model_00.xml','Parameters_00.xml']:
                    doc=read(path/cfg)
                    for key,expected in [('NMotor.Dendrite1_3.InhSynapse1',r),('NRenshaw.Soma1.ExcSynapse1',f)]:
                        node=doc.find('Model/Components/'+key.replace('.','/Components/'))
                        assert int(node.findtext('Parameters/UseMeanConductance'))==int(expected)
                assert check_input(q,b,hz)==43
                for field,v in [('Return',feedback),('Forward',forward)]:
                    if v is not None:
                        assert np.array_equal(np.column_stack([q[field+'Level.Output'],q[field+'Times.Output']]),v)
                if mode=='self':
                    with np.load(prev) as p:
                        assert len(p)==31 and all(np.array_equal(q[k],p[k]) for k in p)
                stamp=[batch,hz,mode,rep,version,checksum(q),digest(path/'trace.tsv'),digest(path/'Model_00.xml'),digest(path/'Parameters_00.xml')]
                if marker.exists():assert stamp==json.loads(marker.read_text())
                else:marker.write_text(json.dumps(stamp))
                runs.append(stamp)
                if rep==2:
                    assert stamp[4:7]==runs[-2][4:7]
                    continue
                for k in cells:
                    on,off=decode(sample(q,k),hz)
                    metrics=assess(events[k][::2],on,.15,1.)
                    measures.append([batch,hz,mode,k,*metrics])
                    print(batch,hz,mode,k,*metrics[:2],metrics[8],metrics[9],flush=True)
                    for i,t in enumerate(on):spikes.append([batch,hz,k,mode,i+1,t,off[i] if i<len(off) else ''])
    assert len(runs)==52 and len(measures)==52
    target.mkdir(exist_ok=True,parents=True)
    table(report+'/Runs','batch Hz mode repeat exe_sha256 arrays_sha256 trace_sha256 model_sha256 parameters_sha256',runs)
    table(report+'/Comparison','batch Hz mode cell '+stats,measures)
    write_spikes(spikes,target/'Spikes.csv.gz')

if __name__=='__main__':run(*[Path(p).resolve() for p in sys.argv[1:]])
