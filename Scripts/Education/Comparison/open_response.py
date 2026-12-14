"""One-way N05 connection. Compare live and frozen presynaptic trains."""
import csv,gzip,hashlib,subprocess
from frame_results import assess,cut,read_rows,signal,original,out,label,protocol,table,json,np,Path,sys,digest
from replay_cell import spec
from matlab_results import Run,store,dest
from coupled_cells import sha

folder=out/'Coupled/Open35'
directory=label+'/Coupled/Open35'
group='Y2021T350K0'
key='016-B_T350_open_long-0'
rates=[32000,64000,128000,256000,512000,1024000]
labels=['Motor','Renshaw']
stats='count1 count2 first1_ms first2_ms delta_first_ms frequency1_Hz frequency2_Hz error_pct paired_0p25ms max_indexed_ms rms_indexed_ms first_bad_index bad1_ms bad2_ms pass_events'
def matlab(base):
    old=Run(base/'n05precision/016','B_T350_open_long',0)
    sim=Run(base/'n05tol11/016',old.mode,0)
    sim.key+='-tol11'
    assert old.ports==sim.ports
    lib='NeuroMatlab/NeuroModelerLibrary.mdl'
    assert digest(sim.base.parent/lib)==digest(old.base.parent/lib)
    records=sim.verify()
    assert len(records)==6 and all(q[-1] for q in records)
    for row in records:
        f=sim.folders[0]/(row[1]+'.csv')
        store(f,dest/'Signals'/sim.key/(f.name+'.gz'))
    settings=[]
    for rep,(a,b) in enumerate(zip(old.folders,sim.folders),1):
        for file in ['masks.csv','treatment.csv']:assert digest(a/file)==digest(b/file)
        previous,=read_rows(a/'settings.csv');now,=read_rows(b/'settings.csv')
        assert previous['RelTol']=='1e-9' and dict(previous,RelTol='1e-11')==now
        settings.append([sim.key,rep,now['Version'],now['RelTol'],now['Solver'],now['Metadata'],
                         digest(b/'masks.csv'),digest(b/'treatment.csv'),digest(sim.base.parent/lib)])
    table('MATLAB/Direct/Open35-Repeat','series signal bytes first_sha256 second_sha256 identical',records)
    table('MATLAB/Direct/Open35-Solver','series repeat version reltol solver metadata masks_sha256 treatment_sha256 library_sha256',settings)

def inputs():
    data={'ode7':original(key)}
    for tol,tag in [(9,'Precision'),(11,'Open35')]:
        code=key+f'-tol{tol}'
        raw={}
        for row in read_rows(dest/(tag+'-Repeat.csv')):
            if row['series']!=code:continue
            port,=[p for p in read_rows(dest/'Ports/016/ports.csv') if p['key']==row['signal']]
            if port['port']!='1':continue
            with gzip.open(dest/'Signals'/code/(row['signal']+'.csv.gz')) as f:
                assert hashlib.file_digest(f,'sha256').hexdigest()==row['first_sha256']==row['second_sha256']
                f.seek(0)
                t,v=np.loadtxt(f,delimiter=',').T
                assert t[-1]==14.5 and np.isfinite(t).all() and np.all(np.diff(t)>=0.)
            raw[port['block'].partition('/')[2].strip()]=signal(t,v)
        assert len(raw)==5
        data[f'ode{tol}']=raw
    observed=[]
    for source,raw in data.items():
        for edge,x,delay in zip(['rise','fall'],raw['Two-output Pulse Generator'],[0.,.001]):
            z=cut(x,.15,14.5)
            expected=(150+np.arange(410)*35)*.001+delay
            assert len(z)==410 and max(abs(z-expected))<1e-9
            assert np.all(abs(x[len(z):]-14.5)<1e-11)
            observed.append([source,edge,len(x),len(z),max(abs(z-expected)),z[0],z[-1]])
        for port in ['Size3 Cell','Simple Cell']:
            for p,q in zip(raw[port],raw[port+'1']):assert np.array_equal(p,q)
    table(directory+'/Inputs','source edge raw active max_difference_s first_s last_s',observed)
    return {name:{uid:r[k] for uid,k in zip(labels,['Size3 Cell','Simple Cell'])} for name,r in data.items()}

