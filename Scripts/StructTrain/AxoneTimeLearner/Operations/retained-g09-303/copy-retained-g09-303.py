"""Copy closed g09 Native bytes before cleanup; leave all mappings and outcomes unchanged."""
import ast
from contextlib import ExitStack
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper()=='RYZEN7-5825U'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
D=Path(r'\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'retained-g09-copy303-source-01'
OWNER=C/'retained-g09-copy303-owner-01'
OUT=C/'retained-g09-copy303-01'
CACHE=C/'retained-g09-copy303-git-01'
GIT=Path(r'C:\Program Files\Git\cmd\git.exe')
NAME='peer-main-b80d969b-g09-n14-01'
LOCAL=Path(r'C:\Projects\nmsdk-axone-staging')/NAME
AUDIT=C/'retained-g09-audit294-03/verification.json'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')
sys.path[:0]=[str(SDK),str(SDK/SCRIPTS)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch


def read(path):
    path=Path(path); assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as f: return dict(path=str(path),bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode(); assert len(raw)<=1024**2
    with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path); module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def inventory(root):
    root=Path(root); result={}
    for path in sorted(root.rglob('*')):
        assert not path.is_symlink() and not path.is_junction()
        if path.is_file(): result[path.relative_to(root).as_posix()]={k:v for k,v in record(path).items() if k!='path'}
    assert len(result)<=30000
    return result


def copy_closed(source,dest,maximum):
    before=inventory(source); total=sum(r['bytes'] for r in before.values());assert total<=maximum
    dest.mkdir(parents=True,exist_ok=True)
    for name,row in before.items():
        target=dest/name;target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists(): assert {k:v for k,v in record(target).items() if k!='path'}==row
        else:
            with (source/name).open('rb') as src,target.open('xb') as dst: shutil.copyfileobj(src,dst,1024**2)
    assert inventory(source)==before==inventory(dest)
    digest=hashlib.sha256(json.dumps(before,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return dict(file_count=len(before),total_bytes=total,inventory_sha256=digest)


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_retained_g09_closed_primary_copy',finished=False,complete=False,models_executed=False,
        Native_repeated=False,Train_repeated=False,original_result_modified=False,forced_disconnect=False,
        network_mapping_changed=False,user_Y_mapping_changed=False,numeric_reader_executed=False,
        group_result_published=False,node_poller_resumed=False,scientific_matrix_complete=False)
    try:
        own=read(OWN/'source.json'); mine=record(__file__);assert {k:mine[k] for k in ('bytes','sha256')}==own['entry_record']
        package=own['pack'];pack=C/package['name'];assert {k:record(pack)[k] for k in ('bytes','sha256')}=={k:package[k] for k in ('bytes','sha256')}
        assert not CACHE.exists()
        result=subprocess.run([str(GIT),'init','--bare','--initial-branch=axone_metadata',str(CACHE)],capture_output=True,creationflags=0x08000000)
        assert result.returncode==0
        with pack.open('rb') as f: result=subprocess.run([str(GIT),'-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        save(OUT/'git-import.json',dict(returncode=result.returncode,stdout=result.stdout.decode(errors='replace'),stderr=result.stderr.decode(errors='replace')))
        assert result.returncode==0
        raw=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',own['root_commit']+':'+own['workspace_path']],creationflags=0x08000000)
        assert raw==Path(__file__).read_bytes();ast.parse(raw)
        audit_path=C/'audit-retained-g09-294-03.py'
        raw=subprocess.check_output([str(GIT),'-C',str(CACHE),'show','942091216467f515ec6954454eb2b2618e116f54:'+SCRIPTS+'Operations/retained-g09-294/audit-retained-g09-294-03.py'],creationflags=0x08000000)
        assert raw==audit_path.read_bytes(); a=load('retained295_auditor',audit_path)
        proof=read(AUDIT); owner=read(C/'retained-g09-audit294-owner-03/result.json')
        assert owner['finished'] and owner['complete'] and a.natural(owner['owned_job']) and owner['verification']==record(AUDIT)
        assert proof['finished'] and proof['complete'] and proof['actual_native_passes']==10 and proof['all_twenty_jobs_currently_closed']
        assert record(AUDIT)['sha256']=='839c2c5d125de9ecd1f3f3c1a492440a961be71689d8e2d0094e648dcdfb0605'
        for r in proof['original_documents']: assert record(r['path'])==r
        old=read(LOCAL/'result.json');before=source_closure(SDK);assert before['root']['head']==old['compiled_root_commit']
        bundle=Path(r'\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Exchange\Control')/NAME
        index=read(bundle/'index.json');assert index['group_ordinal']==9 and len(index['contracts'])==10
        jobs=[];total_limit=0
        for row,case in zip(index['contracts'],proof['cases']):
            assert row['case_id']==case['case_id']
            for key in ('outer_job','native','inner_job','runtime'): assert record(case[key]['path'])==case[key]
            jobs.extend((read(case['outer_job']['path'])['job_name'],read(case['inner_job']['path'])['job_name']))
            contract=read(bundle/row['filename']);assert contract['attempt_id']==case['attempt_id']
            total_limit+=contract['execution_limits']['maximum_primary_bytes']+1024**3
        assert len(set(jobs))==20 and record(D/'archive.root.json')['sha256']=='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'
        central=D/'Experiments'/NAME;assert not central.exists() and shutil.disk_usage(D).free>=64*1024**3+total_limit
        with ExitStack() as stack:
            stack.enter_context(exclusive_dispatch(C/'main-peer-queue-node-n14.lock'))
            stack.enter_context(exclusive_dispatch(C/'local-evaluation-admission-worker.lock'))
            state['kernel_before']=a.job_snapshot(jobs);drive=a.drive_snapshot()
            assert drive['error']==2250 or (drive['error']==0 and drive['remote'].casefold()==old['archive_drive']['remote'].casefold())
            assert old['archive_drive']['created_by_this_control'] and old['archive_drive']['release_error_code']==2401
            state['mapping_before_copy']=drive
            copies=[]
            for row,case in zip(index['contracts'],proof['cases']):
                contract=read(bundle/row['filename']);attempt=case['attempt_id']
                copied=copy_closed(LOCAL/'NativeChecks'/attempt,D/'NativeChecks'/attempt,contract['execution_limits']['maximum_primary_bytes']+1024**3)
                copies.append(dict(case_id=case['case_id'],attempt_id=attempt,**copied))
                save(OUT/('copied-'+attempt+'.json'),copies[-1])
            for r in proof['original_documents']: assert record(r['path'])==r
            state['kernel_after_copy']=a.job_snapshot(jobs);after_drive=a.drive_snapshot()
            assert source_closure(SDK)==before and after_drive==drive and not central.exists()
            state.update(complete=True,producer_root=own['root_commit'],original_audit=record(AUDIT),
                original_group=record(LOCAL/'result.json'),mapping_after_copy=after_drive,
                all_twenty_jobs_closed=True,copies=copies,primary_copy_complete=True,
                copied_native_cases=10,copied_bytes=sum(r['total_bytes'] for r in copies),full_numeric_reading_still_required=True,
                separate_cleanup_and_group_consolidation_still_required=True,unchanged_poller_may_be_resumed=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];OWNER.mkdir(exist_ok=False)
    state=dict(kind='axone_retained_g09_primary_copy_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'retained-g09-copy303-job-01',
            memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=14400) as owned:job=owned.wait()
        state['owned_job']=job;proof=read(OUT/'verification.json');state['verification']=record(OUT/'verification.json')
        assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']
        assert proof['finished'] and proof['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
