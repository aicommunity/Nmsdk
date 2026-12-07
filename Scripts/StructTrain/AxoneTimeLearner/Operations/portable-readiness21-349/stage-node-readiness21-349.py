"""Stage one exact portable SDK/runtime on .14; never start Native or a compiler."""
import ast
from contextlib import ExitStack
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time
import traceback
import uuid
import zipfile

assert socket.gethostname().upper()=='RYZEN7-5825U';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
OWN=C/'readiness21-node349-source-01';OWNER=C/'readiness21-node349-owner-01';OUT=C/'readiness21-node349-stage-01'
META=C/'readiness21-node349-git-01';SHARED_BASE=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Readiness21')
GIT=Path(r'C:\Program Files\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
sys.path[:0]=[str(OWN),str(BASE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch


def read(path,maximum=1024**2):
    path=Path(path);assert 0<path.stat().st_size<=maximum
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value,replace=False):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    if replace:
        path=Path(path);temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp');temp.write_bytes(raw)
        deadline=time.monotonic()+5
        while True:
            try:os.replace(temp,path);return
            except PermissionError as error:
                if getattr(error,'winerror',None) not in (5,32,33) or time.monotonic()>=deadline:raise
                time.sleep(.025)
    with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())


def progress(value):save(OUT/'progress.json',dict(utc_unix=time.time(),**value),replace=True)


def git(*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(META),*args],creationflags=0x08000000)


