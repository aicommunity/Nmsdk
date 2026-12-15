"""Independent NeuroModelerConsole jobs, controlled on disposable copies."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys, time
import xml.etree.ElementTree as ET
from configs import dest, keys, validate

work=Path('Reports/StructTrainAutoPreset/_work/validation').resolve()
build=Path('build/win-vs2022-ninja-release-localqt/runtime/Release')
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def stage(label,root,dll):
    folder=work/label/'runtime'
    folder.mkdir(parents=True,exist_ok=True)
    for source in (dll,root/build):
        for f in source.glob('*.dll'):
            shutil.copyfile(f,folder/f.name)
    versions={}
    for path in ['.','Bin','Rdk','Libraries/Nmsdk-PulseLib']:
        versions[path]=subprocess.check_output(['git','-C',root/path,'rev-parse','HEAD'],text=True).strip()
    for name in ['APValidation','NeuroModelerConsole']:
        shutil.copyfile(root/build/(name+'.exe'),folder/(name+'.exe'))
        shutil.copyfile(root/'Bin/Platform/Win/NeuroModelerConsole.ini',folder/(name+'.ini'))
    versions['files']={f.name:sha(f) for f in folder.iterdir() if f.is_file()}
    (folder.parent/'version.json').write_text(json.dumps(versions,indent=2))
    print(label,versions['files']['APValidation.exe'])

def graph(folder):
    t=ET.parse(folder/'Model_00.xml')
    sub=t.find('.//Subject')
    par=sub.find('Parameters')
    graph=sub.find('Components/Neuron/Components')
    n=int(par.findtext('NumInputDendrite'))
    d=list(map(int,par.findtext('DendriteLength').split()))
    s=list(map(int,par.findtext('NumSynapse').split()))
    raw=[]
    for i in range(1,n+1):
        segs=[c for c in graph if c.tag.startswith(f'Dendrite{i}_')]
        assert len(segs)==d[i-1]
        for j in range(1,len(segs)+1):
            branches=graph.find(f'Dendrite{i}_{j}/Components')
            syn=[k for k in branches if k.tag.startswith('ExcSynapse')]
            if j==len(segs): assert len(syn)==s[i-1]
            c=branches.find('ExcChannel/Parameters')
            row=[i,j,d[i-1],s[i-1],float(par.findtext('InitialSomaPotential').split()[i-1])]
            row.extend(float(c.findtext(k)) for k in ('Resistance','Capacity','RestingResistance','FBResistance'))
            for k in range(1,len(syn)+1):
                row.extend(float(branches.findtext(f'ExcSynapse{k}/Parameters/'+a)) for a in ('Resistance','Weight'))
            raw.append(row)
    return dict(graph=raw,d=d,s=s,need=par.findtext('IsNeedToTrain'),threshold=par.findtext('LTZThreshold'))

def run(label,key,mode,rep,stock=False,seconds=None,patch=None,test=None,source=None):
    base=work/label
    exe=base/'runtime'/('NeuroModelerConsole.exe' if stock else 'APValidation.exe')
    p=base/(f'{key}-{mode}-{rep}'+('-stock' if stock else ''))
    case=source or dest/key/mode
    if seconds is None: seconds=101.5 if mode!='B' else 1.5
    info=dict(label=label,key=key,mode=mode,rep=rep,stock=stock,exe=sha(exe),seconds=seconds,
              inputs={f.name:sha(f) for f in case.glob('*') if f.suffix in ('.xml','.ini')},patch=patch,test=test)
    result=p/'result.json'
    if result.exists():
        saved=json.loads(result.read_text())
        assert all(saved[k]==v for k,v in info.items()),p
        return saved
    p.mkdir()
    for f in info['inputs']:
        if f != 'History.xml': shutil.copyfile(case/f,p/f)
    if patch:
        for name in ['Parameters_00.xml','Model_00.xml']:
            t=ET.parse(p/name)
            params=t.find('.//Subject/Parameters')
            for k,v in patch.items():
                if v is None:
                    if params.find(k) is not None: params.remove(params.find(k))
                else: params.find(k).text=str(v)
            t.write(p/name,encoding='utf-8')
    args=[str(exe),'--config',str(p/'project.ini'),'--start-calc','--calc-time',str(seconds),'--exit-after-calc']
    if stock: args.append('--save-project')
    env=dict(os.environ,AP_RUN=str(p))
    if test: env['AP_TEST']=test
    t=time.perf_counter()
    with (p/'console.log').open('wb') as log:
        proc=subprocess.run(args,cwd=p,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=2400)
    info.update(wall=time.perf_counter()-t,exit=proc.returncode)
    if proc.returncode: raise RuntimeError((str(p),proc.returncode))
    if stock: info.update(graph(p))
    else:
        events=(p/'events.csv').read_text().splitlines()
        assert events[-1].split(',')[0] in ('end','limit','lifecycle'),events
        info.update(events=events)
    result.write_text(json.dumps(info))
    print(label,p.name,round(info['wall'],2),info.get('events',info.get('d')),flush=True)
    return info

def group(job):
    label,key,mode,rep=job
    r=run(*job)
    if rep==1:
        ev=[x for x in r['events'] if x.startswith('stop,')]
        sec=float(ev[0].split(',')[1])+0.668 if ev else 100
        run(*job,stock=True,seconds=round(sec,5))

if __name__=='__main__':
    task,label=sys.argv[1:3]
    if task=='stage':
        stage(label,*map(Path,sys.argv[3:5]))
    else:
        validate()
        jobs=[(label,k,m,r) for r in range(1,4) for k in keys for m in 'ABC']
        if task=='pilot': jobs=jobs[:3]
        elif task!='all': raise ValueError(task)
        with ThreadPoolExecutor(int(sys.argv[3])) as pool:
            tasks=[pool.submit(group,j) for j in jobs]
            for f in as_completed(tasks):
                try:f.result()
                except Exception as e:
                    print('FAIL',repr(e),flush=True)
                    for other in tasks: other.cancel()
                    raise
