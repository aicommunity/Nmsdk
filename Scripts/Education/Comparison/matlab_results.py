"""Verify direct Simulink runs and pair actual output ports with stored C++ series."""
from campaign import csv,sys,Path,root,table,hashlib,np
import gzip, shutil

dest=root/'MATLAB/Direct'
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def store(path,target):
    target.parent.mkdir(parents=True,exist_ok=True)
    with path.open('rb') as src,target.open('wb') as fh:
        with gzip.GzipFile(filename='',fileobj=fh,mode='wb',mtime=0) as writer:
            shutil.copyfileobj(src,writer)

def events(t,x,level=.5):
    idx=np.flatnonzero((x>level)&np.r_[True,x[:-1]<=level])
    return t[idx]

class Run:
    def __init__(self,folder,mode,hz):
        self.base=folder
        self.model=(folder/'source.txt').read_text(encoding='utf-8-sig').splitlines()[0]
        self.mode=mode;self.hz=hz
        self.key=f'{folder.name}-{mode}-{hz}'
        self.folders=[folder/f'{mode}_{hz}_{rep}' for rep in [1,2]]
        self.ports=list(csv.DictReader((folder/'ports.csv').open(encoding='utf-8-sig')))
        assert all(r['key'] and r['block'] and r['port'] for r in self.ports)
    def read(self,name,port=1):
        found=[r for r in self.ports if r['block'].partition('/')[2].strip()==name and int(r['port'])==port]
        assert len(found)==1,(name,port,self.base,found)
        key=found[0]['key']
        path=self.folders[0]/(key+'.csv')
        assert digest(path)==digest(self.folders[1]/path.name)
        store(path,dest/'Signals'/self.key/(path.name+'.gz'))
        x=np.loadtxt(path,delimiter=',',ndmin=2)
        assert np.isfinite(x).all() and x.shape[1]==2 and np.all(np.diff(x[:,0])>=0)
        return x.T
    def verify(self):
        manifest=self.base/'source.txt'
        expected=manifest.read_text(encoding='utf-8-sig').splitlines()[1]
        assert digest(self.base.parent/'NeuroMatlab'/self.model)==expected
        paths=[sorted(f.glob('b*p*.csv')) for f in self.folders]
        assert paths[0] and [p.name for p in paths[0]]==[p.name for p in paths[1]], self.key
        assert all((d/'run.mat').is_file() for d in self.folders)
        observed=set(p.stem for p in paths[0])
        target=dest/'Ports'/self.base.name
        target.mkdir(exist_ok=True,parents=True)
        for f in [manifest,self.base/'ports.csv']:
            if (target/f.name).exists():assert digest(f)==digest(target/f.name)
            else:shutil.copyfile(f,target/f.name)
        results=[]
        for r in self.ports:
            key=r['key']
            if key not in observed:continue
            files=[p/(key+'.csv') for p in self.folders]
            hashes=[digest(f) for f in files]
            results.append([self.key,key,files[0].stat().st_size,*hashes,hashes[0]==hashes[1]])
        assert len(results)==len(observed)
        return results

def discover(base):
    for manifest in sorted(base.glob('*/source.txt')):
        for d in sorted(manifest.parent.glob('*_*_1')):
            if not d.is_dir():continue
            mode,hz,_=d.name.rsplit('_',2)
            yield Run(manifest.parent,mode,int(hz))

def interval(ev):
    return 1/np.diff(ev).mean() if len(ev)>1 else None
def compare(name,group,cell,source,hz,impl,mat,cpp):
    f1=interval(mat);f2=interval(cpp)
    return [name,group,cell,source,hz,impl,len(mat),len(cpp),
          mat[0]*1000 if len(mat) else None,cpp[0]*1000 if len(cpp) else None,
          (cpp[0]-mat[0])*1000 if len(cpp) and len(mat) else None,
          f1,f2,100*(f2/f1-1) if f1 and f2 else None,
          1000*max(abs(mat-cpp)) if len(mat)==len(cpp) and len(mat) else None,
          ';'.join('%.11g'%q for q in mat*1000),';'.join('%.11g'%q for q in cpp*1000)]
def cpp_series(key,hz):
    return np.genfromtxt(root/'Results/Legacy-Networks'/f'{key}-{hz}.csv.gz',delimiter=',',names=True)

