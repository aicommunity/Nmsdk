"""Independently verify the retained ZIP and publish an honest schema2 index."""
import ast
import ctypes
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
import unittest
import uuid

OWN=Path(r'C:\Projects\nmsdk-axone-control\closed-readiness356-source-01')
sys.dont_write_bytecode=True;sys.path.insert(0,str(OWN))
import retained_recovery353 as control
C,D=control.C,control.D
OUT=D/'Reviews/closed-readiness356-01'
RETAINED=D/'R31'
SOURCE=Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
PUBLISH=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Readiness21\326-03')
AUX=D/'Reviews/retained-readiness350-bundle-01/package'
PAYLOAD_ROOT='ab92c207037ad6cb9b34869aea2ce2c52c709204'
GIB=1024**3;MIB=1024**2


def read(path,maximum=MIB):return control.read(path,maximum)
def record(path):return control.record(path)
def ref(path):return dict(path=str(path),**record(path))


def save(path,value,new=False):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    assert len(raw)<=64*MIB
    path=Path(path)
    if new:
        with path.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    else:
        temporary=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp');temporary.write_bytes(raw)
        deadline=time.monotonic()+5
        while True:
            try:os.replace(temporary,path);break
            except PermissionError as error:
                if getattr(error,'winerror',None) not in (5,32,33) or time.monotonic()>=deadline:raise
                time.sleep(.025)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def publication(b):
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    for row in own['packs']:
        path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
        with path.open('rb') as stream:
            done=subprocess.run([str(b.GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',
                str(b.CACHE/row['repository_path']),'index-pack','--stdin'],stdin=stream,
                capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
    assert b.git(b.CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
    assert b.git(b.CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    for row in own['files']:
        path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
        assert b.git(b.CACHE,'show',own['root_commit']+':'+row['workspace_path'])==path.read_bytes()
        if path.suffix=='.py':ast.parse(path.read_bytes(),filename=row['workspace_path'])
    policy=read(OWN/'protocol.json')
    assert json.loads(b.git(b.CACHE/'Bin','show',own['bin_commit']+':'+own['protocol_path']))==policy
    assert policy['kind']=='axone_closed_readiness21_independent_verification_protocol'
    assert policy['runtime_execution_allowed'] is False and policy['source_tests_required']==14
    assert policy['payload_producer_root']==PAYLOAD_ROOT and policy['index_schema_version']==2
    assert policy['maximum_memory_bytes']==3*GIB and policy['maximum_wall_seconds']==7200
    assert policy['maximum_processes']==16 and policy['maximum_output_bytes']==128*MIB
    assert policy['minimum_available_physical_bytes']==6*GIB and policy['minimum_free_data_bytes']==64*GIB
    assert policy['legacy_stage349_may_consume_schema2'] is False
    for row in own['dependencies'].values():assert record(row['path'])=={k:row[k] for k in ('bytes','sha256')}
    return own,policy


def inputs(b,policy):
    decoded={}
    for key,row in policy['closed_inputs'].items():
        assert record(row['path'])=={k:row[k] for k in ('bytes','sha256')}
        decoded[key]=read(row['path'])
    old,job,proof=(decoded[k] for k in ('original_owner','original_job','original_proof'))
    assert old['finished'] is True and old['complete'] is False and old['owned_job']==job
    assert job['all_processes_closed'] is True and not job['descendants_terminated']
    assert job['execution']=='process_error' and job['returncode']==1 and job['validity']=='valid'
    assert job['process_times']['creation_filetime']=='134411539477325203'
    assert job['process_times']['exit_filetime']=='134411574568139362'
    assert proof['finished'] is True and proof['complete'] is False and 'retained_namespace_changed' in proof['error']
    owner,forensic=(decoded[k] for k in ('forensic_owner','forensic_proof'))
    assert owner['finished'] is True and owner['complete'] is True and b.natural(owner['owned_job'])
    assert {k:owner['verification'][k] for k in ('bytes','sha256')}=={k:policy['closed_inputs']['forensic_proof'][k] for k in ('bytes','sha256')}
    assert forensic['finished'] is True and forensic['complete'] is True
    assert forensic['full_current_byte_comparison_performed'] is True and forensic['original_manifest_bytes_match'] is True
    assert forensic['expected_files']==forensic['current_files']==113728 and forensic['content_changed_files']==0
    assert forensic['added']==forensic['missing']==forensic['size_changed']==[]
    return decoded


def below_normal():
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.GetCurrentProcess.restype=ctypes.c_void_p
    kernel.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
    kernel.GetPriorityClass.argtypes=[ctypes.c_void_p];kernel.GetPriorityClass.restype=ctypes.c_ulong
    handle=kernel.GetCurrentProcess();assert kernel.SetPriorityClass(handle,0x4000)
    assert kernel.GetPriorityClass(handle)==0x4000
    return 0x4000


def worker(b):
    state=dict(kind='axone_closed_readiness21_independent_verification',complete=False,finished=False,
        models_executed=False,compiler_executed=False,native21_started=False,full_P8_accepted=False,
        new_sdk_copied=False,old_zip_repacked=False,original_failure_reclassified=False)
    try:
        state['actual_priority_class']=below_normal()
        own,policy=publication(b);inputs(b,policy)
        assert b.available_memory()>=6*GIB and b.shutil.disk_usage(D).free>=64*GIB
        assert not (PUBLISH/'index.json').exists()
        sys.path.insert(0,str(OWN))
        import portable_closed_bundle as closed
        import portable_parallel_inventory as parallel
        import portable_readiness21 as portable
        for module in (closed,parallel,portable):assert Path(module.__file__).resolve().parent==OWN
        fixture=OUT/'fixtures';fixture.mkdir();os.environ['AXONE_CLOSED_BUNDLE_FIXTURES']=str(fixture)
        test_module=load('test_portable_closed_bundle',OWN/'test_portable_closed_bundle.py')
        stream=io.StringIO();tests=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test_module))
        (OUT/'source-tests.log').write_bytes(stream.getvalue().encode())
        state['tests']=dict(tests_run=tests.testsRun,failures=len(tests.failures),errors=len(tests.errors),skipped=len(tests.skipped))
        assert state['tests']==dict(tests_run=14,failures=0,errors=0,skipped=0)
        for name in ('portable_parallel_inventory.py','portable_readiness21.py'):
            assert (OWN/name).read_bytes()==(C/'retained-readiness350-source-01'/name).read_bytes()
        seal=load('closed356_root_marker',b.SDK/b.SCRIPTS/'Seal-Server15Attempt.py')
        seal.root_identity(D,portable.ARCHIVE)
        maps={}
        for key,row in policy['original_maps'].items():
            assert record(row['path'])=={k:row[k] for k in ('bytes','sha256')}
            maps[key]=read(row['path'],64*MIB)
        source_files,retained_files=maps['source'],maps['retained']
        assert len(source_files)==113542 and len(retained_files)==113728
        assert portable.functional(retained_files)==source_files
        forensic_dir=D/'Reviews/retained-readiness353-01'
        assert read(forensic_dir/'current-retained-files.json',64*MIB)==retained_files
        checkpoint={name:tuple(value) for name,value in read(forensic_dir/'current-namespace.json',64*MIB).items()}
        assert len(checkpoint)==113728 and all(type(v[0]) is int and type(v[1]) is int for v in checkpoint.values())
        before=parallel.scan(RETAINED);save(OUT/'retained-before-signatures.json',before,new=True)
        delta=closed.namespace_delta(checkpoint,before);save(OUT/'retained-checkpoint-delta.json',delta,new=True)
        assert not any(delta.values()),'retained_changed_since_full_hash353'
        source_before=b.source_closure(SOURCE);assert len(source_before)==8 and source_before['root']['head']==portable.ROOT
        contents_path=PUBLISH/'contents.json';contents_record=record(contents_path)
        value=portable.validate(read(contents_path,64*MIB));assert value['producer_root']==PAYLOAD_ROOT
        assert {k[4:]:v for k,v in value['files'].items() if k.startswith('sdk/')}==retained_files
        last=[0.]
        def progress(phase):
            def update(row):
                now=time.monotonic()
                if now-last[0]>=5 or row.get('members')==row.get('expected_members'):
                    save(OUT/'progress.json',dict(phase=phase,utc_unix=time.time(),**row));last[0]=now
            return update
        archive=closed.verify_zip(PUBLISH/'readiness21.zip',value['files'],progress=progress('closed_zip_sha256'))
        state['zip_verification']=archive;save(OUT/'verification-progress.json',state)
        auxiliary=parallel.inventory(AUX,workers=8,progress=progress('auxiliary'))
        assert auxiliary=={k:v for k,v in value['files'].items() if not k.startswith('sdk/')}
        recipe_name='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/packet-readiness21-686dbaf1-v1/diagnostic-contract.json'
        recipe=b.git(b.CACHE/'Bin','show',own['bin_commit']+':'+recipe_name)
        assert dict(bytes=len(recipe),sha256=hashlib.sha256(recipe).hexdigest())==dict(bytes=9793,sha256=portable.RECIPE_SHA)
        assert recipe==(AUX/'attestation/diagnostic-contract.json').read_bytes()
        contract=load('closed356_original_runtime_contract',own['dependencies']['runtime_contract']['path'])
        gate=Path(own['dependencies']['gate']['path'])
        admission=contract.admit_runtime(json.loads(recipe),SOURCE,gate,data=D,
            runtime=D/'Runtime/686dbaf1-packet-readiness21-projection-01',
            cache=Path(r'C:\Projects\nmsdk-axone-builds\686dbaf1-axone-packet-ready-release-01\CMakeCache.txt'),
            wall_seconds=86400,memory_bytes=8*GIB,partition='all',case_id=None)
        assert admission['runtime_files']==value['runtime_files']
        projection=read(AUX/'attestation/source-projection.json')
        stores=projection['independent_repositories'];assert len(stores)==8
        for row in stores:
            assert row['head']==source_before[row['repository']]['head']
            assert row['full_git_fsck_passed'] is True and row['exact_current_tree_objects_verified'] is True
        source_after=parallel.inventory(SOURCE,workers=8,functional_only=True,progress=progress('source_functional_after'))
        save(OUT/'source-functional-after.json',source_after,new=True)
        assert source_after==source_files,'source_functional_bytes_changed'
        assert b.source_closure(SOURCE)==source_before
        after=parallel.scan(RETAINED);save(OUT/'retained-after-signatures.json',after,new=True)
        delta=closed.namespace_delta(before,after);save(OUT/'retained-before-after-delta.json',delta,new=True)
        assert not any(delta.values()),'retained_signature_changed_during_verification'
        assert record(contents_path)==contents_record
        assert record(PUBLISH/'readiness21.zip')==archive['archive_record']
        assert parallel.inventory(AUX,workers=8)==auxiliary
        inputs(b,policy)
        for row in own['dependencies'].values():assert record(row['path'])=={k:row[k] for k in ('bytes','sha256')}
        index=closed.recovered_index(value,contents_record,archive['archive_record'],writer_root=own['root_commit'],
            original_owner=policy['closed_inputs']['original_owner'],forensic_proof=policy['closed_inputs']['forensic_proof'])
        checks=dict(producer_root=own['root_commit'],payload_producer_root=PAYLOAD_ROOT,
            index_schema_version=2,all_zip_member_sha256_verified=True,
            actual_source_functional_files=len(source_after),source_functional_bytes_equal_original=True,
            retained_complete_signature_stable_since353=True,retained_full_byte_comparison353_reused=True,
            original_namespace350_assertion_passed=False,original_namespace350_cause_proven=False,
            original_negative_owner_preserved=True,all_eight_original_git_store_evidence_preserved=True,
            runtime_artifacts_readmitted_without_execution=True,source_bundle_is_not_native_admission=True)
        save(OUT/'validation-ready.json',dict(kind='axone_closed_readiness21_validation_ready',
            validation_complete=True,final_index_published=False,contents_record=contents_record,
            package_record=archive['archive_record'],source_after_map=ref(OUT/'source-functional-after.json'),
            retained_before=ref(OUT/'retained-before-signatures.json'),
            retained_after=ref(OUT/'retained-after-signatures.json'),**checks),new=True)
        save(OUT/'index-candidate.json',index,new=True)
        # This is the only write to the old publication directory; closed
        # payload/contents/negative owners and the R31 SDK remain unchanged.
        save(PUBLISH/'index.json',index,new=True)
        state.update(complete=True,index=ref(PUBLISH/'index.json'),**checks)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    b=control.base()
    if sys.argv[1:]==['--worker']:return worker(b)
    assert not sys.argv[1:]
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    return control.run_owned(b,Path(__file__),C/'closed-readiness356-owner-01',OUT,
        D/'Reviews/closed-readiness356-job-01',memory=3*GIB,wall=7200,maximum_bytes=128*MIB,
        kind='axone_closed_readiness21_verification_owner',producer_root=own['root_commit'],save_func=save)


if __name__=='__main__':raise SystemExit(main())
