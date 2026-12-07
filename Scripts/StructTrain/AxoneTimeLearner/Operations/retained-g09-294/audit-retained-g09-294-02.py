"""Read retained g09 Native/Job evidence; never retry or change the mapping."""
import ast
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

assert socket.gethostname().upper() == 'RYZEN7-5825U'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
CACHE = C / 'retained-g09-audit294-git-02'
OWN = C / 'retained-g09-audit294-source-02'
OWNER = C / 'retained-g09-audit294-owner-02'
OUT = C / 'retained-g09-audit294-02'
NAME = 'peer-main-b80d969b-g09-n14-01'
LOCAL = Path(r'C:\Projects\nmsdk-axone-staging') / NAME
REGISTRY = C / NAME
GIT = Path(r'C:\Program Files\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
sys.path[:0] = [str(SDK), str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path = Path(path); assert 0 < path.stat().st_size <= 1024**2
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as f: return dict(path=str(path), bytes=path.stat().st_size, sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path, value):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode(); assert len(raw)<=1024**2
    with Path(path).open('xb') as f: f.write(raw); f.flush(); os.fsync(f.fileno())


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and
        job['all_processes_closed'] is True and job['descendants_terminated'] is False)


def job_snapshot(names):
    api=_Windows(); kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    opening=kernel.OpenJobObjectW; opening.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR]; opening.restype=api.W.HANDLE
    rows=[]
    for name in names:
        handle=opening(4,False,name)
        if not handle:
            code=ctypes.get_last_error(); assert code==2, (name,code)
            rows.append(dict(job_name=name,kernel_state='object_absent',pids=[]))
        else:
            try:
                pids=api.pids(handle); assert pids==[], (name,pids)
                rows.append(dict(job_name=name,kernel_state='present_empty',pids=pids))
            finally: api.close(handle)
    return rows


