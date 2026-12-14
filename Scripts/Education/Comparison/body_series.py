"""Direct port 3 comparisons for autonomous activity and the full N05 pair."""
import csv, gzip, hashlib, io, json, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from model_selection import read, unique, check, root, table
from linked_curves import metrics, relay_events
from matlab_results import digest, store, events
from inertia import checksum
from profile_full import checksum as profile_checksum, sample, decode

base='Results/BodySeries/'
out=root/base
full='Results/2015/Frame/NativeEdges/Profile/Full/'
group='Y2021T200K2'
motor={'Motor':('Size3 Cell',3),'Renshaw':('Simple Cell',1)}
systems={'013':'PacemakerCells','016':'MN_Renshow_system'}
runs=[('013','A',3,'pacebody1','baseline1'),('013','A_tol',7,'pacebody1','n02special'),
      ('016','B_50_long',7,'motorbody7','newlong'),('016','B_50_long',9,'motorbody9','n05precision')]

def archive(mw):
    records=[]
    for mid,mode,e,folder,prior in runs:
        src=mw/folder/mid
        label=mid+'-e'+str(e)
        dest=out/label
        dest.mkdir(exist_ok=True,parents=True)
        for f in [src/'ports.csv',src/'source.txt',src.parent/'versions.csv']:
            shutil.copyfile(f,dest/f.name)
        name,sha=(src/'source.txt').read_text(encoding='utf-8-sig').splitlines()[:2]
        check(digest(src.parent/'NeuroMatlab'/name)==sha and
              digest(src.parent/'NeuroMatlab/NeuroModelerLibrary.mdl')==digest(Path('.lab/NeuroMatlab/NeuroModelerLibrary.mdl')),name)
        a,b=[src/f'{mode}_0_{i}' for i in [1,2]]
        files=sorted(f.name for f in a.glob('*.csv'))
        check(len(files)==(25 if mid=='013' else 11) and sorted(f.name for f in b.glob('*.csv'))==files,label)
        for file in files:
            first,second=digest(a/file),digest(b/file)
            previous=mw/prior/mid/a.name/file
            original=digest(previous) if previous.is_file() else ''
            check((original==first if original else file.endswith('p003.csv')),(label,file))
            if file=='settings.csv':
                x,y=[unique(list(csv.DictReader((d/file).open(encoding='utf-8-sig')))) for d in [a,b]]
                check(x['Repeat']=='1' and y['Repeat']=='2' and x==dict(y,Repeat='1'),x)
            else:check(first==second,(label,file))
            if file.startswith('b'):store(a/file,dest/(file+'.gz'))
            else:shutil.copyfile(a/file,dest/file)
            records.append([label,file,first,second,original])
    table(base+'MatlabRuns','series file first_sha256 second_sha256 prior_sha256',records)

def record_native(work,program):
    paired=work/'paired'
    payload=(paired/'request.txt').read_bytes()
    prior=(paired/'reply.txt').read_bytes()
    for r in read(full+'Reference'):
        check(hashlib.sha256(payload).hexdigest()==r['input_sha256'] and
              hashlib.sha256(prior).hexdigest()==r['repeated_sha256'],r)
    out.mkdir(exist_ok=True,parents=True)
    (out/'request.txt').write_bytes(payload)
    check(subprocess.check_output([program],input=payload)==prior,'event-only replay')
    log=[]
    for hz in (8000,16000,32000):
        key='cuts'+str(hz)
        request=unique([x for x in payload.splitlines(keepends=True) if x.startswith(key.encode()+b' ')])
        expected=b''.join(x for x in prior.splitlines(keepends=True) if x.startswith(key.encode()+b' '))
        for rep in [1,2]:
            raw=subprocess.check_output([program,'--body'],input=request)
            lines=raw.splitlines(keepends=True)
            prefix=key.encode()+b' body '
            check(b''.join(x for x in lines if not x.startswith(prefix))==expected,key)
            values=np.loadtxt(io.BytesIO(b''.join(x[len(prefix):] for x in lines if x.startswith(prefix))))
            check(values.shape==(int(14.5*hz),2) and np.isfinite(values).all(),key)
            path=work/str(hz)/str(rep)/'states.npz'
            row=unique([r for r in read(full+'Runs') if (int(r['Hz']),int(r['repeat']))==(hz,rep)])
            with np.load(path) as src:q=dict(src)
            check(profile_checksum(q)==row['arrays_sha256'],path)
            data={'input':q['PGenerator.Output'][:,0]}
            for i,(name,(_,ns)) in enumerate(motor.items()):
                data[name]=sum(q[f'N{name}.Soma{j}.{sign}Channel.Output'][:,0]
                               for j in range(1,ns+1) for sign in ['Exc','Inh'])/ns
                data[name+'_article']=values[:,i]
                data[name+'_pulse']=decode(sample(q,name),hz)[0]
                data[name+'_cuts']=np.array([float(x.split()[3]) for x in expected.splitlines()
                                            if x.split()[1:3]==[str(i).encode(),b'1']])
            dest=out/f'N05-{hz}.npz'
            if rep==1:np.savez_compressed(dest,**data)
            with np.load(dest) as saved:check(checksum(saved)==checksum(data),key)
            log.append([hz,rep,digest(program),hashlib.sha256(raw).hexdigest(),row['arrays_sha256'],checksum(data)])
            print(key,rep,flush=True)
    table(base+'BodyRuns','Hz trial program_sha256 output_sha256 native_sha256 series_sha256',log)

