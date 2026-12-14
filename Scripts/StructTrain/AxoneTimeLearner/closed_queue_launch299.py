"""Launch only the qualified recovery of an already terminal metadata authority."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'closed-queue299-source-02'
REVIEW=D/'Reviews/closed-queue299-source-02'
PRIOR=C/'peer-main-queue272-authority-n15-01/result.json'
ORIGINAL_SOURCE=C/'technical-queue272-source-qualification-01/source'
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def probe_closed():
    code="""$ProgressPreference='SilentlyContinue';$ErrorActionPreference='Stop'
$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$t=$s.GetFolder('\\').GetTask('AX272-Queue-Successor-n15-01')
$p=@(Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object {$_.CommandLine -like '*technical-queue272-source-qualification-01*Run-Server15PeerMainQueueSuccessor.py*'} | Select-Object ProcessId,CreationDate,CommandLine)
[pscustomobject]@{task_state=$t.State;last_task_result=$t.LastTaskResult;matching_processes=$p;utc=[DateTime]::UtcNow.ToString('o')}|ConvertTo-Json -Depth 3 -Compress
"""
    done=subprocess.run(['powershell.exe','-NoProfile','-Command',code],capture_output=True,creationflags=0x08000000,timeout=30)
    assert done.returncode==0 and len(done.stdout)<=65536
    value=json.loads(done.stdout)
    assert value['task_state']==3 and value['last_task_result']==1 and value['matching_processes']==[]
    return value


def admit_runtime(directory):
    directory=Path(directory).resolve();assert directory==REVIEW/'source'
    own=read(OWN/'source.json');proof=read(REVIEW/'verification.json');owner=read(C/'closed-queue299-source-owner-02/result.json')
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
    assert owner['verification']==dict(path=str(REVIEW/'verification.json'),**record(REVIEW/'verification.json'))
    assert proof['finished'] and proof['complete'] and proof['source_accepted'] and proof['producer_root']==own['root_commit']
    assert proof['tests']==dict(tests_run=14,failures=0,errors=0,skipped=0)
    for row in own['files']:assert record(directory/Path(row['workspace_path']).name)=={k:row[k] for k in ('bytes','sha256')}
    assert record(PRIOR)=={k:proof['predecessor'][k] for k in ('bytes','sha256')}
    for path,expected in proof['retained_dispatch_tickets'].items():assert record(path)==expected
    probe_closed()
    return dict(producer_root=own['root_commit'],qualification=dict(path=str(REVIEW/'verification.json'),**record(REVIEW/'verification.json')))


def outer_wall_seconds(remaining):
    assert remaining>0
    return min(int(remaining)+1800,7*86400)


def main():
    assert not sys.argv[1:];sys.dont_write_bytecode=True
    own=read(OWN/'source.json');directory=REVIEW/'source'
    admit_runtime(directory)
    sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
    output=C/'closed-queue299-runtime-owner-02';assert not output.exists();output.mkdir()
    remaining=1796528843.414+14*86400-time.time();assert remaining>0
    state=dict(kind='axone_closed_queue299_runtime_owner',finished=False,complete=False,models_executed_by_owner=False,producer_root=own['root_commit'])
    def save():
        (output/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        with exclusive_dispatch(C/'closed-queue299-launch.lock'):
            with OwnedWorker(python=sys.executable,entry=directory/'Run-Server15PeerMainClosedQueue.py',
                arguments=['--output',str(C/'peer-main-queue299-authority-n15-02')],output=D/'Reviews/closed-queue299-authority-job-02',
                memory_bytes=12*1024**3,maximum_processes=64,maximum_wall_seconds=outer_wall_seconds(remaining)) as worker:
                state['owned_process']=read(D/'Reviews/closed-queue299-authority-job-02/owned-process.json');save()
                job=worker.wait()
        state['owned_job']=job
        state['complete']=natural(job) and read(C/'peer-main-queue299-authority-n15-02/result.json')['complete'] is True
    except Exception:
        import traceback
        state['error']=traceback.format_exc()
    state['finished']=True;save()
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
