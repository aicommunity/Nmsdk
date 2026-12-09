"""Collect real310 from closed319 using a complete package; preserve failed375."""
import argparse
import ast
import contextlib
import ctypes
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback
import uuid

assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OLD=C/'postcal-binding367-source-01';SOURCE=OLD/'source'
OWN=C/'accounted-publication431-source-01';OWNER=C/'accounted-publication431-owner-01'
OUT=D/'Reviews/accounted-publication431-01';ATTEMPT=D/'Experiments/accounted-parents310-431-01'
REGISTRY=C/'accounted-parents310-capacity431-v1'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1')
sys.path[:0]=[str(OWN),str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'),str(SOURCE),str(SDK)]
from native_test_extension import record,git
import accounted_parent_publication as publication
from main_capacity import DiskCapacity
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.windows_process import _Windows


def read(path,maximum=1024**2):
    path=Path(path);assert 0<path.stat().st_size<=maximum
    return json.loads(path.read_bytes())


def save(path,value,mutable=False):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=32*1024**2
    path=Path(path);target=path.with_suffix('.next.json') if mutable else path
    with target.open('wb' if mutable else 'xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    if mutable:target.replace(path)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def declaration():
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    for package in own['packs']:
        pack=OWN/package['name'];assert record(pack)=={k:package[k] for k in ('bytes','sha256')}
        with pack.open('rb') as stream:
            done=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0

    for row in own['files']:
        path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
        assert git(GIT,CACHE,'show',row.get('source_commit',own['root_commit'])+':'+row['workspace_path'])==path.read_bytes()
        if path.suffix=='.py':ast.parse(path.read_bytes())
    assert git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])==(OWN/'protocol.json').read_bytes()
    assert record(OWN/'protocol.json')==own['policy_record']
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    policy=read(OWN/'protocol.json');assert policy['kind']=='axone_complete_package_parent_catalog_successor_protocol'
    assert policy['limits']==dict(memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=7200)
    assert policy['model_execution_allowed'] is False and policy['compiler_execution_allowed'] is False
    for key in ('proof','owner'):
        ref=policy['qualification'][key];assert record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')}
    qualified=read(policy['qualification']['proof']['path']);owner=read(policy['qualification']['owner']['path'])
    assert qualified['complete'] and owner['complete'] and publication.natural(owner['owned_job'])
    assert qualified['source_tests']==dict(tests_run=12,failures=0,errors=0,skipped=0)
    assert qualified['actual_original_authority_observed_read_only']
    for name,ref in policy['qualification']['source_records'].items():assert record(OWN/name)==ref
    gate=policy['finalization_qualification']
    for key in ('proof','owner'):
        ref=gate[key];assert record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')}
    checked=read(gate['proof']['path']);closed=read(gate['owner']['path'])
    assert checked['complete'] and closed['complete'] and publication.natural(closed['owned_job'])
    assert checked['source_tests']==dict(tests_run=34,failures=0,errors=0,skipped=0)
    assert checked['actual_live319_refused_before_any_parent_access']
    for name,ref in gate['source_records'].items():assert record(OWN/name)==ref
    assert policy['maximum_archive_bytes']==32*1024**2 and policy['maximum_archive_files']==100
    assert policy['analysis_pool_bytes']==128*1024**2 and policy['data_attempt']==str(ATTEMPT)
    proof=D/'Reviews/postcal-binding367-closed-review-01/verification.json'
    assert record(proof)==policy['closed_projection_review'] and read(proof)['complete']
    old=read(OLD/'source.json');assert old['root_commit']=='0876b31443b08f9822a10947f12544d60a5326d1'
    for row in old['files']+old['bin_files']:
        if row['name'].startswith('source/'):assert record(OLD/row['name'])=={k:row[k] for k in ('bytes','sha256')}
    predecessor=policy['original375']
    for key in ('owner','proof'):
        ref=predecessor[key];assert record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')}
    failed=read(predecessor['owner']['path']);failure=read(predecessor['proof']['path'])
    job=failed['owned_job']
    assert failed['finished'] and not failed['complete'] and failure['finished'] and not failure['complete']
    assert job['execution']=='process_error' and job['returncode']==1 and job['validity']=='valid'
    assert job['all_processes_closed'] and not job['descendants_terminated']
    assert job['process_times']['creation_filetime']=='134411986942315849'
    assert 'FileNotFoundError' in failure['error'] and 'Analyze-Server15RobustnessBatch.py' in failure['error']
    assert not (D/'Reviews/accounted-publication375-01/publication.json').exists()
    dependency=policy['added_reader']
    path=OWN/'Analyze-Server15RobustnessBatch.py'
    assert record(path)==dependency['record']
    assert path.read_bytes()==git(GIT,CACHE,'show',dependency['commit']+':'+dependency['workspace_path'])
    # Exercise the formerly absent lazy import before any reservation/collection.
    probe=load('publisher431_parent_reader_import',path)
    assert callable(probe.training_provenance)

    return own,policy


