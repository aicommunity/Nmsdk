"""Paired step controls for the electrical link and oscillating circuits."""
from linked_curves import (read, root, table, unique, check, signal, metrics, events,
                           relay_events, validate_inputs, checksum, np, json, Path, anchors)
import coupling, oscillation, inertia, sys

base='Results/LinkedCurves/Grid/'
out=root/base
groups={'Electric':(coupling,[32000,64000]),'Pairs':(oscillation,[128000])}

def run(work):
    out.mkdir(exist_ok=True,parents=True)
    for name,(module,rates) in groups.items():
        spec=json.loads(module.protocol.read_text())
        b=unique([x for x in spec['batches'] if x['group']==name])
        b['hz']=rates
        spec.update(batches=[b],criteria='Compare all onset times within 0.25 ms, counts, mean frequency within 1%, mean body potential on both grids within 0.0005. No time shift.')
        protocol=out/(name+'.json')
        protocol.write_text(json.dumps(spec,indent=2)+'\n')
        inertia.run(work,protocol,out/name,module.prepare,module.traces)

import hashlib, gzip, io, shutil, subprocess
from matlab_results import digest, store
from replay_cell import props

def archive(mw):
    log=[]
    for mid in ['006','012']:
        dest=out/mid
        src=mw/'linked9'/mid
        prior=mw/'n02special'/mid
        dest.mkdir(exist_ok=True)
        for f in [src/'ports.csv',src/'source.txt',src.parent/'versions.csv']:
            shutil.copyfile(f,dest/f.name)
        for f in ['ports.csv','source.txt']:
            check(digest(src/f)==digest(prior/f),f)
        name,sha=(src/'source.txt').read_text(encoding='utf-8-sig').splitlines()[:2]
        check(digest(src.parent/'NeuroMatlab'/name)==sha and
              digest(src.parent/'NeuroMatlab/NeuroModelerLibrary.mdl')==digest(prior.parent/'NeuroMatlab/NeuroModelerLibrary.mdl'),name)
        a,b=[src/f'A_tol_0_{i}' for i in [1,2]]
        files=sorted(p.name for p in a.glob('*.csv'))
        check(files==sorted(p.name for p in b.glob('*.csv')),mid)
        for f in files:
            first,second=digest(a/f),digest(b/f)
            if f=='settings.csv':
                x,y,z=[unique(list(inertia.csv.DictReader((d/f).open(encoding='utf-8-sig')))) for d in [a,b,prior/a.name]]
                check(x['Solver']=='ode45' and x['RelTol']=='1e-9' and z['RelTol']=='1e-7',x)
                check(dict(x,Repeat='2')==y and dict(x,RelTol='1e-7')==z,x)
            else:check(first==second,f)
            if f in ['masks.csv','treatment.csv']:check(digest(prior/a.name/f)==first,f)
            if f.startswith('b'):store(a/f,dest/(f+'.gz'))
            else:shutil.copyfile(a/f,dest/f)
            log.append([mid,f,first,second,digest(prior/a.name/f)])
    table(base+'MatlabRuns','model file run1 run2 prior',log)

def matlab(r,e,port):
    if e==7:return signal(r,port)
    mid=r['series'][:3]
    x=unique([x for x in read(base+mid+'/ports') if x['block']==r['matlab_cell'] and int(x['port'])==port])
    f=x['key']+'.csv'
    data=gzip.decompress((out/mid/(f+'.gz')).read_bytes())
    row=unique([v for v in read(base+'MatlabRuns') if (v['model'],v['file'])==(mid,f)])
    check(hashlib.sha256(data).hexdigest()==row['run1']==row['run2'],f)
    t,y=np.loadtxt(io.BytesIO(data),delimiter=',').T
    check(t[0]==0 and t[-1]==1 and np.all(np.diff(t)>=0) and np.isfinite(y).all(),f)
    return t,y

