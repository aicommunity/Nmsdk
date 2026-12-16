"""Read the production Neuron Lab stream. Run from the repository root."""
from pathlib import Path
import numpy as np
import json,sys,os,time,subprocess,re,shutil,csv,hashlib
from concurrent.futures import ThreadPoolExecutor
root=Path.cwd()
samples=root/'Bin/Configs/SpikeSamples/NM-Neurons'
audit=root/'Docs/Audit/Neuron-Models-Comparison'
lab=root/'Bin/Configs/NeuronLab'
def csvrows(f):
    with f.open(encoding='utf-8-sig',newline='') as stream:return list(csv.DictReader(stream))
clocks={r['project']:r for r in csvrows(audit/'Reference-Neuron/Clocks.csv')}
def files():
    return sorted(f for f in samples.rglob('*') if f.name.lower()=='project.ini')
def frequency(ini):
    return int(re.search(rb'<GlobalTimeStep>(\d+)',ini.read_bytes())[1])
def copy(src,dest):
    shutil.copytree(src,dest,ignore=shutil.ignore_patterns('*.bak*','EventsLog','StatisticLog','.cache','*.lock','settings.qt'))
def run(exe,folder,dest,steps,save=False,keys='',until=0):
    dest.mkdir(exist_ok=False,parents=True)
    env=dict(os.environ,NMSDK_LAB_OUTPUT=str(dest.resolve()),NMSDK_LAB_KEYS=keys)
    start=time.monotonic()
    ini=next(p for p in folder.iterdir() if p.name.lower()=='project.ini')
    cmd=[str(exe.resolve()),'-c',str(ini.resolve()),'--neuron-lab']
    with (dest/'console.log').open('wb') as log:
        proc=subprocess.run(cmd,cwd=exe.resolve().parent,env=env,input=(f'{steps} {until}\n'+('save' if save else 'stop')+'\n').encode(),stdout=log,stderr=log,timeout=240)
    msg=(dest/'console.log').read_bytes()
    if proc.returncode or b'LAB DATA' not in msg or (save and b'LAB SAVED' not in msg):raise RuntimeError((proc.returncode,msg[-330:]))
    info=json.loads((dest/'trace.json').read_bytes())
    info['wall']=round(time.monotonic()-start,3)
    info['cpu_ms']=int(re.search(rb'LAB DATA \d+ \d+ (\d+)',msg)[1])/1e6
    data=np.memmap(dest/'trace.bin',dtype='<f8',mode='r').reshape(-1,len(info['columns']))
    return info,{k:data[:,i] for i,k in enumerate(info['columns'])}
def check(exe,base,src,cycles):
    id=src.parent.relative_to(samples).as_posix()
    rec=clocks.get(id,{})
    folder=base/id/'model'
    copy(src.parent,folder)
    steps=int(rec.get('release_ticks',frequency(src)*.2))
    results=[]
    for cycle in range(cycles+1):
        try:
            dest=folder.parent/str(cycle)
            info,data=run(exe,folder,dest,steps,cycle<cycles)
            result=dict(id=id,cycle=cycle,steps=len(data['t1']),width=len(data),ms=round(info['cpu_ms'],3),
                wall=info['wall'],sha=hashlib.sha256((dest/'trace.bin').read_bytes()).hexdigest(),
                finite=all(np.isfinite(v).all() for v in data.values()),signals={})
            if rec:
                with np.load(audit/'Reference-Neuron/Signals'/(src.parent.name+'.npz')) as archive:
                    for key in archive.files:
                        if key=='tick_clock':continue
                        ref=archive[key].reshape(steps,-1)
                        keys=[key] if key in data else [f'{key}[{i}]' for i in range(ref.shape[1])]
                        if not all(k in data for k in keys):result['signals'][key]='missing';continue
                        values=np.column_stack([data[k] for k in keys])
                        result['signals'][key]=float(np.abs(values-ref).max())
            results.append(result)
            print(id,cycle,len(data),result['finite'],[k for k,v in result['signals'].items() if v!=0][:3],flush=True)
        except Exception as e:
            results.append(dict(id=id,cycle=cycle,error=str(e)))
            print(id,cycle,e,flush=True)
            break
    (folder.parent/'checks.json').write_text(json.dumps(results,indent=2))
    return results
if __name__=='__main__':
    exe,base,cycles,jobs,*names=sys.argv[1:]
    work=[f for f in files() if not names or f.parent.name in names]
    with ThreadPoolExecutor(int(jobs)) as pool:
        out=list(pool.map(lambda f:check(Path(exe),Path(base),f,int(cycles)),work))
    (Path(base)/'checks.json').write_text(json.dumps(sum(out,[]),indent=2))
