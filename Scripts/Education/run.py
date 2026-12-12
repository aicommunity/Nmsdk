"""Sequential NeuroModelerConsole runs and offscreen Qt checks on private copies."""
from pathlib import Path
import csv, hashlib, subprocess, os, sys, shutil, math
from projects import project, groups, read
from reference import published
import psutil

def execute(exe, folder, args, log, env=None):
    cmd=[str(exe),'-c',str(folder/'project.ini'),*args]
    with log.open('wb') as out:
        with subprocess.Popen(cmd,cwd=exe.parent,env=env,stdout=out,stderr=subprocess.STDOUT,
                              creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
            identity=psutil.Process(proc.pid)
            stamp=identity.create_time()
            try:
                code=proc.wait(timeout=600)
            except subprocess.TimeoutExpired:
                if (proc.poll() is None and identity.is_running() and identity.pid==proc.pid
                        and Path(identity.exe()).samefile(exe) and identity.create_time()==stamp):
                    proc.terminate()  # Windows Popen uses the original process handle
                    proc.wait()
                raise
    assert code==0,(code,log)
    for record in [log,*(folder/'EventsLog').glob('*')]:
        if record.is_file(): assert b'waiting timed out' not in record.read_bytes(),record

def signal(folder,name):
    file,=folder.rglob(name+'.Output.txt')
    return [list(map(float,line.replace(',','.').split())) for line in file.read_text().splitlines() if line.strip()]

def run(exe,out):
    results=[]
    for hz in (2000,4000,8000):
        dt=1000/hz
        for group,cases in groups.items():
            first=None
            for trial in (1,2):
                folder=out/f'{hz}-{trial}'/group
                project(folder,group,hz)
                print(folder.name,hz,trial,flush=True)
                execute(exe,folder,['-s','-t','0.4' if group=='Fig5' else '0.2','-x'],folder/'console.log')
                pulse=signal(folder,'PGenerator')
                indices=[i for i,row in enumerate(pulse) if row[-1]>0]
                start=indices[0]
                count=2 if group=='Fig5' else 1
                assert len(indices)==count*hz//1000,(indices,hz)
                assert abs(start*dt-100)<=dt+1e-8
                assert abs(pulse[1][1]-pulse[0][1]-1/hz)<1e-9
                traces=[signal(folder,c[0]) for c in cases]
                if trial==1:first=(pulse,traces)
                else: assert first==(pulse,traces),folder
                for c,values in zip(cases,traces):
                    name,n,d,k,mode,gain=c
                    assert len(values)==len(pulse) and all(len(r)==5 and math.isfinite(r[2]) for r in values)
                    spikes=[(i-start)*dt+r[4]*1000 for i,r in enumerate(values) if r[3]]
                    if mode==1:assert not spikes
                    else:assert spikes
                    if group=='Fig5':
                        assert len(spikes)==2 and abs(spikes[1]-spikes[0]-200)<0.02
                        window=values[start+hz//200:start+hz//10]
                    else:window=values[start:]
                    v=max(r[2] for r in window)*1000 if mode else spikes[0]
                    target=published(group,name,n,d,k)
                    digest=hashlib.sha256(repr(values).encode()).hexdigest()
                    results.append([group,name,n,d,k,dt,trial,'mV' if mode else 'ms',v,target,v-target,
                                    spikes[0] if spikes else '',len(spikes),digest])
                if group=='Fig5' and trial==1:
                    with (out/f'Fig5-{hz}.csv').open('w',newline='') as f:
                        w=csv.writer(f)
                        w.writerow(['interval_end_ms','input','IaF_mV','CSNM_mV'])
                        for i,r in enumerate(pulse):
                            w.writerow([100+(i-start+1)*dt,r[-1],*(a[i][2]*1000 for a in traces)])
    with (out/'measurements.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['group','cell','Ns','Nd','Nsyn','step_ms','run','unit','measured','graph_approx',
                    'error','first_spike_ms','events','trace_sha256'])
        w.writerows(results)

def capture(exe,out):
    for group in groups:
        folder=out/group
        project(folder,group,8000)
        env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR=str(exe.parent/'lib/fonts'),NMSDK_EDUCATION_CAPTURE=str(folder))
        for i in range(2):
            if not i:env['NMSDK_EDUCATION_SAVE_COPY']='1'
            else:env.pop('NMSDK_EDUCATION_SAVE_COPY')
            execute(exe,folder,[] if not i else ['-s','-t','0.4'],folder/f'gui{i}.log',env)
            assert (folder/'scheme1.png').exists()
            if not i:(folder/'scheme1.png').rename(folder/'initial.png')
        print(group,flush=True)

def cycle(exe,out):
    for name in ('LIF-Neuron','CableNeuronMulti_CSNM_Nd','CableNeuronMulti_CSNM_Nsyn'):
        folder=out/name
        shutil.copytree(next(Path('Bin/Configs/SpikeSamples').rglob(name)),folder,
                        ignore=shutil.ignore_patterns('States*','EventsLog','StatisticLog','.cache'))
        def scalars():
            result={}
            for file in ('Model_00.xml','Parameters_00.xml'):
                tree=read(folder/file).getroottree()
                for e in tree.iter():
                    if e.get('Type') in ('d','double','f','float') and e.text:
                        result[file,tree.getpath(e)]=float(e.text.replace(',','.'))
            return result
        initial=scalars()
        for i in range(3):
            execute(exe,folder,['-s','-t','0.01','-S','-x'],folder/f'save{i}.log')
            now=scalars()
            changed=[(key,v,now.get(key)) for key,v in initial.items() if now.get(key)!=v]
            print(name,i+1,len(initial),len(changed),changed[:4],flush=True)
            assert not changed

if __name__=='__main__':
    mode,exe,out=sys.argv[1:]
    out=Path(out).resolve()
    out.mkdir(parents=True,exist_ok=False)
    {'run':run,'capture':capture,'cycle':cycle}[mode](Path(exe).resolve(),out)