def signal(mid,e,label,port):
    folder=mid+'-e'+str(e)
    key=unique([r for r in read(base+folder+'/ports') if r['block']==systems[mid]+'/'+label and int(r['port'])==port])['key']
    data=gzip.decompress((out/folder/(key+'.csv.gz')).read_bytes())
    row=unique([r for r in read(base+'MatlabRuns') if r['series']==folder and r['file']==key+'.csv'])
    check(hashlib.sha256(data).hexdigest()==row['first_sha256']==row['second_sha256'],key)
    t,v=np.loadtxt(io.BytesIO(data),delimiter=',').T
    check(t[0]==0 and t[-1]==(.5 if mid=='013' else 14.5) and np.all(np.diff(t)>=0) and np.isfinite(v).all(),key)
    return t,v


def cpp(g,c,n,hz):
    if g==group:
        with np.load(out/f'N05-{hz}.npz') as d:
            rows=[r for r in read(base+'BodyRuns') if int(r['Hz'])==hz]
            check([r['series_sha256'] for r in rows]==[checksum(d)]*2,(hz,c))
            check(len(set(r['output_sha256'] for r in rows))==1,rows)
            starts=np.arange(15*hz//100,len(d['input']),hz//50)
            check(len(starts)==718 and np.array_equal(np.flatnonzero(d['input']),
                  (starts[:,None]+np.arange(hz//1000)).ravel()),hz)
            return d[c],d[c+'_article'],d[c+'_pulse'],d[c+'_cuts']
    folder=base+'Grid64/'
    with np.load(root/folder/f'{g}-{c}-{hz}.npz') as d:
        trials=[r for r in read(folder+'Repeat') if (r['group'],r['cell'],int(r['Hz']))==(g,c,hz)]
        check([r['numeric_sha256'] for r in trials]==[checksum(d)]*2,(g,c,hz))
        check(not d['input'].any(),c)
        def soma(k):
            return d[k].reshape(-1,2,n+3)[:,:,3:].sum(axis=1).mean(axis=1)
        check(np.allclose(soma('ref_channels'),d['ref_body_au'],atol=2e-15,rtol=0),c)
        return soma('channels'),d['ref_body_au'],*relay_events(d,hz)

def compare():
    cases=json.loads((root/'Experiments/Pacemaker.json').read_text())['batches']
    pairs=[];summary=[]
    for mid,mode,e,folder,prior in runs:
        pace=mid=='013'
        sid=mid+'-'+mode+'-0'+('-tol9' if e==9 else '')
        settings=unique(read(base+mid+'-e'+str(e)+'/settings'))
        check(settings['Mode']==mode and settings['Solver']=='ode45' and float(settings['RelTol'])==10**-e
              and json.loads(settings['Metadata'])['MaxStepSize']==.001,settings)
        for suffix in (['','1'] if pace else ['']):
            for port in [1,2]:
                t,u=signal(mid,e,'Two-output Pulse Generator'+suffix,port)
                if pace:check(not u.any(),sid)
                elif port==1:
                    a=events(t,u)
                    b=t[1:][np.diff(u)<-.5]
                    check(len(a)==len(b)==718 and max(abs(a-(.15+.02*np.arange(718))))<1e-11
                          and max(abs(b-a-.001))<1e-11,sid)
        names=[(b['group'],x['id'],x['cell'],x['Ns']) for b in cases for x in b['cases']] if pace else [
            (group,c,label,n) for c,(label,n) in motor.items()]
        for g,c,label,n in names:
            t,y=signal(mid,e,label,3)
            ts,lev=signal(mid,e,label,2 if pace else 1)
            check(np.array_equal(ts,t),label)
            mat=events(ts,lev)
            for hz in ([8000,16000,32000,64000] if pace else [8000,16000,32000]):
                x,z,p,a=cpp(g,c,n,hz)
                grid=np.arange(len(x)+1)/hz
                signals=[(t,y/n),(grid,np.r_[0,x]),(grid,np.r_[0,z])]
                spikes=[mat,p,a]
                errors=[];times=[];rates=[]
                for name,i,j in [('MP',0,1),('MA',0,2),('PA',1,2)]:
                    l,r=spikes[i],spikes[j]
                    gap=1000*max(abs(l-r)) if len(l)==len(r) else None
                    rate=100*abs(np.mean(np.diff(l))/np.mean(np.diff(r))-1)
                    result=metrics(*signals[i],*signals[j])
                    pairs.append([sid,g,c,hz,name,len(l),len(r),gap,rate,*result])
                    times.append(gap);errors.append(result[0]);rates.append(rate)
                gap=max(times) if None not in times else None
                summary.append([sid,g,c,hz,len(mat),gap,max(rates),*errors,max(errors),
                                max(errors)<=.0005,gap is not None and gap<=.25 and max(rates)<=1])
    check(len(summary)==84 and len(pairs)==252,len(summary))
    return summary,pairs

def verify_projects(previous,current):
    rows=[]
    for hz in [8000,16000,32000]:
        for rep in [1,2]:
            a,b=[d/'PaceSize'/f'{hz}-{rep}' for d in (previous,current)]
            for src,report in [(a,'Results/Pacemaker/Repeat'),(b,base+'Grid64/Repeat')]:
                meta=json.loads((src/'done.json').read_text())
                for cell in ['P2','P3','P4','Slow']:
                    r=unique([x for x in read(report) if (x['cell'],int(x['Hz']),int(x['trial']))==(cell,hz,rep)])
                    check(meta[cell]==r['numeric_sha256'] and meta['sha256']==r['console_sha256'],src)
            for name in ['Model_00.xml','Parameters_00.xml']:
                check(digest(a/name)==digest(b/name),(hz,rep,name))
                rows.append([hz,rep,name,digest(a/name),digest(b/name)])
    table(base+'Projects','Hz trial file before_sha256 current_sha256',rows)

def versions():
    rows=[]
    for r in read('Results/Pacemaker/Repeat'):
        if r['trial']!='1':continue
        g,c,hz=r['group'],r['cell'],int(r['Hz'])
        file=f'{g}-{c}-{hz}.npz'
        with np.load(root/'Results/Pacemaker'/file) as x,np.load(out/'Grid64'/file) as y:
            check(checksum(x)==r['numeric_sha256'],file)
            identical=checksum(x)==checksum(y)
            a,b=relay_events(x,hz)
            u,v=relay_events(y,hz)
            check(np.array_equal(b,v) and np.array_equal(x['ref_body_au'],y['ref_body_au']),file)
            if c in ['P2','P3','P4']:
                with np.load(root/'Results/Pacemaker/Additive'/file) as alt:
                    check(checksum(alt)==checksum(y),file)
                check(np.array_equal(x['level'][1:],y['level'][:-1]),file)
                check(abs((a[0]-u[0])*hz-1)<1e-10,file)
            else:check(identical,file)
            rows.append([g,c,hz,identical,len(a),len(u),1e6*(a[0]-b[0]),1e6*(u[0]-v[0]),
                         np.max(abs(x['channels']-y['channels'])),np.max(abs(x['filter_au']-y['filter_au']))])
    return rows

def report():
    s,p=compare()
    table(base+'Versions','group cell Hz identical old_n new_n old_first_delta_us new_first_delta_us max_channel_au max_filter_au',versions())
    table(base+'Comparison','series group cell Hz count event_ms frequency_pct MP MA PA maximum_au pass_curve pass_time',s)
    table(base+'Pairs','series group cell Hz pair count_left count_right event_ms frequency_pct maximum_au at_ms first_over_ms rms_right_grid_au peak_delta_au peak_left_ms peak_right_ms max_left_grid_au max_right_grid_au',p)
    for x in s:
        if x[3]==32000:print(x[0],x[2],x[5],x[-3],x[-1])

if __name__=='__main__':
    if len(sys.argv)==4:
        archive(Path(sys.argv[1]))
        record_native(Path(sys.argv[2]),Path(sys.argv[3]).resolve())
    else:check(len(sys.argv)==1,'use: body_series.py [mw profile-long CoupledCells.exe]')
    report()
