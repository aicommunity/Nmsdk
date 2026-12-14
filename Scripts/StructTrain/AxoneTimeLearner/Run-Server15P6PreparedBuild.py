"""Build the prepared SDK after all four remaining P4 Native groups close; no models."""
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
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
ROOT='3b311fbefe3e79be936a25271cb6a2340bc5e0f7'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def read(path):return json.loads(Path(path).read_bytes())
def need(v,r):
    if not v:raise RuntimeError('p6_prepared_build_'+r)


def p4_closed():
    for ordinal in (16,17,18,19):
        path=CTL/f'p4-last-four-195-h{ordinal}-native-01/controller/result.json'
        try:value=read(path)
        except (FileNotFoundError,json.JSONDecodeError):return False
        need(value.get('kind')=='axone_registered_p4_batch_controller' and value.get('schema_version')==1 and
            value.get('group')==ordinal and value.get('phase')=='native' and value.get('previous_training_repeated') is False,
            'p4_controller_scope_changed')
        if not value.get('finished'):return False
        need(value.get('complete') is True,'p4_native_controller_failed_no_build')
        job=value['native_group_owned_job']
        need(job['all_processes_closed'] is True and job['returncode']==0 and job['descendants_terminated'] is False,
            'p4_native_job_not_naturally_closed')
    return not (DATA/'Locks/native-worker.lock.group-active.json').exists()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--producer-root',required=True);p.add_argument('--profile',type=Path,required=True)
    p.add_argument('--own-job-name',required=True);a=p.parse_args()
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15')
    need(re.fullmatch('[0-9a-f]{40}',a.producer_root),'exact_producer')
    sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(r'C:\Projects\nmsdk-axone-sdks')/ROOT[:8]))
    os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    name='Scripts/StructTrain/AxoneTimeLearner/'+Path(__file__).name
    raw=subprocess.check_output([GIT,'-C',str(CACHE),'show',a.producer_root+':'+name],creationflags=0x08000000)
    need(Path(__file__).read_bytes().replace(b'\r\n',b'\n')==raw,'unpublished_waiter')
    profile=a.profile.resolve(strict=True)
    original=subprocess.check_output([GIT,'-C',str(CACHE),'show',ROOT+':Scripts/StructTrain/AxoneTimeLearner/Build-Server15P6RetainedParents.ps1'],creationflags=0x08000000)
    need(profile.read_bytes().replace(b'\r\n',b'\n')==original,'changed_build_profile')
    prepared=read(CTL/('p6-retained-prepare-'+ROOT[:8]+'-01/state.json'))
    need(prepared['root_commit']==ROOT and prepared['finished'] is True and prepared['complete'] is True,'prepared_source_required')
    out=a.output.resolve();need(out.is_relative_to(CTL) and not out.exists(),'fresh_controller');out.mkdir()
    state=dict(kind='axone_prepared_p6_build_controller',schema_version=1,root_commit=ROOT,producer_root=a.producer_root,
        finished=False,complete=False,phase='waiting_for_p4_native_closure',models_executed=False,main_p6_executed=False)
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    api=_Windows();own_job=None;save()
    try:
        need(re.fullmatch(r'Local\\AxoneWorker-[0-9a-f-]{36}',a.own_job_name),'owned_job_name')
        opener=C.WinDLL('kernel32',use_last_error=True).OpenJobObjectW
        opener.restype=W.HANDLE;opener.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR]
        own_job=opener(0x4,False,a.own_job_name)
        need(own_job and os.getpid() in api.pids(own_job),'owned_job_membership')
        while not p4_closed():time.sleep(10)
        state['phase']='building_prepared_sdk';save()
        with (out/'build.stdout.log').open('xb') as stdout,(out/'build.stderr.log').open('xb') as stderr:
            q=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(profile),
                '-RootCommit',ROOT,'-Stage','Build'],stdout=stdout,stderr=stderr,creationflags=0x08000000)
        state['build_returncode']=q.returncode;save();need(q.returncode==0,'build_failed_no_retry')
        state['phase']='waiting_for_owned_build_helpers';save();deadline=time.monotonic()+900
        while api.pids(own_job)!=[os.getpid()]:
            need(time.monotonic()<deadline,'build_helpers_not_closed');time.sleep(1)
        build=read(CTL/('p6-retained-build-'+ROOT[:8]+'-01/state.json'))
        need(build['finished'] and build['complete'] and build['full_sdk_compiled'],'build_terminal_proof_required')
        state.update(complete=True,phase='sdk_built_25_cpp_admission_pending')
    except Exception:state['error']=traceback.format_exc()
    finally:
        if own_job:api.close(own_job)
        state['finished']=True;save()
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
