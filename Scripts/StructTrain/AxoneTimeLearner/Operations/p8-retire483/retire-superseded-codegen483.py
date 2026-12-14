"""Retire only superseded480's verified Job after preserving OBJ/EXE records.

No PID-only kill, process-name search, foreign task, compiler, model, Native,
reservation or old-file rewrite. The original supervisor remains alive and
records its own negative closure; successful480 compilation is not replayed.
"""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/4683d09e-p7read-01'
CACHE=C.parent/'nmsdk-axone-timelearner'
OWN=C/'p8-retire483-source-01'
OUT=D/'Reviews/p8-retire480-483-01'
JOB=C/'p8-retire480-483-job-01'
OLD=C/'p8-historical480-job-01'
BUILD=D/'Reviews/p8-historical480-build-01'
PID=2836
FT='134413594992120953'
NAME='Local\\AxoneWorker-3cd7a330-0d2a-474e-a427-841e4fb3dc0d'
ROOT='24c7f021e857ad9e2a9d8241ceedd717ee75f301'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')


def need(value,reason):
    if not value:raise ValueError('P8_retire483_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)), 'private_regular_file')
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for raw in iter(lambda:stream.read(1024**2),b''):digest.update(raw)
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'input_changed')
    return dict(bytes=before.st_size,sha256=digest.hexdigest())


def read(path):
    need(0<Path(path).stat().st_size<=1024**2,'json_bound');return json.loads(Path(path).read_bytes())


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=1024**2 and Path(path).parent==OUT,'own_output')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(commit,name,repo=CACHE):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=30,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=1024**2,'published_source');return done.stdout


def declaration():
    own,policy=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_superseded_codegen483_source' and len(own['files'])==1,'source_schema')
    row=own['files'][0];path=OWN/row['name']
    need(row['name']==Path(__file__).name and record(path)=={k:row[k] for k in ('bytes','sha256')} and
        path.read_bytes()==Path(__file__).read_bytes()==blob(own['root_commit'],row['workspace_path']),'exact_entry')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and
        policy==dict(kind='axone_P8_superseded_codegen483_protocol',schema_version=1,
            target_pid=PID,target_creation_filetime=FT,target_job=NAME,target_root=ROOT,
            target_job_only=True,original_supervisor_must_remain_alive=True,compiled_artifacts_preserved=True,
            models_allowed=False,compiler_allowed=False,native_allowed=False,sqlite_writes_allowed=False,
            P7_results_required=False,scientific_P8_admitted=False,
            limits=dict(memory_bytes=1024**3,maximum_processes=4,maximum_wall_seconds=180)), 'published_scope')
    return own