def block():
    batch,=[b for b in json.loads(protocol.read_text(encoding='utf-8'))['batches']
            if b['group']==group and b['hz']==[32000]]
    assert batch['period_ms']==35 and batch['return_ksi']==0 and batch['stop_s']==14.5
    return batch

def drive(timing,hz):
    edges=[]
    for series,value in zip(timing,[1,0]):
        for t in series:
            k=int(t*hz)
            edges.append([k,(t*hz-k)/hz,value])
    return sorted(edges)

def read_output(payload,hz):
    states=[];raw={'Motor':[],'Renshaw':[]}
    for line in payload.decode('ascii').splitlines():
        tag,*fields=line.split()
        if tag=='S':states.append(list(map(float,fields)))
        else:
            assert tag in ('M','R')
            a,b,c=fields
            raw['Motor' if tag=='M' else 'Renshaw'].append([int(a),float(b),int(c)])
    x=np.array(states)
    assert x.shape==(14500,7) and np.isfinite(x).all() and np.array_equal(x[:,0],np.arange(1,14501))
    result={}
    for uid,q in raw.items():
        a=np.array(q)
        assert np.all(a[:,1]>=0.) and np.all(a[:,1]<=1./hz+1e-16)
        assert np.array_equal(a[:,2],1-np.arange(len(a))%2)
        t=a[:,0]/hz+a[:,1]
        assert np.all(np.diff(t)>0.) and t[0]>=.15 and t[-1]<14.5
        result[uid]=(t[::2],t[1::2])
    return result,raw,x

def run(base,exe):
    base.mkdir(exist_ok=True,parents=True)
    filehash=digest(exe)
    batch=block()
    args=[int(v) if type(v)==bool else v for uid in labels for v in spec(batch,uid)]
    sources=inputs()
    manifest=[]
    def compute(mode,hz,edges):
        data=(' '.join(map(str,[hz,35*(hz//1000),round(14.5*hz),len(edges),*args]))+'\n'
              +''.join(' '.join(map(str,e))+'\n' for e in edges)).encode('ascii')
        prefix=base/f'{mode}-{hz}'
        marker=prefix.with_suffix('.json')
        path=prefix.with_suffix('.txt.gz')
        if marker.is_file():
            first,second,request,program=json.loads(marker.read_text())
            with gzip.open(path) as f:reply=f.read()
            assert request==sha(data) and program==filehash and sha(reply)==first==second
        else:
            reply=subprocess.check_output([str(exe)],input=data)
            repeat=subprocess.check_output([str(exe)],input=data)
            assert reply==repeat
            first=sha(reply);second=sha(repeat)
            path.write_bytes(gzip.compress(reply,compresslevel=5,mtime=0))
            marker.write_text(json.dumps([first,second,sha(data),filehash]))
        result,raw,x=read_output(reply,hz)
        if edges:assert raw['Motor']==edges
        print(mode,hz,len(result['Renshaw'][0]),flush=True)
        manifest.append([mode,hz,len(edges),sha(data),filehash,first,second,digest(path)])
        return result,raw
    for hz in rates:
        live,edges=compute('live',hz,[])
        copy,_=compute('identical',hz,edges['Motor'])
        for uid in labels:
            assert all(np.array_equal(a,b) for a,b in zip(live[uid],copy[uid]))
        frozen=drive(sources['ode11']['Motor'],hz)
        compute('ode11',hz,frozen)
    for source in ['ode7','ode9']:
        compute(source,128000,drive(sources[source]['Motor'],128000))
    # Shift just the first motor onset. No changes to the common generator
    # or to later motor edges. Keep this sensitivity test out of the fit.
    for sign,name in [(-1,'early'),(1,'late')]:
        for power in [7,9,11,13]:
            timing=[arr.copy() for arr in sources['ode11']['Motor']]
            timing[0][0]+=sign*10.**(-power)
            compute(name+str(power),128000,drive(timing,128000))
    assert len(manifest)==28
    table(directory+'/Repeat','mode Hz replay_edges input_sha256 exe_sha256 first_sha256 second_sha256 archive_sha256',manifest)

if __name__=='__main__':
    if len(sys.argv)==2:matlab(Path(sys.argv[1]));inputs()
    else:run(Path(sys.argv[1]),Path(sys.argv[2]).resolve())