def controls():
    summary=[];pairs=[];replay=[]
    for r in anchors():
        g,c=r['group'],r['case']
        if g not in groups:continue
        module,rates=groups[g]
        for hz in rates:
            with np.load(out/g/f'{g}-{c}-{hz}.npz') as d:
                trials=[x for x in read(base+g+'/Repeat') if x['cell']==c and int(x['Hz'])==hz]
                check(sorted(x['trial'] for x in trials)==['1','2'] and
                      {x['numeric_sha256'] for x in trials}=={checksum(d)},trials)
                if hz==rates[0]:
                    prior=[x for x in read('Results/'+module.out.name+'/Repeat') if x['cell']==c and int(x['Hz'])==hz]
                    check([x['numeric_sha256'] for x in prior]==[checksum(d)]*2,c)
                    replay.append([g,c,hz,prior[0]['console_sha256'],trials[0]['console_sha256'],checksum(d)])
                validate_inputs(r,d,hz,False)
                grid=np.r_[0,d['end_s']]
                for e in [7,9]:
                    t,v=matlab(r,e,3)
                    ts,y=matlab(r,e,1)
                    check(np.array_equal(t,ts),c)
                    gen=dict(r,matlab_cell=r['matlab_cell'].split('/')[0]+'/Two-output Pulse Generator')
                    ti,u=matlab(gen,e,1)
                    a,z=ti[1:][np.diff(u)>.5],ti[1:][np.diff(u)<-.5]
                    starts=a[z-a>1e-12]
                    check(np.allclose(starts,events(grid[1:],d['input'])-1/hz,atol=1e-12,rtol=0) and
                          np.allclose((z-a)[z-a>1e-12],.001,atol=1e-12,rtol=0),gen)
                    signals=[(t,v/int(r['Ns'])),(grid,np.r_[0,d['body_au']]),(grid,np.r_[0,d['ref_body_au']])]
                    spikes=[events(ts,y),*relay_events(d,hz)]
                    errors=[];times=[];freq=[]
                    for pair,i,j in [('MP',0,1),('MA',0,2),('PA',1,2)]:
                        l,b=spikes[i],spikes[j]
                        gap=1000*max(abs(l-b)) if len(l)==len(b) else None
                        rate=100*abs(np.mean(np.diff(l))/np.mean(np.diff(b))-1)
                        m=metrics(*signals[i],*signals[j])
                        pairs.append([g,c,hz,e,pair,len(l),len(b),gap,rate,*m])
                        errors.append(m[0]);times.append(gap);freq.append(rate)
                    gap=max(times) if None not in times else None
                    summary.append([g,c,hz,e,len(spikes[0]),gap,max(freq),*errors,max(errors),
                                    max(errors)<=.0005,gap is not None and gap<=.25 and max(freq)<=1])
    check(len(summary)==24 and len(replay)==8,len(summary))
    return summary,pairs,replay

def report():
    s,p,r=controls()
    table(base+'Comparison','group cell Hz e count event_ms frequency_pct MP MA PA maximum_au pass_curve pass_time',s)
    table(base+'Pairs','group cell Hz e pair count_left count_right event_ms frequency_pct maximum_au at_ms first_over_ms rms_right_grid_au peak_delta_au peak_left_ms peak_right_ms max_left_grid_au max_right_grid_au',p)
    table(base+'Versions','group cell Hz original_console current_console common_sha256',r)
    for x in s:
        if x[1]=='Receiver' or x[0]=='Pairs':print(x[1],x[2],x[3],x[5],x[-3])


policies=['sequential','previous','edges','cuts']
def request(hz,mode,cells):
    args=[hz,mode,round(.15*hz),round(.151*hz)]
    sources=[x['id'] for x in cells]+['PGenerator']
    for cell in cells:
        p=cell['properties']
        check(set(props)==set(p) and cell['Mode']==0 and len(cell['sites'])==len(cell['sources']),cell)
        args.extend([cell['Ns'],cell['Nd'],cell['Gain'],*[p[k] for k in props],0,0,len(cell['sites'])])
        for site,src in zip(cell['sites'],cell['sources']):args.extend([site,sources.index(src)])
    return (' '.join(str(int(x) if type(x)==bool else x) for x in args)+'\n').encode()

