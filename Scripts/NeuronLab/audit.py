"""Run from Nmsdk root on unmodified projects. All results go into a NEW directory."""
import sys, csv, hashlib, time, subprocess, shutil, json, os
from pathlib import Path
import numpy as np
from collections import defaultdict
sys.path.insert(0,str(Path('Scripts/Education/Comparison').resolve()))
from property_replay import prepare, samples, docs, rows
exe=Path('Bin/Platform/Win/NeuroModelerConsole.exe').resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(base):
    base.mkdir(parents=True)
    by=defaultdict(list)
    for r in rows('Reference-Neuron/Recovery.csv'):by[r['project']].append(r)
    results=[]
    for ini in sorted(samples.rglob('*.[iI][nN][iI]')):
        if ini.name.lower()!='project.ini':continue
        src=ini.parent
        name=src.relative_to(samples).as_posix()
        dest=base/name
        dest.parent.mkdir(exist_ok=True,parents=True)
        if by.get(name):prepare(name,by[name],dest)
        else:shutil.copytree(src,dest,ignore=shutil.ignore_patterns('.cache','EventsLog','StatisticLog'))
        secs=by[name][0]['duration_s'] if by[name] else '0.2'
        start=time.monotonic()
        with (dest/'console.log').open('wb') as f:
            try:rc=subprocess.run([exe,'-c',(dest/ini.name).resolve(),'-s','-t',secs,'-x'],cwd=exe.parent,stdout=f,stderr=f,timeout=100).returncode
            except subprocess.TimeoutExpired:rc=-1
        entry=dict(project=name,code=rc,seconds=round(time.monotonic()-start,3),duration=secs,source=sha(ini),signals=[])
        if by.get(name):
            with np.load(docs/'Reference-Neuron/Signals'/(src.name+'.npz'),allow_pickle=False) as archive:
                for control in by[name]:
                    file=dest/control['signal']
                    rec=dict(key=file.stem,equal=False)
                    if file.exists():
                        data=np.loadtxt(file,ndmin=2)
                        ref=np.column_stack([archive['tick_clock'],archive[file.stem]])
                        rec.update(shape=list(data.shape),equal=np.array_equal(data,ref),digest=hashlib.sha256(data.tobytes()).hexdigest())
                        if data.shape==ref.shape:rec['max_error']=float(np.abs(data-ref).max())
                    entry['signals'].append(rec)
        results.append(entry)
        print(len(results),name,rc,sum(not r['equal'] for r in entry['signals']),flush=True)
        (base/'audit.json').write_text(json.dumps(dict(binary=sha(exe),runs=results),indent=2),encoding='utf8')
    assert len(results)==68
if __name__=='__main__':run(Path(sys.argv[1]))
