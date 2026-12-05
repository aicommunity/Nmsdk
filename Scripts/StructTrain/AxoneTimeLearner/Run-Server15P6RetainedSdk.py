"""Prepare one SDK, then build only after the existing P4 queue closes; no models."""
from __future__ import annotations
import argparse
import ctypes as C
from ctypes import wintypes as W
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import traceback

CTL=Path(r'C:\Projects\nmsdk-axone-control')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(v,r):
    if not v:raise RuntimeError('retained_p6_sdk_'+r)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--own-job-name',required=True);a=p.parse_args()
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15')
    need(re.fullmatch('[0-9a-f]{40}',a.root_commit),'exact_source')
    sys.dont_write_bytecode=True;sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\2afbe214')
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    out=a.output.resolve();need(out.is_relative_to(CTL) and not out.exists(),'fresh_output');out.mkdir()
    state=dict(kind='axone_retained_p6_sdk_controller',schema_version=1,root_commit=a.root_commit,finished=False,
        complete=False,phase='source_check',models_executed=False,main_p6_executed=False)
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save();api=_Windows();owner=None;own_job=None
    try:
        need(re.fullmatch(r'Local\\AxoneWorker-[0-9a-f-]{36}',a.own_job_name),'owned_job_name')
        open_job=C.WinDLL('kernel32',use_last_error=True).OpenJobObjectW
        open_job.restype=W.HANDLE;open_job.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR]
        own_job=open_job(0x4,False,a.own_job_name)
        need(own_job and os.getpid() in api.pids(own_job),'owned_job_membership')
        names=[Path(__file__).name,'Build-Server15P6RetainedParents.ps1']
        for name in names:
            raw=subprocess.check_output([GIT,'-C',str(CACHE),'show',a.root_commit+':Scripts/StructTrain/AxoneTimeLearner/'+name],creationflags=0x08000000)
            need(Path(__file__).with_name(name).read_bytes().replace(b'\r\n',b'\n')==raw,'unpublished_source:'+name)
        open_process=C.WinDLL('kernel32',use_last_error=True).OpenProcess
        open_process.restype=W.HANDLE;open_process.argtypes=[W.DWORD,W.BOOL,W.DWORD]
        owner=open_process(0x1000|0x100000,False,13244)
        need(owner and api.identity(owner)==dict(executable=sys.executable,creation_filetime='134409042467864614'),
            'p4_owner_identity_changed')
        def stage(name):
            state['phase']=name.lower();save()
            with (out/(name.lower()+'.stdout.log')).open('xb') as stdout,(out/(name.lower()+'.stderr.log')).open('xb') as stderr:
                r=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',
                    str(Path(__file__).with_name(names[1])),'-RootCommit',a.root_commit,'-Stage',name],
                    stdout=stdout,stderr=stderr,creationflags=0x08000000)
            state[name.lower()+'_returncode']=r.returncode;save();need(r.returncode==0,name.lower()+'_failed_no_retry')
        stage('Prepare');state['phase']='waiting_for_p4_queue_natural_closure';save()
        pointer=CTL/'p4-remaining-193-queue-01/controller/result.json'
        while True:
            try:queue=json.loads(pointer.read_bytes())
            except json.JSONDecodeError:
                need(api.running(owner),'p4_owner_closed_without_terminal_record');time.sleep(1);continue
            need(queue['producer_root']=='72b045f969637fbd891cac79ad871dd77be1ac4c' and
                queue['original_training_repeated'] is False and queue['primary_claims_released'] is False,'p4_queue_scope')
            if queue['finished']:
                need(queue['complete'] is True,'p4_queue_failed_no_build')
                if not api.running(owner):break
            else:need(api.running(owner),'p4_owner_closed_without_completion')
            time.sleep(30)
        stage('Build');state['phase']='waiting_for_owned_build_helpers';save();deadline=time.monotonic()+60
        while api.pids(own_job)!=[os.getpid()]:
            need(time.monotonic()<deadline,'owned_build_helpers_did_not_close');time.sleep(1)
        state.update(complete=True,phase='sdk_built_25_cpp_admission_pending')
    except Exception:state['error']=traceback.format_exc()
    finally:
        if owner:api.close(owner)
        if own_job:api.close(own_job)
        state['finished']=True;save()
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