def worker():
    state=dict(complete=False,finished=False,target_job_terminated=False,models_executed=False,compiler_executed=False,
        native_executed=False,foreign_jobs_touched=False,old_files_modified=False,scientific_P8_admitted=False)
    api=job=process=None;handles=[]
    try:
        need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
        os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
        source=declaration();identity,request=read(OLD/'owned-process.json'),read(OLD/'request.json')
        need(identity['pid']==PID and identity['creation_filetime']==FT and identity['job_name']==request['job_name']==NAME and
            request['arguments']==['--worker'] and request['working_directory']==str(OLD) and
            (request['memory_bytes'],request['maximum_processes'],request['maximum_wall_seconds'])==(6*1024**3,16,7200),'original480_identity')
        entry=Path(request['entry']['path']);python=Path(request['python']['path'])
        for path,ref in ((entry,request['entry']),(python,request['python'])):
            need(record(path)==dict(bytes=ref['size'],sha256=ref['sha256']),'original_entry_and_python')
        need(entry.read_bytes()==blob(ROOT,'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-codegen480/compile-historical-requests480.py'),
            'original_controller_bytes')
        obj=read(BUILD/'native-object.json');exe=read(BUILD/'linked-executable.json')
        need(obj['compile_result']==read(BUILD/'compile-native-result.json') and obj['compile_result']['returncode']==0 and
            read(BUILD/'link-result.json')['returncode']==0 and exe['test_bodies_executed'] is False and
            read(BUILD/'linked-inventory.json')==dict(test_ids=['AxoneArborHistoricalRequestMatrix.DecodesEveryPublishedRequestWithoutCreatingModels'],
                test_bodies_executed=False,scientific_P8_accepted=False),'compile_and_list_only_completed')
        protected={}
        for item in (obj['object'],exe['executable']):
            need(record(item['path'])=={k:item[k] for k in ('bytes','sha256')},'actual_artifacts');protected[item['path']]=record(item['path'])
        state.update(producer_root=source['root_commit'],producer_bin=source['bin_commit'],compiled_artifacts=protected)
        sys.path.insert(0,str(SDK))
        from Scripts.StructTrain.TimeLearner.windows_process import _Windows
        api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        opening=kernel.OpenJobObjectW;opening.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR];opening.restype=api.W.HANDLE
        open_process=kernel.OpenProcess;open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];open_process.restype=api.W.HANDLE
        if not (OLD/'result.json').exists():
            job=opening(0x0004|0x0008,False,NAME);api.check(job)
            process=open_process(0x1000|0x100000,False,PID);api.check(process)
            actual=api.identity(process);member=api.W.BOOL();api.check(api.in_job(process,job,ctypes.byref(member)))
            limits=api.limits(job);members=api.pids(job)
            need(api.running(process) and actual==dict(executable=str(python.resolve(strict=True)),creation_filetime=FT) and member.value and
                PID in members and 520 not in members and request['parent_pid'] not in members and os.getpid() not in members and
                1<=len(members)<=16 and limits['memory_bytes']==6*1024**3 and limits['maximum_processes']==16,'exact_retained_job_handle')
            children=[]
            for pid in members:
                if pid==PID:continue
                handle=open_process(0x1000|0x100000,False,pid);api.check(handle);handles.append(handle)
                child=api.identity(handle);need(Path(child['executable']).name.lower() in ('conhost.exe','vctip.exe'), 'only_retired_compiler_auxiliaries')
                children.append(dict(pid=pid,identity=child))
            evidence=dict(identity=identity,current_kernel_identity=actual,job_name=NAME,kernel_members=members,limits=limits,
                compiler_auxiliaries=children,protected_artifacts=protected,original_supervisor_pid=request['parent_pid'],
                original_supervisor_in_target_job=False,reason='Superseded C++ body is not admitted for first Native; corrected481 is staged.')
            save(OUT/'before-explicit-retirement.json',evidence)
            need(api.identity(process)==actual and api.running(process) and set(api.pids(job))==set(members),'target_changed_before_retirement')
            api.check(api.terminate_job(job,0xC000013A));state['target_job_terminated']=True
            deadline=time.monotonic()+15
            while api.running(process) or api.pids(job):
                need(time.monotonic()<deadline,'target_job_closure_timeout');time.sleep(.05)
        deadline=time.monotonic()+45
        while not (OLD/'result.json').is_file():
            need(time.monotonic()<deadline,'original_supervisor_result_pending');time.sleep(.1)
        closed=read(OLD/'result.json')
        need(closed['all_processes_closed'] is True and closed['job_name']==NAME and
            closed['process_times']['creation_filetime']==FT and int(closed['process_times']['exit_filetime'])>int(FT),'actual_original_closure')
        need(all(record(path)==ref for path,ref in protected.items()),'artifacts_changed')
        state.update(complete=True,original_job_result=closed,original_job_result_record=record(OLD/'result.json'),
            original_negative_not_promoted=True,old480_native_admitted=False,corrected481_not_started_by_this_program=True)
    except Exception:state['error']=traceback.format_exc()
    finally:
        for handle in handles:
            if api:api.close(handle)
        if process and api:api.close(process)
        if job and api:api.close(job)
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_retirement');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=1024**3,maximum_processes=4,maximum_wall_seconds=180) as job:closed=job.wait()
    save(OUT/'owner.json',closed)
    return 0 if closed['execution']=='completed' and closed['returncode']==0 and closed['all_processes_closed'] and not closed['descendants_terminated'] else 1


if __name__=='__main__':raise SystemExit(main())
