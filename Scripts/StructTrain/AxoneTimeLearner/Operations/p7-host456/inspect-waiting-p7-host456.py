"""Bounded read-only explanation of failed456 waiting-Job predicate.

Expose its inputs instead of declaring the predicate accepted. No callback
can terminate the observed Job. This observation grants no runtime admission.
"""
import ctypes as C
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\4683d09e')
OUT=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p7-waiting456-inspection-01')
JOB=CONTROL/'p7-waiting456-inspection-job-01'


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode();assert len(raw)<=1024**2
    with path.open('xb') as stream:stream.write(raw)


def worker():
    sys.path[:0]=[str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
    p=load('inspection_profile455',CONTROL/'p7-host-control455-source-01/p7_control_host_profile.py')
    o=load('inspection_operations456',CONTROL/'p7-host-control456-source-02/p7_host_control_operations.py')
    proof=p.small_json(Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p7-host-control456-preflight-02\verification.json'))
    assert proof['complete'] is False and proof['source_tests']==dict(tests_run=4,failures=0,errors=0,skipped=0)
    captured=[]
    def observe(identity,current,job_name,members,progress,limits):
        captured.append(dict(identity=identity,current=current,job_name=job_name,members=members,progress=progress,limits=limits))
    o.waiting_identity_valid=observe
    evidence=o.inspect_waiting(p,proof['plan'],callback=None)
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True)
    open_process=kernel.OpenProcess;open_process.restype=api.W.HANDLE
    open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD]
    processes=[]
    for pid in evidence['kernel_members']:
        handle=open_process(0x1000|0x100000,False,pid);api.check(handle)
        try:
            identity=api.identity(handle);path=Path(identity['executable'])
            with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
            processes.append(dict(pid=pid,identity=identity,running=api.running(handle),
                                  executable_bytes=path.stat().st_size,executable_sha256=sha))
        finally:api.close(handle)
    save(OUT/'observation.json',dict(kind='axone_waiting_Job_readonly_observation',
        observation_complete=True,admission_granted=False,models_executed=False,processes_terminated=False,
        failed_predicate_inputs=captured,evidence=evidence,actual_kernel_processes=processes))
    return 0


def main():
    if sys.argv[1:]==['--worker']:return worker()
    OUT.mkdir(exist_ok=False)
    sys.path.insert(0,str(SDK.parent/'686dbaf1'))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
                     memory_bytes=256*1024**2,maximum_processes=16,maximum_wall_seconds=120) as owned:
        result=owned.wait()
    save(OUT/'owner.json',result)
    print(json.dumps(dict(execution=result['execution'],returncode=result['returncode'],
        all_processes_closed=result['all_processes_closed'],descendants_terminated=result['descendants_terminated'])))
    return 0 if result['returncode']==0 and result['all_processes_closed'] and not result['descendants_terminated'] else 1


if __name__=='__main__':raise SystemExit(main())
