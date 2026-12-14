"""Finite Python-only Job containment fixtures. No Native/model/claim API."""
import ctypes
import importlib.util
import hashlib
import json
import os
from pathlib import Path
import sys
import time

sys.dont_write_bytecode=True
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\p8-longwall516-01')
sys.path.insert(0,str(SDK))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


bounded=load('P8_cohort593_probe_bounded',Path(__file__).with_name('bounded_windows_job_membership.py'))


def need(condition,reason):
    if not condition:raise ValueError('p8_cohort_probe_'+reason)


def read(path):
    path=Path(path);need(0<path.stat().st_size<=262144,'small_fixture_metadata');return json.loads(path.read_bytes())


def save(path,value):
    path=Path(path);need(not path.exists(),'new_fixture_metadata')
    temporary=path.with_name(path.name+'.publishing')
    with temporary.open('xb') as stream:
        stream.write((json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode());stream.flush();os.fsync(stream.fileno())
    need(temporary.stat().st_size<=262144,'small_fixture_output');temporary.rename(path)


def job_observation(name):
    need(name.startswith('Local\\AxoneWorker-'),'declared_private_named_job')
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    opening=kernel.OpenJobObjectW;opening.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR];opening.restype=api.W.HANDLE
    handle=opening(4,False,name);api.check(handle)
    try:
        belongs=api.W.BOOL();current=ctypes.c_void_p(-1)
        api.check(api.in_job(current,handle,ctypes.byref(belongs)))
        members=bounded.members(api,handle);records=[]
        process_open=kernel.OpenProcess;process_open.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];process_open.restype=api.W.HANDLE
        for pid in members:
            process=process_open(0x1000,False,pid);api.check(process)
            try:records.append(dict(pid=pid,identity=api.identity(process)))
            finally:api.close(process)
        console=Path(r'C:\Windows\System32\conhost.exe')
        with console.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
        return dict(name=name,current_process_is_member=bool(belongs.value),limits=api.limits(handle),
            members=members,member_identities=records,console_image=dict(path=str(console),bytes=console.stat().st_size,sha256=sha),
            current_identity=dict(api.identity(current),pid=os.getpid()))
    finally:api.close(handle)


def wait_release(path,seconds=300.):
    deadline=time.monotonic()+seconds
    while not path.is_file():
        need(time.monotonic()<deadline,'finite_fixture_release_wait');time.sleep(.02)
    need(read(path)['release'] is True,'explicit_owned_fixture_release')


def main():
    need(os.name=='nt' and len(sys.argv)==3 and sys.argv[1] in ('--probe','--leaf'),'explicit_metadata_probe')
    config_path=Path(sys.argv[2]).resolve(strict=True);config=read(config_path);out=Path.cwd()
    request,identity=read(out/'request.json'),read(out/'owned-process.json')
    before=read(out/'before-resume.json')
    need(before['pid']==identity['pid']==os.getpid() and before['creation_filetime']==identity['creation_filetime'] and
        before['job_name']==identity['job_name']==request['job_name'],'registered_before_resume')
    own=job_observation(identity['job_name']);aggregate=job_observation(config['aggregate_job_name'])
    need(own['current_process_is_member'] is aggregate['current_process_is_member'] is True and
        own['limits']['flags']==aggregate['limits']['flags']==8712 and
        own['limits']['memory_bytes']==request['memory_bytes'] and own['limits']['maximum_processes']==request['maximum_processes'],
        'actual_nested_limits_applied_before_fixture_body')
    if sys.argv[1]=='--leaf':
        parent=job_observation(config['case_job_name']);need(parent['current_process_is_member'],'nested_case_job')
        save(out/'ready.json',dict(complete=True,role='leaf',identity=identity,own=own,aggregate=aggregate,parent=parent))
        wait_release(out/'release.json');return 0
    if config['mode']=='oom':
        save(out/'ready.json',dict(complete=True,role='allocation_control',identity=identity,own=own,aggregate=aggregate))
        wait_release(out/'release.json')
        try:unexpected=bytearray(96*1024**2)
        except MemoryError:
            save(out/'memory-limit-observation.json',dict(expected_allocation_refused=True,requested_bytes=96*1024**2,
                actual_case_memory_limit=own['limits']['memory_bytes'],other_processes_terminated=False));return 43
        del unexpected
        save(out/'memory-limit-observation.json',dict(expected_allocation_refused=False));return 99
    leaf_config=dict(config,case_job_name=identity['job_name']);leaf_input=out/'leaf-input.json';save(leaf_input,leaf_config)
    observations=[]
    def register(value):save(out/'leaf-job/before-resume.json',value)
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--leaf',str(leaf_input)],output=out/'leaf-job',
        memory_bytes=128*1024**2,maximum_processes=2,maximum_wall_seconds=330,before_resume=register) as leaf:
        bounded.install(leaf,observations)
        deadline=time.monotonic()+60
        while not (out/'leaf-job/ready.json').is_file():
            need(leaf.poll() is None and time.monotonic()<deadline,'actual_live_leaf_ready');time.sleep(.02)
        save(out/'ready.json',dict(complete=True,role='case',identity=identity,own=own,aggregate=aggregate,
            leaf=read(out/'leaf-job/ready.json')))
        wait_release(out/'release.json');save(out/'leaf-job/release.json',dict(release=True))
        closed=leaf.wait();need(closed['returncode']==0 and closed['all_processes_closed'] and
            closed['descendants_terminated'] is False,'natural_leaf_closure')
    save(out/'leaf-closure.json',dict(complete=True,closed=closed,query_observations=observations))
    return 7 if config['mode']=='nonzero' else 0


if __name__=='__main__':raise SystemExit(main())