def linked(run,comparison,extra):
    name=Path(run.model).stem
    if name=='SimpleNeuronTest':
        tx,amp=run.read('Two-output Pulse Generator')
        fronts=events(tx,amp,50)
        assert len(fronts)==1
        t,x=run.read('Small  NewNeuron v0.1',1)
        run.read('Small  NewNeuron v0.1',3)
        ev=1000*(events(t,x,50)-fronts[0])
        target=np.loadtxt(root/'Results/2015/Figure6.csv',delimiter=',',skiprows=1)
        assert len(ev)==len(target)
        table('MATLAB/Direct/Figure6','ordinal input_s matlab_relative_ms graph_relative_ms delta_ms graph_tolerance_ms within',
            [[int(row[0]),fronts[0],v,row[2],v-row[2],row[3],abs(v-row[2])<=row[3]] for v,row in zip(ev,target)])
    if name in ['NeuronSizeActivity','PresynapticInhibition']:
        tx,amp=run.read('Two-output Pulse Generator')
        onset=events(tx,amp,50)
        for p in run.ports:
            if int(p['port'])!=2 or 'Neuron v0.' not in p['block']:continue
            cell=p['block'].partition('/')[2].strip()
            t,x=run.read(cell,2)
            ev=events(t,x,50)-onset[0]
            extra.append([run.key,cell,len(onset),len(ev),ev[0]*1000 if len(ev) else None,
                         interval(ev),';'.join('%.10g'%a for a in ev*1000)])
    if name=='MultiSizeCells' and run.model.endswith('.mdl'):
        for d in [3,2,1,0]:
            if run.mode.startswith('B_D') and run.mode!='B_D'+str(d):continue
            gen='Two-output Pulse Generator'+('2' if d<2 else '')
            front,=events(*run.read(gen,2-d%2))
            group='SizeD'+str(d)+('Clip' if d==3 else '')
            hz=run.hz if d==3 and run.hz else 32000 if d==3 else 8000
            for n in [1,2,3,4,6]:
                cell='L'+str(n)
                t,x=run.read('Size'+(str(n) if n>1 else '')+' Cell',2)
                ev=events(t,x)-front
                ev=ev[(ev>=0)&(ev<.25)]
                data=np.genfromtxt(root/'Results/2015'/f'{group}-{cell}-{hz}.csv.gz',delimiter=',',names=True)
                ts=data['end_from_input_s']
                active=data['reference_event']>0
                for impl,v in [('PulseLib',events(ts,data['pulse_level'])),('NArticleNeuron',ts[active]-1/hz+data['offset_s'][active])]:
                    comparison.append(compare(run.key,group,cell,front,hz,impl,ev,v[(v>=0)&(v<.25)]))
    if name in ['PulseNeuronMembraneCapacityTest','MN_Renshow_system']:
        n03=name.startswith('Pulse')
        tx,amp=run.read('Two-output Pulse Generator')
        onset=events(tx,amp)
        if not n03:run.read('Two-output Pulse Generator',2)
        f=round(1/(onset[1]-onset[0]))
        if n03:
            group='N03T'+str(round(1000*(onset[1]-onset[0])))
            tests=[(group,'Mixed','Simple Cell MembraneCap'),(group,'Slow','Simple Cell MembraneCap[2]')]
        else:
            tests=[]
            for suffix,k in [('',2),('1',1)]:
                group=f'N05F{f}K'+('0' if run.mode.endswith('_open') else str(k))
                tests.extend([(group,'Motor','Size3 Cell'+suffix),(group,'Renshaw','Simple Cell'+suffix)])
        for group,cell,block in tests:
            hz=run.hz or (4000 if n03 else 32000 if f==50 else 8000)
            cpp=cpp_series(group,hz)
            ts=cpp['end_from_edge_s']
            stim=events(ts,cpp['input'])-1/hz
            measured=onset[onset<tx[-1]-1.e-10]-onset[0]
            assert len(stim)==len(measured) and np.allclose(stim,measured,rtol=0,atol=1.1/hz),(group,stim,measured)
            t,x=run.read(block)
            ev=events(t,x)-onset[0]
            end=min(t[-1]-onset[0],ts[-1])
            ev=ev[(ev>=0)&(ev<end)]
            on=cpp[cell+'_ref_event']>0
            for impl,v in [('PulseLib',events(ts,cpp[cell+'_relay'])),('NArticleNeuron',ts[on]-1/hz+cpp[cell+'_ref_offset_s'][on])]:
                comparison.append(compare(run.key,group,cell,onset[0],hz,impl,ev,v[(v>=0)&(v<end)]))
                if n03:
                    u,w=run.read(block,3)
                    part=(ts>0)&(ts<=end)
                    calc=cpp[cell+('_ref' if impl=='NArticleNeuron' else '')+'_dendrite_au'][part]
                    obs=np.interp(ts[part],u-onset[0],w)
                    delta=calc-obs
                    yield [run.key,group,cell,hz,impl,obs.max(),calc.max(),np.max(abs(delta)),np.sqrt(np.mean(delta**2))]

def main(paths):
    repeat=[];sources=[];pairs=[];early=[];dendrite=[]
    seen={}
    for base in sorted(paths,key=lambda p:p.name=='primary1'):
        for run in discover(base):
            rows=run.verify()
            if run.key in seen:
                assert seen[run.key]==rows,run.key
                continue
            seen[run.key]=rows
            repeat.extend(rows)
            sources.append([run.key,run.model,run.mode,run.hz,len(run.ports),len(rows),sum(int(r[-1]) for r in rows)])
            dendrite.extend(linked(run,pairs,early))
            print(run.key,len(rows),sources[-1][-1],flush=True)
    table('MATLAB/Direct/Signal-Repeat','series signal bytes first_sha256 second_sha256 identical',repeat)
    table('MATLAB/Direct/Series','series file mode fixed_Hz connected_ports logged_signals repeated_identically',sources)
    table('MATLAB/Direct/N01','series cell inputs count first_ms ISI_Hz events_ms',early)
    table('MATLAB/Direct/Legacy-Comparison','series group cell matlab_front_s cpp_Hz implementation matlab_count cpp_count matlab_first_ms cpp_first_ms delta_first_ms matlab_ISI_Hz cpp_ISI_Hz delta_frequency_pct max_event_delta_ms matlab_events_ms cpp_events_ms',pairs)
    table('MATLAB/Direct/N03-Dendrite','series group cell cpp_Hz implementation matlab_peak_au cpp_peak_au max_abs_au rms_au',dendrite)
if __name__=='__main__':main([Path(p) for p in sys.argv[1:]])
