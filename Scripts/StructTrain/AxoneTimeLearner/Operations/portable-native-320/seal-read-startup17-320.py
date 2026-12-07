"""Seal, account and independently read the copied negative Native17 on .15."""
import ast
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace

assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\d23db61e');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'startup17-seal320-source-01';OWNER=C/'startup17-seal320-owner-01';OUT=D/'Reviews/startup17-seal320-01'
NATIVE=D/'NativeChecks/startup17-d23-n14-01';TOOLS=D/'Reviews/portable-native316-source-01/tools'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''));sys.path.insert(0,str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as stream:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    OUT.mkdir(exist_ok=False);state=dict(kind='axone_closed_startup17_seal_and_independent_reading',finished=False,complete=False,
        models_executed=False,native_repeated=False,full_P8_accepted=False,algorithm_passed=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];ast.parse(Path(__file__).read_bytes())
        for item in own['packs']:
            path=C/item['name'];assert record(path)=={key:item[key] for key in ('bytes','sha256')}
            with path.open('rb') as stream:done=subprocess.run([str(GIT),'-C',str(CACHE),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        def blob(root,path):return subprocess.check_output([str(GIT),'-C',str(CACHE),'show',root+':'+path],creationflags=0x08000000)
        assert blob(own['root_commit'],own['workspace_path'])==Path(__file__).read_bytes()
        for name,value in own['inputs'].items():assert record(OWN/name)==value
        copied=read(OWN/'copy-verification.json');copy_owner=read(OWN/'copy-owner.json')
        assert copied['complete'] and copied['all_files_sha_verified'] and copied['native_repeated'] is False
        assert copied['canonical_inventory_record']==record(OWN/'canonical-files.json')
        assert copy_owner['finished'] and copy_owner['complete'] and natural(copy_owner['owned_job'])
        expected=read(OWN/'canonical-files.json');before=source_closure(SDK)
        for name in ('Seal-Server15Attempt.py','portable_startup17_native.py'):
            assert (TOOLS/name).read_bytes()==blob('72907e4b8f2874b9a7cecc7424a84f79aadf66fc','Scripts/StructTrain/AxoneTimeLearner/'+name)
        accepted=read(D/'Reviews/portable-native316-source-01/verification.json');accepted_owner=read(C/'portable-native316-owner-01/result.json')
        assert accepted['complete'] and accepted['source_tests']==dict(tests_run=12,failures=0,errors=0,skipped=0)
        assert accepted_owner['complete'] and natural(accepted_owner['owned_job'])
        seal=load('startup17_independent_sealer320',TOOLS/'Seal-Server15Attempt.py')
        contract=load('startup17_independent_contract320',TOOLS/'portable_startup17_native.py')
        actual,total=seal.inventory(NATIVE,8*1024**3,1000000);assert actual==expected and total==copied['canonical_bytes']
        document=read(NATIVE/'result.json');contract.terminal(document)
        process=read(NATIVE/'native-gate/process/result.json');identity=read(NATIVE/'native-gate/process/owned-process.json')
        assert identity['pid']==14708 and identity['creation_filetime']==process['process_times']['creation_filetime']=='134411160332300254'
        assert process['all_processes_closed'] and not process['descendants_terminated'] and process['returncode']==1
        assert process['validity']=='valid' and process['runtime_provenance']=='loaded_files_captured' and process['cooperative_capture']=='completed'
        independent=audit_junit(NATIVE/'native-gate/native.xml',list(contract.TESTS),full_names=True)
        assert independent==document['gate']['inventory'] and independent['observed']==17 and len(independent['failed_test_ids'])==16
        save(OUT/'independent-engineering-reading.json',dict(complete=True,inventory=independent,original_negative_outcomes_preserved=True,
            loaded_files_capture_present=True,all_owned_native_jobs_closed=True,new_model_execution=False,full_P8_accepted=False))
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',attempt=NATIVE,role='native',
                seal_id=NATIVE.name,maximum_bytes=8*1024**3,maximum_files=1000000))
            pointer_path=D/'Seals'/NATIVE.name/'pointer.archive.json'
            seal.verify(SimpleNamespace(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=pointer_path,
                maximum_bytes=8*1024**3,maximum_files=1000000))
        pointer=read(pointer_path);claim=read(NATIVE/'first-native-claim.json')
        ticket=claim['capacity_admission']['ticket'];pool=DiskCapacity(ticket['registry_directory'])
        settlement=pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
        assert not settlement['exceeded_reservation'] and not settlement['over_capacity'] and source_closure(SDK)==before
        state.update(complete=True,producer_root=own['root_commit'],native_cases=17,native_failed=16,native_passed=1,
            independent_engineering_reading_complete=True,canonical_files=pointer['file_count'],canonical_bytes=pointer['total_bytes'],
            archive_pointer_record=record(pointer_path),capacity_settlement=settlement,compiled_sdk_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_closed_startup17_seal_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/startup17-seal320-job-01',
            memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and read(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
