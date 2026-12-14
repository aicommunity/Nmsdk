"""Bounded read-only file-count/size audit; no hashing, cloning or model work."""
import json
import os
from pathlib import Path
import socket
import sys
import traceback

assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
SDK=BASE.parent/'d23db61e';OUT=C/'portable-startup310-size-01';OWNER=C/'portable-startup310-size-owner-01'
sys.path.insert(0,str(BASE))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as f:f.write(raw)


def worker():
    OUT.mkdir(exist_ok=False);state=dict(kind='axone_startup310_readonly_size_audit',finished=False,complete=False,models_executed=False)
    try:
        groups={};largest=[];stack=[SDK];total=count=0
        while stack:
            path=stack.pop();assert not path.is_symlink() and not path.is_junction()
            with os.scandir(path) as entries:
                for entry in entries:
                    node=Path(entry.path);assert not node.is_symlink() and not node.is_junction()
                    if entry.is_dir(follow_symlinks=False):stack.append(node);continue
                    assert entry.is_file(follow_symlinks=False)
                    parts=node.relative_to(SDK).parts;size=entry.stat(follow_symlinks=False).st_size
                    metadata='.git' in parts;label=('git:' if metadata else 'functional:')+parts[0]
                    row=groups.setdefault(label,dict(files=0,bytes=0));row['files']+=1;row['bytes']+=size
                    total+=size;count+=1;assert count<=250000
                    largest.append(dict(path=node.relative_to(SDK).as_posix(),bytes=size,git_metadata=metadata))
                    largest=sorted(largest,key=lambda r:r['bytes'],reverse=True)[:20]
        state.update(complete=True,files=count,total_bytes=total,groups=groups,largest_files=largest,
            functional_bytes=sum(r['bytes'] for k,r in groups.items() if k.startswith('functional:')),
            functional_files=sum(r['files'] for k,r in groups.items() if k.startswith('functional:')))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];OWNER.mkdir(exist_ok=False);state=dict(finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'portable-startup310-size-job-01',
            memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=600) as owned:job=owned.wait()
        state['owned_job']=job
        state['complete']=job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