def natural(job):return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_portable_readiness349_node_staging',finished=False,complete=False,models_executed=False,
        native21_started=False,compiler_executed=False,own_or_user_drive_changed=False,original_g09_promoted=False,
        scientific_numeric_equivalence_attested=False,full_P8_accepted=False)
    try:
        kernel=ctypes.WinDLL('kernel32',use_last_error=True);current=kernel.GetCurrentProcess
        current.argtypes=[];current.restype=ctypes.c_void_p
        priority=kernel.SetPriorityClass;priority.argtypes=[ctypes.c_void_p,ctypes.c_uint32];priority.restype=ctypes.c_int
        assert priority(current(),0x4000),'below_normal_priority'
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];ast.parse(Path(__file__).read_bytes())
        assert type(own['bundle_directory']) is str and re.fullmatch(r'326-[0-9]{2}',own['bundle_directory'])
        shared=SHARED_BASE/own['bundle_directory']
        assert not META.exists()
        done=subprocess.run([str(GIT),'init','--bare','--initial-branch=axone_metadata',str(META)],capture_output=True,creationflags=0x08000000);assert done.returncode==0
        pack=OWN/own['pack']['name'];assert record(pack)=={k:own['pack'][k] for k in ('bytes','sha256')}
        with pack.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(META),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
        (META/'shallow').write_text(own['root_commit']+'\n',encoding='ascii')
        assert git('show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        for row in own['files']:
            path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            assert git('show',own['root_commit']+':'+row['workspace_path'])==path.read_bytes()
            if path.suffix=='.py':ast.parse(path.read_bytes())
        assert git('rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
        policy_path='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-readiness21-node-stage-v2.json'
        assert git('show',own['bin_commit']+':'+policy_path)==(OWN/'launch-policy.json').read_bytes()
        policy=read(OWN/'launch-policy.json')
        assert policy['kind']=='axone_portable_readiness21_node_stage' and policy['runtime_execution_allowed'] is False
        assert policy['limits']==dict(memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=3600)
        assert policy['only_new_private_index_stat_caches_may_change'] is True and policy['expected_source_tests']==33
        for name in ('source-qualification-owner.json','source-qualification.json'):
            assert record(OWN/name)==own['source_qualification_records'][name]
        qualification,qualification_owner=read(OWN/'source-qualification.json'),read(OWN/'source-qualification-owner.json')
        assert qualification['finished'] is True and qualification['complete'] is True and qualification['producer_root']==own['root_commit']
        assert qualification['source_tests']==dict(tests_run=33,failures=0,errors=0,skipped=0)
        assert qualification_owner['finished'] is True and qualification_owner['complete'] is True and natural(qualification_owner['owned_job'])
        assert {k:qualification_owner['verification'][k] for k in ('bytes','sha256')}==own['source_qualification_records']['source-qualification.json']
        import portable_readiness21 as portable
        import portable_parallel_inventory as parallel
        import portable_index_cache as index_cache
        assert Path(portable.__file__).resolve()==(OWN/'portable_readiness21.py').resolve()
        for module in (parallel,index_cache):assert Path(module.__file__).resolve().parent==OWN
        old={n:source_closure(BASE.parent/n) for n in ('0af2f8e0','2afbe214','b80d969b','d23db61e')}
        assert record(OWN/'expected-index.json')==own['index_record']==record(shared/'index.json')
        index=read(OWN/'expected-index.json')
        assert index['kind']=='axone_portable_readiness21_bundle_index' and index['producer_root']==own['bundle_root_commit'] and index['compiled_root']==portable.ROOT
        assert own['bundle_directory']=='326-03' and own['bundle_root_commit']=='ab92c207037ad6cb9b34869aea2ce2c52c709204'
        for name in ('bundle-owner.json','bundle-verification.json'):
            assert record(OWN/name)==own['bundle_records'][name]
        bundle_owner,bundle_proof=read(OWN/'bundle-owner.json'),read(OWN/'bundle-verification.json')
        assert bundle_owner['finished'] is True and bundle_owner['complete'] is True and natural(bundle_owner['owned_job'])
        assert bundle_proof['finished'] is True and bundle_proof['complete'] is True and bundle_proof['source_and_retained_unchanged'] is True
        assert bundle_proof['producer_root']==own['bundle_root_commit'] and bundle_proof['index']==dict(
            path=r'E:\Nmsdk-AxoneTimeLearner-Exchange\Readiness21\326-03\index.json',**own['index_record'])
        assert {k:bundle_owner['verification'][k] for k in ('bytes','sha256')}==own['bundle_records']['bundle-verification.json']
        assert index['models_executed'] is index['native21_started'] is index['runtime_execution_allowed'] is False
        assert index['contents']['name']=='contents.json' and index['package']['name']=='readiness21.zip'
        assert record(shared/'contents.json')=={k:index['contents'][k] for k in ('bytes','sha256')}
        value=portable.validate(read(shared/'contents.json',64*1024**2))
        assert value['producer_root']==own['bundle_root_commit'] and len(value['files'])==index['member_count'] and value['total_bytes']==index['uncompressed_bytes']
        marker=read(Path(r'Y:\Nmsdk-AxoneTimeLearner-Data\archive.root.json'))
        assert marker['archive_id']==portable.ARCHIVE and marker['volume_serial']=='CC129017' and marker['computer']=='AQUA3060'
        assert shutil.disk_usage('C:/').free>=64*1024**3+2*portable.MAX_BYTES
        for path in (portable.SDK,portable.RUNTIME,portable.PACKAGE):
            assert not path.exists()
            for parent in path.parents:assert not parent.is_symlink() and not parent.is_junction()
        archive=OUT/'readiness21.zip';shutil.copyfile(shared/'readiness21.zip',archive)
        assert record(archive)=={k:index['package'][k] for k in ('bytes','sha256')}
        for path in (portable.SDK,portable.RUNTIME,portable.PACKAGE):path.mkdir(parents=True,exist_ok=False)
        total=0;last=time.monotonic()
        with zipfile.ZipFile(archive) as source:
            infos=source.infolist();assert len(infos)==len(value['files']) and len({i.filename for i in infos})==len(infos)
            assert {i.filename for i in infos}==set(value['files'])
            for ordinal,info in enumerate(infos):
                portable.member(info.filename);row=value['files'][info.filename]
                assert not info.is_dir() and not info.flag_bits&1 and ((info.external_attr>>16)&0o170000) in (0,0o100000)
                assert info.file_size==row['bytes'];target=portable.io_path(portable.destination(info.filename))
                target.parent.mkdir(parents=True,exist_ok=True)
                sha=hashlib.sha256();member_bytes=0
                with source.open(info) as inp,target.open('xb') as out:
                    while block:=inp.read(1024**2):
                        total+=len(block);member_bytes+=len(block);assert total<=value['total_bytes'];out.write(block);sha.update(block)
                assert dict(bytes=member_bytes,sha256=sha.hexdigest())==row
                now=time.monotonic()
                if now-last>=5:progress(dict(stage='extract',files=ordinal+1,expected_files=len(infos),bytes=total));last=now
        assert total==value['total_bytes']
        # A file-only ZIP omits the empty refs directories of detached SDK Git
        # stores. Recreate only this fixed Git structure; no file/HEAD changes.
        for name in value['files']:
            if name.startswith('sdk/') and name.endswith('/.git/HEAD'):
                meta=portable.destination(name).parent
                for directory in ('refs/heads','refs/tags','objects/info'):(meta/directory).mkdir(parents=True,exist_ok=True)
        template=read(portable.PACKAGE/'attestation/runtime-template.json')
        sdk_before={name[4:]:row for name,row in value['files'].items() if name.startswith('sdk/')}
        def sdk_inventory(root):return parallel.inventory(root,workers=8,progress=progress)
        cache_proof,sdk_after=index_cache.refresh(portable.SDK,template['source_closure'],sdk_before,
            git_program=GIT,inventory=sdk_inventory,progress=progress)
        save(OUT/'private-index-cache.json',cache_proof)
        assert parallel.inventory(portable.RUNTIME,workers=8)==value['runtime_files']
        assert source_closure(portable.SDK)==template['source_closure']
        assert template['source_closure']['root']['head']==portable.ROOT
        assert template['source_closure']['Bin']['head']==portable.BIN and template['source_closure']['Libraries/Nmsdk-PulseLib']['head']==portable.PULSE
        assert record(portable.PACKAGE/'compiler/cl.exe')==dict(bytes=template['compiler']['size'],sha256=template['compiler']['sha256'])
        actual={'sdk/'+name:row for name,row in portable.functional(sdk_after).items()}
        for label,base in (('runtime',portable.RUNTIME),('attestation',portable.PACKAGE/'attestation'),('compiler',portable.PACKAGE/'compiler')):
            actual.update({label+'/'+name:row for name,row in portable.functional(parallel.inventory(base,workers=8)).items()})
        assert actual==portable.functional(value['files'])
        assert old=={n:source_closure(BASE.parent/n) for n in old}
        save(OUT/'bundle-index.json',index)
        state.update(complete=True,producer_root=own['root_commit'],bundle_producer_root=own['bundle_root_commit'],compiled_root=portable.ROOT,
            source_closure=template['source_closure'],source_path=str(portable.SDK),runtime_path=str(portable.RUNTIME),
            copied_files=len(value['files']),copied_bytes=total,runtime_files=value['runtime_file_count'],
            index_record=own['index_record'],all_four_previous_axonal_sdks_unchanged=True,complete_functional_inventory_verified=True,
            only_new_private_index_stat_caches_refreshed=True,index_cache_proof=record(OUT/'private-index-cache.json'),
            stage_is_not_native_admission=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_portable_readiness349_node_stage_owner',finished=False,complete=False,models_executed=False)
    state['phase']='waiting_for_p6_host_slot';save(OWNER/'result.json',state);locks=None
    try:
        deadline=time.monotonic()+172800
        while locks is None:
            assert time.monotonic()<deadline,'host_slot_wait_limit_no_sdk_written'
            candidate=ExitStack()
            try:
                candidate.enter_context(exclusive_dispatch(C/'main-peer-queue-node-n14.lock'))
                candidate.enter_context(exclusive_dispatch(C/'local-evaluation-admission-worker.lock'));locks=candidate
            except OSError:candidate.close();time.sleep(2)
        state['phase']='staging';save(OWNER/'result.json',state,replace=True)
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'readiness21-node349-stage-job-01',
            memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=3600) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and read(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    finally:
        if locks is not None:locks.close()
    state['finished']=True;save(OWNER/'result.json',state,replace=True)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