def wait_original(catalogue):
    original=read(catalogue.OWNER_PATH)
    if original.get('finished') is True:return dict(already_terminal_before_wait=True,original_process_not_adopted=True)
    windows=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    handle,identity=publication.open_original(windows,kernel,10720,'134411169634910052')
    try:
        while True:
            save(OUT/'progress.json',dict(phase='waiting_for_original319',original_identity=identity,
                original_process_not_adopted=True,models_executed=False,unix_time=time.time()),mutable=True)
            state=windows.wait(handle,30000)
            if state==0:break
            assert state==258
    finally:windows.close(handle)
    deadline=time.monotonic()+300
    while True:
        try:
            if read(catalogue.OWNER_PATH).get('finished') is True:break
        except (OSError,json.JSONDecodeError):pass
        assert time.monotonic()<deadline,'original_owner_publication_missing_after_natural_exit'
        time.sleep(.5)
    return dict(original_identity=identity,retained_original_handle_signalled=True,original_process_not_adopted=True)


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_accounted_parent_catalog_publication_worker',complete=False,models_executed=False,
        compiler_executed=False,training_repeated=False,p6_full_numeric_completion=False,
        scientific_matrix_complete=False,p7_computations_executed=False,
        selected_parent_still_requires_full_archive_verification=True)
    try:
        own,policy=declaration();before=source_closure(SDK)
        import accounted_parent_catalog as catalogue
        import accounted_parent_collection as collection
        import accounted_parent_finalization as finalization
        import retained_p7_parent as retained
        import bind_robustness_batches as bindings
        state['original_wait']=wait_original(catalogue)
        state['original375_negative_preserved']=True
        state['previously_missing_import_verified_before_collection']=True
        controls={key:dict(path=str(path),**record(path)) for key,path in catalogue.CONTROL_PATHS.items()}
        catalogue.read_controls(controls)  # Mandatory before reservation/parent traversal.
        adapter=load('accounted375_output_archive',OWN/'Seal-Server15Attempt.py')
        data,_,_=adapter.root_identity(D,catalogue.legacy.ARCHIVE);assert data==D
        pool=DiskCapacity(REGISTRY) if REGISTRY.exists() else DiskCapacity.create(REGISTRY,D,catalogue.legacy.ARCHIVE,'CC129017',128*1024**2)
        ticket=pool.reserve(ATTEMPT.name,'accounted_parents310',own['root_commit'],32*1024**2,str(uuid.uuid4()),purpose='analysis')
        state['capacity_ticket']=dict(path=str(ticket),**record(ticket))
        pool.admit(ticket,case_id='accounted_parents310',root_commit=own['root_commit'],storage_id=catalogue.legacy.ARCHIVE,
            minimum_bytes=32*1024**2,purpose='analysis')
        assert record(collection.LOCAL_CLOSEOUT)==policy['local_fifty_closeout']
        local=read(collection.LOCAL_CLOSEOUT)
        codec=load('accounted375_codec',SOURCE/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py')
        collector=collection.Collector(D,adapter,codec,bindings.source_inputs(SOURCE),
            on_progress=lambda value:save(OUT/'progress.json',value,mutable=True))
        reader_hash=record(OWN/'accounted_parent_catalog.py')['sha256']
        value=finalization.collect(collector,controls,local,own['root_commit'],reader_hash)
        assert not ATTEMPT.exists();ATTEMPT.mkdir()
        save(ATTEMPT/'result.json',value)
        arguments=argparse.Namespace(data_root=D,archive_id=catalogue.legacy.ARCHIVE,attempt=ATTEMPT,role='analysis',
            seal_id=ATTEMPT.name,maximum_bytes=32*1024**2,maximum_files=100)
        with contextlib.redirect_stdout(io.StringIO()):adapter.seal(arguments)
        pointer_path=D/'Seals'/ATTEMPT.name/'pointer.archive.json'
        with contextlib.redirect_stdout(io.StringIO()):adapter.verify(argparse.Namespace(data_root=D,archive_id=catalogue.legacy.ARCHIVE,
            verify_pointer=pointer_path,maximum_bytes=32*1024**2,maximum_files=100))
        reference=publication.reference(value,catalogue.legacy.pointer_ref(D,pointer_path))
        handed=catalogue.handoff(D,reference,adapter,retained.input_adapter())
        assert handed['global_parent_catalog_admitted'] and handed['selected_parent_still_requires_full_archive_verification']
        save(OUT/'draft-reference.json',reference)
        assert source_closure(SDK)==before
        assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=policy['maximum_review_output_bytes']
        state.update(complete=True,producer_root=own['root_commit'],parent_count=310,complete_numeric_parent_count=300,
            partial_numeric_parent_count=10,global_parent_catalog_admitted=True,compiled_sdk_unchanged=True,
            archive_pointer=dict(path=str(pointer_path),**record(pointer_path)),draft_reference_record=record(OUT/'draft-reference.json'),
            sources_verified=len(collector.contexts),all_parent_metadata_collected_without_models=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state=dict(kind='axone_accounted_parent_publication_owner',complete=False,finished=False,models_executed=False,
        producer_root=own['root_commit'])
    marker=None
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'accounted-publication431-job-01',
            memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=7200) as owned:job=owned.wait()
        state['owned_job']=job;proof=read(OUT/'verification.json');proof_record=record(OUT/'verification.json')
        state['worker_verification']=proof_record
        if publication.natural(job) and proof['complete']:
            pointer_path=Path(proof['archive_pointer']['path'])
            assert record(pointer_path)=={k:proof['archive_pointer'][k] for k in ('bytes','sha256')}
            pointer=publication.small_json(pointer_path)
            ticket_path=Path(proof['capacity_ticket']['path'])
            assert record(ticket_path)=={k:proof['capacity_ticket'][k] for k in ('bytes','sha256')}
            ticket=publication.small_json(ticket_path)
            settlement=DiskCapacity(ticket['registry_directory']).commit_analysis_closed(ticket['token'],pointer,job)
            state['capacity_settlement']=settlement
            assert not settlement['exceeded_reservation'] and not settlement['over_capacity']
            draft=OUT/'draft-reference.json';assert record(draft)==proof['draft_reference_record']
            reference=publication.small_json(draft)
            with (OUT/'reference.json').open('xb') as stream:stream.write(draft.read_bytes());stream.flush();os.fsync(stream.fileno())
            state['complete']=True
            marker=(reference,record(OUT/'reference.json'),proof,proof_record,settlement)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    if marker is not None and state['complete']:
        try:
            reference,ref_record,proof,proof_record,settlement=marker
            value=publication.publication(reference,ref_record,state,record(OWNER/'result.json'),proof,proof_record,settlement)
            value.update(owner_path=str(OWNER/'result.json'),worker_verification_path=str(OUT/'verification.json'),
                reference_path=str(OUT/'reference.json'),archive_pointer_path=proof['archive_pointer']['path'])
            save(OUT/'publication.json',value)  # Last: never advertise draft or unclosed Job.
        except Exception:
            save(OUT/'publication-error.json',dict(complete=False,error=traceback.format_exc(),models_repeated=False));return 1
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