def drive_snapshot():
    from ctypes import wintypes as W
    mpr=ctypes.WinDLL('mpr',use_last_error=True)
    get=mpr.WNetGetConnectionW; get.argtypes=[W.LPCWSTR,W.LPWSTR,ctypes.POINTER(W.DWORD)]; get.restype=W.DWORD
    value=ctypes.create_unicode_buffer(32768); length=W.DWORD(len(value)); error=int(get('E:',value,ctypes.byref(length)))
    return dict(local_drive='E:',error=error,remote=value.value if error==0 else None,mapping_changed=False,forced_disconnect=False)


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_retained_g09_readonly_audit',finished=False,complete=False,models_executed=False,
        native_repeated=False,training_repeated=False,original_failure_promoted=False,mapping_changed=False,
        full_numeric_reading_attested=False,consolidation_executed=False,scientific_matrix_complete=False)
    try:
        declaration=read(OWN/'source.json'); mine=record(__file__)
        assert {k:mine[k] for k in ('bytes','sha256')}==declaration['entry_record']
        package=declaration['pack']; path=C/package['name']; assert {k:record(path)[k] for k in ('bytes','sha256')}=={k:package[k] for k in ('bytes','sha256')}
        frozen_before_clone=source_closure(SDK)
        assert not CACHE.exists()
        cloned=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','clone','--bare','--shared','--no-hardlinks',str(SDK),str(CACHE)],capture_output=True,creationflags=0x08000000)
        save(OUT/'git-clone.json',dict(returncode=cloned.returncode,stdout=cloned.stdout.decode(errors='replace'),stderr=cloned.stderr.decode(errors='replace'),source_sdk_changed=False))
        assert cloned.returncode==0 and source_closure(SDK)==frozen_before_clone
        with path.open('rb') as f:
            loaded=subprocess.run([str(GIT),'-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        save(OUT/'git-import.json',dict(returncode=loaded.returncode,stdout=loaded.stdout.decode(errors='replace'),stderr=loaded.stderr.decode(errors='replace')))
        assert loaded.returncode==0
        raw=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',declaration['root_commit']+':'+declaration['workspace_path']],creationflags=0x08000000)
        assert raw==Path(__file__).read_bytes(); ast.parse(raw)
        before=source_closure(SDK)
        node_path=C/'peer-main-queue236-node-n14-01/result.json'; node=read(node_path)
        original_path=LOCAL/'result.json'; original=read(original_path); protected={str(p):record(p) for p in (node_path,original_path)}
        assert node['finished'] is True and node['complete'] is False and node['phase']=='closed_group_requires_review_no_automatic_model_retry'
        observed=next(r for r in node['groups'] if r['group_ordinal']==9)
        assert observed['finished'] and observed['group_exit_observed'] and observed['returncode']==1 and not observed['consolidated_closed_group']
        assert observed['process_times']['creation_filetime']==observed['process_identity']['creation_filetime']
        assert int(observed['process_times']['exit_filetime'])>int(observed['process_times']['creation_filetime'])
        assert original['finished'] and not original['complete'] and original['all_owned_worker_jobs_closed'] and original['group_ordinal']==9
        mapping=original['archive_drive']
        assert mapping['created_by_this_control'] and not mapping['released'] and mapping['release_error_code']==2401
        assert mapping['local_drive']=='E:' and mapping['remote']==r'\\10.245.1.15\E' and 'group_and_alias_closed' in original['error']
        group=original['group_result']; gid=group['group_id']; directory=REGISTRY/'groups'/gid
        manifest=read(directory/'manifest.json'); closed=read(directory/'state.json')
        assert group['all_owned_worker_jobs_closed'] and group['all_workers_completed'] and len(group['workers'])==10
        assert closed['state']=='closed' and closed['closure']['mode']=='owned_jobs_closed' and len(closed['closure']['jobs'])==10
        bundle=Path(r'\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Exchange\Control')/NAME
        index=read(bundle/'index.json'); assert index['group_ordinal']==9 and index['execution_node']=='RYZEN7-5825U'
        assert [r['case_id'] for r in index['contracts']]==[r['case_id'] for r in manifest['workers']]
        rows=[]; jobs=[]
        for ordinal,row in enumerate(index['contracts']):
            contract_path=bundle/row['filename']; contract=read(contract_path)
            assert {k:record(contract_path)[k] for k in ('bytes','sha256')}=={k:row[k] for k in ('bytes','sha256')}
            case=row['case_id']; attempt=contract['attempt_id']; assert attempt==f'peer-main-b80d969b-{90+ordinal:03d}-01'
            outer=group['workers'][case]; assert natural(outer)
            root=LOCAL/'NativeChecks'/attempt
            native=read(root/'result.json'); inner=read(root/'native-gate/process/result.json')
            assert natural(inner) and inner['child_resumed'] is True and inner['cooperative_capture']=='completed' and inner['runtime_provenance']=='loaded_files_captured'
            assert native['complete'] and native['native_checks_passed'] and native['models_executed'] and not native['training_repeated']
            assert native['execution_node']=='RYZEN7-5825U' and native['selected_test_id']==contract['expected_test_ids'][0]
            assert native['source_commit']==index['compiled_root_commit']==before['root']['head']
            assert native['producer_root_commit']==index['producer_root_commit'] and native['gate']['assertion_status']=='passed'
            runtime=read(root/'runtime.json'); assert runtime['source_closure']==before
            actual_outer=read(directory/('w'+str(ordinal))/'result.json'); assert actual_outer==outer
            jobs.extend((outer['job_name'],inner['job_name']))
            rows.append(dict(case_id=case,attempt_id=attempt,native_checks_passed=True,
                outer_job=record(directory/('w'+str(ordinal))/'result.json'),native=record(root/'result.json'),
                inner_job=record(root/'native-gate/process/result.json'),runtime=record(root/'runtime.json')))
        assert len(set(jobs))==20
        first=job_snapshot(jobs); time.sleep(.25); second=job_snapshot(jobs)
        drive=drive_snapshot(); assert drive['error'] in (0,2250)
        if drive['error']==0: assert drive['remote'].casefold()==mapping['remote'].casefold()
        assert source_closure(SDK)==before and all(record(p)==v for p,v in protected.items())
        state.update(complete=True,producer_root=declaration['root_commit'],original_documents=list(protected.values()),
            cases=rows,actual_native_passes=10,natural_outer_jobs=10,natural_inner_jobs=10,
            kernel_snapshots=[first,second],all_twenty_jobs_currently_closed=True,drive=drive,
            original_mapping_failure=2401,compiled_sdk_unchanged=True,source_ast_checked=True,
            next_action='explicit_postclosure_mapping_release_and_consolidation_no_native_retry')
    except Exception: state['error']=traceback.format_exc()
    state['finished']=True; save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']: return worker()
    assert not sys.argv[1:]; OWNER.mkdir(exist_ok=False)
    state=dict(kind='axone_retained_g09_readonly_audit_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'retained-g09-audit294-job-02',
            memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=1800) as owned: job=owned.wait()
        state['owned_job']=job; proof=read(OUT/'verification.json'); state['verification']=record(OUT/'verification.json')
        assert natural(job) and proof['finished'] and proof['complete']; state['complete']=True
    except Exception: state['error']=traceback.format_exc()
    state['finished']=True; save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__': raise SystemExit(main())