def reference(program,work):
    cases=json.loads((out/'Pairs.json').read_text())['batches'][0]['cases']
    records=[]
    work.mkdir(parents=True,exist_ok=True)
    for hz in [128000,32000]:
        for pair in ['Six','Long']:
            cells=[unique([x for x in cases if x['id']==pair+side]) for side in ['A','B']]
            for mode,name in enumerate(policies):
                payload=request(hz,mode,cells)
                key=f'{pair}-{hz}-{name}'
                for trial in [1,2]:
                    data=subprocess.check_output([program],input=payload)
                    sha=hashlib.sha256(data).hexdigest()
                    records.append([pair,hz,name,trial,digest(program),hashlib.sha256(payload).hexdigest(),sha])
                    if trial==1:
                        raw=data
                        x=np.loadtxt(io.BytesIO(raw))
                        check(x.shape==(hz,6) and np.isfinite(x).all(),key)
                    else:check(raw==data,key)
                for i,c in enumerate(cells):
                    y=x[:,i];level=x[:,i+2];offset=x[:,i+4]
                    check(np.array_equal(offset>=0,np.diff(level,prepend=0)!=0) and
                          np.isin(level,[0,1]).all() and max(offset)<=1/hz,key)
                    if mode==0:
                        with np.load(oscillation.out/f"Pairs-{c['id']}-{hz}.npz") as prior:
                            check(np.array_equal(y,prior['ref_body_au']) and
                                  np.array_equal(level,prior['ref_level']),key)
                            mask=np.diff(level,prepend=0)>0
                            check(np.array_equal(offset[mask],prior['ref_offset_s'][mask]),key)
                np.savez_compressed(work/(key+'.npz'),samples=x)
                for record in records[-2:]:record.append(checksum({'samples':x}))
                print(key,flush=True)
    table(base+'ReferenceRuns','pair Hz policy trial executable_sha256 request_sha256 raw_sha256 array_sha256',records)

def reference_results(work):
    rows=[]
    for r in anchors():
        if r['group']!='Pairs':continue
        c=r['case']
        i=int(c.endswith('B'))
        for e in [7,9]:
            t,y=matlab(r,e,3)
            y/=int(r['Ns'])
            m=events(*matlab(r,e,1))
            for hz in [32000,128000]:
                for policy in policies:
                    with np.load(work/f'{c[:-1]}-{hz}-{policy}.npz') as data:x=data['samples']
                    idx=np.flatnonzero(np.diff(x[:,i+2],prepend=0)>0)
                    times=idx/hz+x[idx,i+4]
                    gap=1000*max(abs(times-m)) if len(times)==len(m) else None
                    rate=100*abs(np.mean(np.diff(m))/np.mean(np.diff(times))-1)
                    result=metrics(t,y,np.arange(hz+1)/hz,np.r_[0,x[:,i]])
                    rows.append([c,hz,policy,e,len(m),len(times),gap,rate,*result])
    return rows

def save_reference(work):
    rows=reference_results(work)
    table(base+'Reference','cell Hz policy e matlab_count reference_count event_ms frequency_pct maximum_au at_ms first_over_ms rms_cpp_au peak_delta_au peak_left_ms peak_right_ms max_left_grid_au max_right_grid_au',rows)
    for r in rows:
        if r[3]==9 and r[1]==128000:print(r[0],r[2],r[6],r[8])


if __name__=='__main__':
    if len(sys.argv)==2:
        run(Path(sys.argv[1]).resolve())
        sys.exit(0)
    elif len(sys.argv)==3:
        archive(Path(sys.argv[1]))
        reference(Path(sys.argv[2]).resolve(),out/'Reference')
    else:check(len(sys.argv)==1,'use: linked_grid.py [cpp-work] or [mw timing-program]')
    report()
    save_reference(out/'Reference')
