"""Copy the admitted readiness21 SDK/runtime into a new bounded package."""
import ast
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
import traceback
import unittest
import zipfile

assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
BASE=Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'portable-readiness331-source-01';OWNER=C/'portable-readiness331-owner-01';OUT=D/'Reviews/portable-readiness331-bundle-01'
PUBLISH=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Readiness21\326-02')
SHORT_SDK=D/'R31'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');os.environ['GIT_NO_LAZY_FETCH']='1'
sys.path.insert(0,str(BASE))
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,build_flags
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=64*1024**2
    with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())


def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def predecessor():
    path=C/'portable-readiness326-owner-01/result.json';value=read(path)
    assert value['finished'] is True and value['complete'] is False
    job=value['owned_job']
    assert job['all_processes_closed'] is True and job['reason']=='timeout'
    assert job['job_name']==r'Local\AxoneWorker-aee4baaa-357d-4ca1-b30b-f4f34ab65fbe'
    assert job['process_times']['creation_filetime']=='134411246752229688'
    return dict(path=str(path),**record(path),original_job=job,original_partial_sdk_preserved=str(D/'R26'))


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_portable_readiness326_bundle_preparation',finished=False,complete=False,models_executed=False,
        native21_started=False,compiler_executed=False,old_inventory_repeated=False,full_P8_accepted=False)
    try:
        state['predecessor']=predecessor()
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        for item in own['packs']:
            pack=C/item['name'];assert record(pack)=={k:item[k] for k in ('bytes','sha256')}
            with pack.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE/item['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        assert git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        ast.parse(Path(__file__).read_bytes())
        assert git(CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
        policy=json.loads(git(CACHE/'Bin','show',own['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-readiness21-portable-source-v2.json'))
        assert policy['runtime_execution_allowed'] is False and policy['execution_node']=='RYZEN7-5825U' and policy['expected_native_tests']==21
        assert policy['preparation_limits']==dict(memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=14400)
        assert policy['node_stage_limits']==dict(memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=3600)
        assert policy['predecessor_must_be_closed_timeout'] and policy['preceding_partial_namespace_preserved'] and policy['new_bundle_directory']=='326-02'
        tools=OUT/'tools';tools.mkdir();name='Scripts/StructTrain/AxoneTimeLearner/portable_readiness21.py'
        raw=git(CACHE,'show',own['root_commit']+':'+name);ast.parse(raw);(tools/'portable_readiness21.py').write_bytes(raw)
        sys.path.insert(0,str(tools));portable=load('portable_readiness21',tools/'portable_readiness21.py')
        name='Scripts/StructTrain/AxoneTimeLearner/portable_sdk_projection.py'
        raw=git(CACHE,'show',own['root_commit']+':'+name);ast.parse(raw);(tools/'portable_sdk_projection.py').write_bytes(raw)
        projection=load('portable_sdk_projection',tools/'portable_sdk_projection.py')
        name='Scripts/StructTrain/AxoneTimeLearner/portable_git_scope.py'
        raw=git(CACHE,'show',own['root_commit']+':'+name);ast.parse(raw);(tools/'portable_git_scope.py').write_bytes(raw)
        name='Scripts/StructTrain/AxoneTimeLearner/test_portable_readiness21.py'
        raw=git(CACHE,'show',own['root_commit']+':'+name);ast.parse(raw);(tools/'test_portable_readiness21.py').write_bytes(raw)
        fixtures=OUT/'fixtures';fixtures.mkdir();os.environ['AXONE_PORTABLE_FIXTURE_ROOT']=str(fixtures)
        tests=load('test_portable_readiness21',tools/'test_portable_readiness21.py');stream=io.StringIO()
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (OUT/'source-tests.log').write_text(stream.getvalue());state['source_tests']=dict(tests_run=result.testsRun,
            failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        assert state['source_tests']==dict(tests_run=14,failures=0,errors=0,skipped=0)
        for workspace in portable.FILES:
            ast.parse(git(CACHE,'show',own['root_commit']+':'+workspace))
        before={n:source_closure(BASE.parent/n) for n in ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e','b80d969b','d23db61e','686dbaf1')}
        original=D/'Reviews/packet-readiness324-source-03/tools'
        contract=load('readiness326_original_contract',original/'packet_readiness_runtime_contract.py')
        gate=load('readiness326_original_gate',original/'Run-Server15NativeGate.py')
        recipe_name='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/packet-readiness21-686dbaf1-v1/diagnostic-contract.json'
        published=git(CACHE/'Bin','show',own['bin_commit']+':'+recipe_name)
        assert dict(bytes=len(published),sha256=hashlib.sha256(published).hexdigest())==dict(bytes=9793,sha256=portable.RECIPE_SHA)
        recipe=read(D/'Reviews/packet-readiness324-artifacts-01/diagnostic-contract.json')
        assert published==(D/'Reviews/packet-readiness324-artifacts-01/diagnostic-contract.json').read_bytes()
        cache=Path(r'C:\Projects\nmsdk-axone-builds\686dbaf1-axone-packet-ready-release-01\CMakeCache.txt')
        runtime=D/'Runtime/686dbaf1-packet-readiness21-projection-01'
        admission=contract.admit_runtime(recipe,portable.SDK,original/'Run-Server15NativeGate.py',data=D,runtime=runtime,cache=cache,
            wall_seconds=86400,memory_bytes=8*1024**3,partition='all',case_id=None)
        assert not PUBLISH.exists() and shutil.disk_usage(D).free>=64*1024**3+3*portable.MAX_BYTES
        PUBLISH.mkdir(parents=True);stage=OUT/'package';stage.mkdir()
        namespace=[r for r in git(portable.SDK,'ls-tree','-r','-z','HEAD','--','Tests/Integration').split(b'\0') if r]
        namespace += [r for r in git(portable.SDK/'Libraries/Nmsdk-PulseLib','ls-tree','-r','-z','HEAD','--','Core').split(b'\0') if r]
        assert len(namespace)==618
        projected=projection.copy_current_sdk(portable.SDK,SHORT_SDK,before['686dbaf1'],git_program=GIT,
            inventory=portable.inventory,functional=portable.functional,maximum_bytes=portable.MAX_BYTES,temporary=OUT/'git-packs',io_path=portable.io_path)
        assert source_closure(SHORT_SDK)==before['686dbaf1']
        shutil.copytree(runtime,stage/'runtime');assert portable.inventory(stage/'runtime')==portable.inventory(runtime)==admission['runtime_files']
        attestation=stage/'attestation';attestation.mkdir();compiler_dir=stage/'compiler';compiler_dir.mkdir()
        compiler,info=gate.compiler_record(cache,file_record)
        shutil.copyfile(compiler['path'],compiler_dir/'cl.exe');assert record(compiler_dir/'cl.exe')=={ 'bytes':compiler['size'],'sha256':compiler['sha256']}
        (attestation/'diagnostic-contract.json').write_bytes(published)
        assert record(attestation/'diagnostic-contract.json')==dict(bytes=9793,sha256=portable.RECIPE_SHA)
        save(attestation/'original-admission.json',admission);save(attestation/'source-projection.json',projected)
        save(attestation/'published-recipe.json',dict(bin_commit=own['bin_commit'],workspace_path=recipe_name,
            record=dict(bytes=len(published),sha256=hashlib.sha256(published).hexdigest()),exact_Git_bytes_verified=True))
        for label,path in (('artifact-proof',D/'Reviews/packet-readiness324-artifacts-01/verification.json'),
            ('artifact-owner',C/'packet-readiness324-artifacts-owner-01/result.json'),
            ('build-owner',C/'packet-ready-sdk322-owner-02/result.json'),
            ('source-proof',D/'Reviews/packet-readiness324-source-03/verification.json')):
            shutil.copyfile(path,attestation/(label+'.json'))
        backend=portable.SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'
        template=dict(schema_version=2,windows_source_root=str(portable.SDK),source_closure=before['686dbaf1'],
            executable=file_record(runtime/'Test_PulseLib_StorageComponents.exe'),app_ini=file_record(runtime/'NeuroModelerConsole.ini'),
            compiler=compiler,build_flags=build_flags(cache),resolved_libraries=[file_record(runtime/n) for n in admission['runtime_files'] if n.lower().endswith('.dll')],
            loaded_process_files=None,windows_backend=file_record(backend))
        save(attestation/'runtime-template.json',template);save(attestation/'build-provenance.json',dict(cache=file_record(cache),compiler_info=info))
        stage_files=portable.inventory(stage);sdk_files=portable.inventory(SHORT_SDK)
        files={'sdk/'+name:row for name,row in sdk_files.items()}|stage_files
        value=dict(kind='axone_portable_readiness21_bundle',schema_version=1,producer_root=own['root_commit'],
            compiled_root=portable.ROOT,compiled_pulse=portable.PULSE,compiled_bin=portable.BIN,
            source_CPP_namespace_files=618,linked_required_inventory=344,targeted_count=21,
            original_recipe_record=dict(bytes=9793,sha256=portable.RECIPE_SHA),source_target_path=str(portable.SDK),
            runtime_target_path=str(portable.RUNTIME),package_target_path=str(portable.PACKAGE),
            files=files,total_bytes=sum(r['bytes'] for r in files.values()),runtime_files=admission['runtime_files'],runtime_file_count=len(admission['runtime_files']),
            models_executed=False,runtime_execution_allowed=False,native21_started=False,full_P8_accepted=False)
        portable.validate(value);save(PUBLISH/'contents.json',value)
        package=PUBLISH/'readiness21.zip'
        with zipfile.ZipFile(package,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as archive:
            for name in sorted(files):archive.write(portable.io_path(SHORT_SDK/name[4:] if name.startswith('sdk/') else stage/name),name)
        assert record(package)['bytes']<=portable.MAX_BYTES and portable.inventory(stage)==stage_files and portable.inventory(SHORT_SDK)==sdk_files
        assert source_closure(portable.SDK)==before['686dbaf1'] and before=={n:source_closure(BASE.parent/n) for n in before}
        index=dict(kind='axone_portable_readiness21_bundle_index',schema_version=1,producer_root=own['root_commit'],
            compiled_root=portable.ROOT,contents=dict(name='contents.json',**record(PUBLISH/'contents.json')),
            package=dict(name='readiness21.zip',**record(package)),member_count=len(files),uncompressed_bytes=value['total_bytes'],
            runtime_file_count=value['runtime_file_count'],models_executed=False,runtime_execution_allowed=False,native21_started=False,full_P8_accepted=False)
        save(PUBLISH/'index.json',index)
        state.update(complete=True,producer_root=own['root_commit'],index=dict(path=str(PUBLISH/'index.json'),**record(PUBLISH/'index.json')),
            member_count=len(files),uncompressed_bytes=value['total_bytes'],all_eight_sdks_unchanged=True,source_bundle_is_not_native_admission=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    predecessor()
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_portable_readiness326_bundle_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/portable-readiness331-bundle-job-01',
            memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=14400) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and read(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
