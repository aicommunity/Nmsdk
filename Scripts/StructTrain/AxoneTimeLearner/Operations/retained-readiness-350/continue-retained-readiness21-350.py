"""Verify the closed R31 copy and package it without copying another SDK."""
import ast
import ctypes
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import traceback
import unittest
import uuid
import zipfile

assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
BASE=Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'retained-readiness350-source-01';OWNER=C/'retained-readiness350-owner-01'
OUT=D/'Reviews/retained-readiness350-bundle-01';JOB=D/'Reviews/retained-readiness350-bundle-job-01'
PUBLISH=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Readiness21\326-03');RETAINED=D/'R31'
PREFIX='Scripts/StructTrain/AxoneTimeLearner/'
POLICY='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-readiness21-retained-continuation-v1.json'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
GIB=1024**3;MIB=1024**2
for key in ('GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_OBJECT_DIRECTORY','GIT_COMMON_DIR','GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE'):
    os.environ.pop(key,None)
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
sys.path[:0]=[str(OWN),str(BASE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,build_flags
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import portable_parallel_inventory as parallel
import portable_readiness21 as portable
import portable_git_scope as git_scope

OLD=C/'retained-readiness348-owner-01/result.json'
OLD_PROOF=D/'Reviews/retained-readiness348-bundle-01/verification.json'
OLD_MAPS={
    'source-functional.json':dict(bytes=27619769,sha256='380915f51a108595930fe516dc2326b9635bcee23d6d9f39c8de841af1b1c036'),
    'retained-files.json':dict(bytes=27649663,sha256='8172648361dceae6b45bcf80901f3c02096db3b914457808f51c173e1b3049f4')}


def read(path,maximum=MIB):
    path=Path(path);assert 0<path.stat().st_size<=maximum;return json.loads(path.read_bytes())


def record(path):
    path=parallel.io_path(path)
    with path.open('rb') as stream:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def save(path,value,new=True):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=64*MIB
    path=Path(path)
    if new:
        with path.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    else:
        temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp');temp.write_bytes(raw);deadline=time.monotonic()+5
        while True:
            try:os.replace(temp,path);break
            except PermissionError as error:
                if getattr(error,'winerror',None) not in (5,32,33) or time.monotonic()>=deadline:raise
                time.sleep(.025)


def git(repo,*args):
    return subprocess.check_output([str(GIT),'--no-optional-locks','-c','gc.auto=0','-c','maintenance.auto=false',
        '-C',str(repo),'--work-tree='+str(repo),*args],creationflags=0x08000000)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def predecessor():
    path=OLD;old=read(path);job=old['owned_job'];proof=read(OLD_PROOF)
    assert record(path)==dict(bytes=1264,sha256='1d300d1be20498123e1de16fb42834b3492c1329c6c9a14977cc027d293f1b98')
    assert record(OLD_PROOF)==dict(bytes=2356,sha256='ef332734a047ef581e3dd5d77860d0c4a0d1ca85db0344e6f4be4b005a705a1a')
    assert old['finished'] is True and old['complete'] is False and job['all_processes_closed'] is True
    assert job['execution']=='process_error' and job['validity']=='valid' and job['returncode']==1 and job['descendants_terminated'] is False
    assert job['job_name']==r'Local\AxoneWorker-dcdfb051-5b13-44da-ab19-d3cd1466fa94'
    assert job['process_times']['creation_filetime']=='134411510585611371' and job['process_times']['exit_filetime']=='134411527580545382'
    assert proof['finished'] is True and proof['complete'] is False and proof['models_executed'] is False
    assert proof['source_tests']==dict(tests_run=26,failures=0,errors=0,skipped=0)
    assert 'in independent_stores' in proof['error'] and 'AssertionError' in proof['error'] and RETAINED.is_dir()
    return dict(owner=dict(path=str(path),**record(path)),verification=dict(path=str(OLD_PROOF),**record(OLD_PROOF)),
        closed_job=job,original_negative_preserved=True)


def bindings():
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    for row in own['packs']:
        pack=OWN/row['name'];assert record(pack)=={k:row[k] for k in ('bytes','sha256')}
        with pack.open('rb') as stream:
            done=subprocess.run([str(GIT),'-C',str(CACHE/row['repository_path']),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
    assert git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
    assert git(CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    for row in own['files']:
        path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
        assert git(CACHE,'show',own['root_commit']+':'+row['workspace_path'])==path.read_bytes()
        if path.suffix=='.py':ast.parse(path.read_bytes())
    policy=json.loads(git(CACHE/'Bin','show',own['bin_commit']+':'+POLICY))
    assert policy['kind']=='axone_retained_readiness21_package_continuation' and policy['runtime_execution_allowed'] is False
    assert policy['compiled_root_commit']==portable.ROOT and policy['retained_input']==str(RETAINED) and policy['new_bundle_directory']=='326-03'
    assert policy['limits']==dict(memory_bytes=3*GIB,maximum_processes=16,maximum_wall_seconds=7200)
    assert policy['hash_threads']==8 and policy['copy_new_sdk'] is False and policy['maximum_new_bytes']==6*GIB
    assert policy['reused_inventory_records']==OLD_MAPS and policy['new_source_tests']==5 and policy['prior_source_tests_reused']==26
    return own,policy


def progress(label):
    def update(value):save(OUT/'progress.json',dict(phase=label,utc_unix=time.time(),**value),new=False)
    return update


def inventory(root,label,*,functional=False):
    return parallel.inventory(root,workers=8,functional_only=functional,progress=progress(label))


def independent_stores(source,closure,retained_files):
    records=[];pack_total=0
    for ordinal,(name,state) in enumerate(closure.items()):
        progress('git-audit-'+name)(dict(stage='current_tree',repository_ordinal=ordinal))
        original=source if name=='root' else source/name;target=RETAINED if name=='root' else RETAINED/name
        meta=target/'.git';assert meta.is_dir()
        shallow=git_scope.shallow_boundary((meta/'shallow').read_bytes(),state['head'])
        assert not(meta/'objects/info/alternates').exists() and not(meta/'objects/info/http-alternates').exists()
        assert Path(git(target,'rev-parse','--git-dir').decode().strip()).name=='.git'
        assert git(target,'rev-parse','HEAD').decode().strip()==state['head']
        expected={state['head'],git(original,'rev-parse',state['head']+'^{tree}').decode().strip()}
        for entry in git(original,'ls-tree','-r','-t','-z',state['head']).split(b'\0'):
            if not entry:continue
            header,_=entry.split(b'\t',1);mode,kind,oid=header.decode().split()
            if kind in ('tree','blob'):expected.add(oid)
            else:assert kind=='commit' and mode=='160000'
        actual=set(git(target,'cat-file','--batch-all-objects','--batch-check=%(objectname)').decode().splitlines())
        assert actual==expected,'independent_current_tree_objects'
        with (OUT/('git-fsck-'+str(ordinal)+'.stdout.log')).open('xb') as stdout,(OUT/('git-fsck-'+str(ordinal)+'.stderr.log')).open('xb') as stderr:
            done=subprocess.run([str(GIT),'--no-optional-locks','-c','gc.auto=0','-C',str(target),'--work-tree='+str(target),
                'fsck','--full','--no-reflogs','--no-dangling'],stdout=stdout,stderr=stderr,creationflags=0x08000000)
        assert done.returncode==0,'independent_git_fsck'
        prefix=('.git/' if name=='root' else name+'/.git/')+'objects/pack/'
        pack_bytes=sum(row['bytes'] for path,row in retained_files.items() if path.startswith(prefix) and path.endswith('.pack'))
        assert pack_bytes>0;pack_total+=pack_bytes
        records.append(dict(repository=name,head=state['head'],tree_objects_and_blobs=len(expected),pack_bytes=pack_bytes,
            independent_git_directory=True,explicit_shallow_boundary=state['head'],published_history_rewritten=False,
            full_git_fsck_passed=True,exact_current_tree_objects_verified=True,shallow_boundary=shallow))
    return records,pack_total


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_retained_readiness21_bundle_preparation',finished=False,complete=False,models_executed=False,
        native21_started=False,compiler_executed=False,old_inventory_repeated=False,full_P8_accepted=False,
        copied_new_sdk=False,retained_namespace_written=False)
    try:
        kernel=ctypes.WinDLL('kernel32',use_last_error=True);current=kernel.GetCurrentProcess
        current.argtypes=[];current.restype=ctypes.c_void_p
        priority=kernel.SetPriorityClass;priority.argtypes=[ctypes.c_void_p,ctypes.c_uint32];priority.restype=ctypes.c_int
        assert priority(current(),0x4000),'below_normal_priority'
        actual_priority=kernel.GetPriorityClass;actual_priority.argtypes=[ctypes.c_void_p];actual_priority.restype=ctypes.c_uint32
        state['actual_priority_class']=actual_priority(current());assert state['actual_priority_class']==0x4000
        own,policy=bindings();state['predecessor']=predecessor();fixtures=OUT/'fixtures';fixtures.mkdir()
        os.environ['AXONE_PORTABLE_FIXTURE_ROOT']=str(fixtures)
        stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromModule(load('test_portable_shallow_boundary',OWN/'test_portable_shallow_boundary.py'))
        tests=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);(OUT/'source-tests.log').write_text(stream.getvalue(),encoding='utf-8')
        state['source_tests']=dict(tests_run=tests.testsRun,failures=len(tests.failures),errors=len(tests.errors),skipped=len(tests.skipped))
        assert state['source_tests']==dict(tests_run=5,failures=0,errors=0,skipped=0)
        old_tools=C/'retained-readiness348-source-01'
        for name in ('portable_parallel_inventory.py','portable_readiness21.py'):
            assert (OWN/name).read_bytes()==(old_tools/name).read_bytes()
        assert record(OLD_PROOF.parent/'source-tests.log')==dict(bytes=3604,sha256='2cfeb28d52343225fc4ab693dedaed532d26621065c10a59a10747350b7dc6e3')
        state['prior_source_tests_reused']=26
        before=source_closure(portable.SDK);assert len(before)==8
        original=D/'Reviews/packet-readiness324-source-03/tools'
        contract=load('retained350_runtime_contract',original/'packet_readiness_runtime_contract.py')
        gate=load('retained350_original_gate',original/'Run-Server15NativeGate.py')
        recipe_name='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/packet-readiness21-686dbaf1-v1/diagnostic-contract.json'
        published=git(CACHE/'Bin','show',own['bin_commit']+':'+recipe_name)
        assert dict(bytes=len(published),sha256=hashlib.sha256(published).hexdigest())==dict(bytes=9793,sha256=portable.RECIPE_SHA)
        assert published==(D/'Reviews/packet-readiness324-artifacts-01/diagnostic-contract.json').read_bytes()
        cache=Path(r'C:\Projects\nmsdk-axone-builds\686dbaf1-axone-packet-ready-release-01\CMakeCache.txt')
        runtime=D/'Runtime/686dbaf1-packet-readiness21-projection-01'
        admission=contract.admit_runtime(json.loads(published),portable.SDK,original/'Run-Server15NativeGate.py',data=D,runtime=runtime,cache=cache,
            wall_seconds=86400,memory_bytes=8*GIB,partition='all',case_id=None)
        assert not PUBLISH.exists() and shutil.disk_usage(D).free>=70*GIB
        namespaces=[r for r in git(portable.SDK,'ls-tree','-r','-z','HEAD','--','Tests/Integration').split(b'\0') if r]
        namespaces += [r for r in git(portable.SDK/'Libraries/Nmsdk-PulseLib','ls-tree','-r','-z','HEAD','--','Core').split(b'\0') if r]
        assert len(namespaces)==618
        inputs={}
        for name,expected in OLD_MAPS.items():
            path=OLD_PROOF.parent/name;assert record(path)==expected;inputs[name]=read(path,64*MIB)
        source_files=inputs['source-functional.json'];retained_files=inputs['retained-files.json']
        assert len(source_files)==113542 and len(retained_files)==113728
        assert portable.functional(retained_files)==source_files,'retained_functional_copy_incomplete'
        state['reused_inventory_records']=OLD_MAPS;state['initial_full_hash_passes_repeated']=False
        save(OUT/'reused-inputs.json',dict(records=OLD_MAPS,source=str(OLD_PROOF.parent),full_byte_verification_still_required_at_archive_and_after=True))
        retained_snapshot=parallel.scan(RETAINED);assert set(retained_snapshot)==set(retained_files)
        assert source_closure(RETAINED)==before
        repositories,pack_total=independent_stores(portable.SDK,before,retained_files)
        projected=dict(kind='axone_verified_retained_sdk_projection',functional_files=len(source_files),
            functional_bytes=sum(row['bytes'] for row in source_files.values()),complete_functional_inventory_verified=True,
            copied_every_original_working_file=True,copied_new_working_files=False,retained_namespace_written=False,
            independent_repositories=repositories,retained_pack_bytes=pack_total,retained_source=str(RETAINED),
            original_failed_owner=state['predecessor']['owner'])
        stage=OUT/'package';stage.mkdir();shutil.copytree(runtime,stage/'runtime')
        assert inventory(stage/'runtime','runtime-copy')==admission['runtime_files']
        attestation=stage/'attestation';attestation.mkdir();compiler_dir=stage/'compiler';compiler_dir.mkdir()
        compiler,info=gate.compiler_record(cache,file_record)
        shutil.copyfile(compiler['path'],compiler_dir/'cl.exe')
        assert record(compiler_dir/'cl.exe')==dict(bytes=compiler['size'],sha256=compiler['sha256'])
        (attestation/'diagnostic-contract.json').write_bytes(published)
        save(attestation/'original-admission.json',admission);save(attestation/'source-projection.json',projected)
        save(attestation/'published-recipe.json',dict(bin_commit=own['bin_commit'],workspace_path=recipe_name,
            record=dict(bytes=len(published),sha256=hashlib.sha256(published).hexdigest()),exact_Git_bytes_verified=True))
        for label,path in (('artifact-proof',D/'Reviews/packet-readiness324-artifacts-01/verification.json'),
            ('artifact-owner',C/'packet-readiness324-artifacts-owner-01/result.json'),
            ('build-owner',C/'packet-ready-sdk322-owner-02/result.json'),
            ('source-proof',D/'Reviews/packet-readiness324-source-03/verification.json')):
            shutil.copyfile(path,attestation/(label+'.json'))
        backend=portable.SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'
        template=dict(schema_version=2,windows_source_root=str(portable.SDK),source_closure=before,
            executable=file_record(runtime/'Test_PulseLib_StorageComponents.exe'),app_ini=file_record(runtime/'NeuroModelerConsole.ini'),
            compiler=compiler,build_flags=build_flags(cache),resolved_libraries=[file_record(runtime/name) for name in admission['runtime_files'] if name.lower().endswith('.dll')],
            loaded_process_files=None,windows_backend=file_record(backend))
        save(attestation/'runtime-template.json',template);save(attestation/'build-provenance.json',dict(cache=file_record(cache),compiler_info=info))
        stage_files=inventory(stage,'package-auxiliary');files={'sdk/'+name:row for name,row in retained_files.items()}|stage_files
        value=dict(kind='axone_portable_readiness21_bundle',schema_version=1,producer_root=own['root_commit'],
            compiled_root=portable.ROOT,compiled_pulse=portable.PULSE,compiled_bin=portable.BIN,
            source_CPP_namespace_files=618,linked_required_inventory=344,targeted_count=21,
            original_recipe_record=dict(bytes=9793,sha256=portable.RECIPE_SHA),source_target_path=str(portable.SDK),
            runtime_target_path=str(portable.RUNTIME),package_target_path=str(portable.PACKAGE),files=files,
            total_bytes=sum(row['bytes'] for row in files.values()),runtime_files=admission['runtime_files'],runtime_file_count=len(admission['runtime_files']),
            models_executed=False,runtime_execution_allowed=False,native21_started=False,full_P8_accepted=False)
        portable.validate(value);PUBLISH.mkdir(parents=True);save(PUBLISH/'contents.json',value);package=PUBLISH/'readiness21.zip'
        last=time.monotonic();written=0
        with zipfile.ZipFile(package,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as archive:
            for ordinal,name in enumerate(sorted(files)):
                source=RETAINED/name[4:] if name.startswith('sdk/') else stage/name
                with parallel.io_path(source).open('rb') as inp,archive.open(name,'w',force_zip64=True) as out:
                    before_open=os.fstat(inp.fileno());digest=hashlib.sha256();size=0
                    while block:=inp.read(MIB):digest.update(block);out.write(block);size+=len(block)
                    assert parallel.signature(before_open)==parallel.signature(os.fstat(inp.fileno()))
                assert dict(bytes=size,sha256=digest.hexdigest())==files[name],'archive_input_changed'
                written+=size;now=time.monotonic()
                if now-last>=5:
                    progress('archive')(dict(stage='writing',files=ordinal+1,expected_files=len(files),bytes=written));last=now
        assert record(package)['bytes']<=portable.MAX_BYTES
        assert parallel.scan(RETAINED)==retained_snapshot,'retained_namespace_changed'
        assert inventory(portable.SDK,'source-functional-after',functional=True)==source_files
        assert inventory(stage,'package-auxiliary-after')==stage_files
        assert source_closure(portable.SDK)==source_closure(RETAINED)==before
        index=dict(kind='axone_portable_readiness21_bundle_index',schema_version=1,producer_root=own['root_commit'],
            compiled_root=portable.ROOT,contents=dict(name='contents.json',**record(PUBLISH/'contents.json')),
            package=dict(name='readiness21.zip',**record(package)),member_count=len(files),uncompressed_bytes=value['total_bytes'],
            runtime_file_count=value['runtime_file_count'],models_executed=False,runtime_execution_allowed=False,native21_started=False,full_P8_accepted=False)
        save(PUBLISH/'index.json',index)
        state.update(complete=True,producer_root=own['root_commit'],index=dict(path=str(PUBLISH/'index.json'),**record(PUBLISH/'index.json')),
            functional_files=len(source_files),member_count=len(files),uncompressed_bytes=value['total_bytes'],independent_git_stores=len(repositories),
            source_and_retained_unchanged=True,source_bundle_is_not_native_admission=True,hash_threads=8)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];predecessor()
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_retained_readiness21_bundle_owner',finished=False,complete=False,models_executed=False)
    save(OWNER/'result.json',state)
    try:
        stop=None
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
                memory_bytes=3*GIB,maximum_processes=16,maximum_wall_seconds=7200) as child:
            while True:
                total=logs=0
                for root in (OUT,JOB,PUBLISH):
                    if not root.exists():continue
                    for path in root.rglob('*'):
                        if path.is_file():
                            size=path.stat().st_size;total+=size
                            if path.suffix=='.log':logs+=size
                if total>=6*GIB-16*MIB or logs>=16*MIB or shutil.disk_usage(D).free<64*GIB:stop='metadata_output_budget'
                job=child.cancel() if stop else child.poll()
                if job is not None:break
                time.sleep(2)
        state.update(owned_job=job,stop_reason=stop)
        proof=OUT/'verification.json'
        if proof.exists():
            state['verification']=dict(path=str(proof),**record(proof));state['complete']=natural(job) and read(proof)['complete'] is True and stop is None
        else:state['worker_verification_missing']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state,new=False)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
