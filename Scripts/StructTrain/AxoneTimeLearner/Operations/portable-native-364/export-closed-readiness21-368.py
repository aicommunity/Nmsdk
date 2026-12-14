"""Wait for the original readiness21 handles, then copy its closed bytes to .15."""
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import traceback

assert socket.gethostname().upper() == 'RYZEN7-5825U'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
OWN = C/'readiness21-export368-source-01'
OUT = C/'readiness21-export368-01'
OWNER = C/'readiness21-export368-owner-01'
META = C/'readiness21-export368-git-01'
NATIVE = Path(r'C:\Projects\nmsdk-axone-staging\readiness21-686-n14-01')
DATA = Path(r'Y:\Nmsdk-AxoneTimeLearner-Data')
CENTRAL = DATA/'NativeChecks/readiness21-686-n14-01'
SHARED_REVIEW = DATA/'Reviews/readiness21-export368-01'
NATIVE_OWNER = C/'portable-native364-owner-01/result.json'
NATIVE_SOURCE = C/'portable-native364-source-01'
PACKAGE = Path(r'C:\Projects\nmsdk-axone-readiness21-326-01')
GIT = Path(r'C:\Program Files\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''), GIT_NO_LAZY_FETCH='1')
sys.path[:0] = [str(OWN), str(SDK)]
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path, maximum=1024**2):
    path = Path(path);assert 0 < path.stat().st_size <= maximum
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as stream: return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value, *, mutable=False):
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False)+'\n').encode()
    assert len(raw) <= 64*1024**2
    with Path(path).open('wb' if mutable else 'xb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec);sys.modules[name] = module;spec.loader.exec_module(module)
    return module


def declaration():
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    assert not META.exists()
    done = subprocess.run([str(GIT),'init','--bare','--initial-branch=axone_metadata',str(META)], capture_output=True, creationflags=0x08000000)
    assert done.returncode == 0
    pack = OWN/own['pack']['name'];assert record(pack) == {key:own['pack'][key] for key in ('bytes','sha256')}
    with pack.open('rb') as stream:
        done = subprocess.run([str(GIT),'-C',str(META),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
    assert done.returncode == 0
    (META/'shallow').write_text(own['root_commit']+'\n',encoding='ascii')
    for row in own['files']:
        path = OWN/row['name'];assert record(path) == {key:row[key] for key in ('bytes','sha256')}
        raw = subprocess.check_output([str(GIT),'-C',str(META),'show',own['root_commit']+':'+row['workspace_path']],creationflags=0x08000000)
        assert raw == path.read_bytes()
    raw=(OWN/'closure-policy.json').read_bytes()
    assert record(OWN/'closure-policy.json')==own['policy_record']
    assert subprocess.check_output([str(GIT),'-C',str(META),'show',own['bin_commit']+':'+own['policy_workspace_path']],
        creationflags=0x08000000)==raw
    policy=json.loads(raw)
    assert policy['kind']=='axone_readiness21_closed_consolidation_protocol' and policy['schema_version']==1
    assert policy['compiled_root']=='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
    assert policy['native_producer_root']=='28f28b7450c00f073ebcdc96400889c3250bc365'
    assert policy['limits']==dict(memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=90000)
    assert policy['maximum_primary_bytes']==8*1024**3 and policy['maximum_files']==1000000
    assert policy['models_executed'] is False and policy['native_repeated'] is False and policy['full_P8_accepted'] is False
    return own


def wait_original():
    """Retain read-only handles; never stop or attach the original Native to our Job."""
    api = _Windows();kernel = ctypes.WinDLL('kernel32',use_last_error=True)
    opening = kernel.OpenProcess;opening.argtypes = [api.W.DWORD,api.W.BOOL,api.W.DWORD];opening.restype = api.W.HANDLE
    handles = [];started = time.monotonic()
    try:
        if not NATIVE_OWNER.exists():
            for pid,created in ((5712,'134411766234287930'),(22888,'134411759820249011')):
                handle = opening(0x00101000,False,pid)
                if handle:
                    handles.append((pid,handle));assert api.identity(handle)['creation_filetime'] == created
            assert handles or NATIVE_OWNER.exists(), 'original_handles_missing_without_terminal_owner'
        while True:
            if NATIVE_OWNER.exists():
                owner = read(NATIVE_OWNER)
                if owner.get('finished') is True and owner.get('owned_job',{}).get('all_processes_closed') is True:
                    assert not any(api.running(handle) for _,handle in handles)
                    return owner
            assert time.monotonic()-started < 88000, 'original_native_owner_wait_limit_no_new_native'
            live = [pid for pid,handle in handles if api.running(handle)]
            save(OUT/'wait.json',dict(phase='waiting_for_original_native_closure',retained_handle_pids=[pid for pid,_ in handles],
                original_processes_confirmed_live=live,monotonic_wait_seconds=time.monotonic()-started,
                models_stopped=False,models_repeated=False),mutable=True)
            time.sleep(15)
    finally:
        for _,handle in handles: api.close(handle)


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_closed_readiness21_byte_consolidation',complete=False,models_executed=False,
                 native_repeated=False,full_P8_accepted=False,original_node_files_modified=False)
    try:
        own = declaration();portable = load('readiness21_copy_io368',OWN/'portable_readiness21.py')
        contract = load('readiness21_copy_contract368',OWN/'portable_readiness21_native.py')
        portable.MAX_BYTES = contract.PRIMARY;portable.MAX_MEMBERS = 1000000
        marker = read(DATA/'archive.root.json')
        assert marker['archive_id'] == portable.ARCHIVE and marker['volume_serial'] == 'CC129017'
        before = source_closure(SDK)
        owner = wait_original();original = read(NATIVE/'result.json');contract.terminal(original)
        process = read(NATIVE/'native-gate/process/result.json');identity = read(NATIVE/'native-gate/process/owned-process.json')
        assert process['all_processes_closed'] and identity['pid'] == 5712
        assert identity['creation_filetime'] == process['process_times']['creation_filetime'] == '134411766234287930'
        assert owner['owned_job']['process_times']['creation_filetime'] == '134411759820249011'
        expected_claim = dict(bytes=5684,sha256='2eb8a03f9b6d86dd78fe27eabbeb2434e2528f7f8bd2eba5640c4a7b7c35cd2e')
        assert record(NATIVE/'first-native-claim.json') == record(CENTRAL/'first-native-claim.json') == expected_claim
        contract.claim(read(NATIVE/'first-native-claim.json'))
        files = portable.inventory(NATIVE);expected = dict(files)
        sources = {name:portable.io_path(NATIVE/name) for name in files}
        assert record(PACKAGE/'attestation/diagnostic-contract.json') == contract.RECIPE
        extras = {'node-owner/result.json':NATIVE_OWNER,
                  'node-inputs/diagnostic-contract.json':PACKAGE/'attestation/diagnostic-contract.json',
                  'node-inputs/runtime-template.json':PACKAGE/'attestation/runtime-template.json'}
        for prefix,folder in (('source',NATIVE_SOURCE),('worker',C/'portable-native364-job-01')):
            for name in portable.inventory(folder):extras['node-owner/'+prefix+'/'+name] = portable.io_path(folder/name)
        for name,path in extras.items():
            assert name not in expected;expected[name] = portable.record(path);sources[name] = path
        total = sum(row['bytes'] for row in expected.values());assert total <= contract.PRIMARY
        assert shutil.disk_usage(DATA).free >= 64*1024**3+total
        existing = portable.inventory(CENTRAL);assert set(existing) <= set(expected)
        for name,row in existing.items():assert row == expected[name]
        copied = 0
        for name,row in expected.items():
            target = portable.io_path(CENTRAL/name);target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():
                with sources[name].open('rb') as incoming,target.open('xb') as outgoing:
                    while block := incoming.read(1024**2):
                        copied += len(block);assert copied <= contract.PRIMARY;outgoing.write(block)
            assert portable.record(target) == row
        assert portable.inventory(CENTRAL) == expected and portable.inventory(NATIVE) == files
        assert source_closure(SDK) == before
        save(OUT/'canonical-files.json',expected)
        state.update(complete=True,producer_root=own['root_commit'],original_native_files=len(files),canonical_files=len(expected),
            canonical_bytes=total,all_files_sha_verified=True,old_node_owner_closed=True,
            original_native_checks_passed=original['native_checks_passed'],original_owned_job=owner['owned_job'],
            original_process=process,canonical_inventory_record=record(OUT/'canonical-files.json'),
            central_seal_quantity_and_independent_reading_still_required=True)
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_closed_readiness21_copy_owner',complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'readiness21-export368-job-01',
                         memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=90000) as owned:
            job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        state['complete']=(job['all_processes_closed'] and job['returncode']==0 and job['validity']=='valid'
                          and not job['descendants_terminated'] and read(OUT/'verification.json')['complete'])
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;state['central_receipt_publication_requires_separate_marker']=True
    save(OWNER/'result.json',state)
    if state['complete']:
        SHARED_REVIEW.mkdir(exist_ok=False)
        for source,name in ((OWNER/'result.json','copy-owner.json'),(OUT/'verification.json','copy-verification.json'),
                            (OUT/'canonical-files.json','canonical-files.json')):
            with source.open('rb') as incoming,(SHARED_REVIEW/name).open('xb') as outgoing:shutil.copyfileobj(incoming,outgoing,1024**2)
            assert record(source)==record(SHARED_REVIEW/name)
        save(SHARED_REVIEW/'publication.json',dict(complete=True,producer_root=own['root_commit'],native_repeated=False,
            files={name:record(SHARED_REVIEW/name) for name in ('copy-owner.json','copy-verification.json','canonical-files.json')}))
    return 0 if state['complete'] else 1


if __name__ == '__main__':raise SystemExit(main())
