"""Read closed361 artifacts, deploy and enumerate; never compile or run tests."""
import ctypes
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'postcal-artifact365-source-01';OWNER=C/'postcal-artifact365-owner-01'
OUT=D/'Reviews/postcal-artifact365-01'
OLD=D/'Reviews/native-extension361-build-04'
PREP=D/'Reviews/native-extension361-build-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
sys.path[:0]=[str(OWN),str(SDK)]
from native_test_extension import record,read,save,git,files,deploy_runtime_assets
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def worker():
    OUT.mkdir(exist_ok=False)
    result=dict(kind='axone_closed_native_test_extension_artifact_admission',complete=False,
        compiler_executed=False,linker_executed=False,test_bodies_executed=False,
        actual_cold_import_executed=False,training_performed=False,model_calculate_calls=0,
        full_P7_accepted=False,original_build_owner_reclassified=False)
    try:
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.GetCurrentProcess.restype=ctypes.c_void_p
        kernel.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_uint32]
        assert kernel.SetPriorityClass(kernel.GetCurrentProcess(),0x4000)
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        for row in own['packs']:
            path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            with path.open('rb') as stream:
                imported=subprocess.run([str(GIT),'-C',str(CACHE/row['repository_path']),'index-pack','--stdin'],
                    stdin=stream,capture_output=True,creationflags=0x08000000)
            assert imported.returncode==0
        assert git(GIT,CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        for row in own['files']:
            assert record(OWN/row['name'])=={k:row[k] for k in ('bytes','sha256')}
            assert git(GIT,CACHE,'show',own['root_commit']+':'+row['workspace_path'])==(OWN/row['name']).read_bytes()
        policy=read(OWN/'protocol.json')
        assert git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])==(OWN/'protocol.json').read_bytes()
        assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
        assert policy['limits']==dict(memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=1800)
        old_owner=Path(policy['old_owner']['path'])
        assert record(old_owner)==policy['old_owner']['record']
        owner=read(old_owner);job=owner['owned_job']
        assert owner['finished'] is True and owner['complete'] is False
        assert job['all_processes_closed'] and job['descendants_terminated'] and job['execution']=='descendants_remaining'
        assert job['returncode']==1 and job['descendants_at_main_exit']==[1900]
        assert job['process_times']['creation_filetime']=='134411724104789121'
        assert job['process_times']['exit_filetime']=='134411728151739722'
        assert owner['test_bodies_executed'] is False and owner['actual_cold_import_executed'] is False
        for name,reference in policy['closed_records'].items():assert record(OLD/name)==reference
        assert read(OLD/'compile-result.json')['returncode']==read(OLD/'link-result.json')['returncode']==0
        failure=read(OLD/'verification.json')
        assert failure['complete'] is False and 'assert len(deployed) >= 20' in failure['error']
        assert not (OLD/'linked-tests.stdout.log').exists()
        old_source=read(C/'native-extension361-source-04/source.json')
        assert old_source['root_commit']==policy['compiled_test_root'] and old_source['bin_commit']==policy['compiled_bin']
        inputs=read(OLD/'build-inputs.json')
        assert all(record(path)==reference for path,reference in inputs['dependencies'].items())
        assert record(inputs['compiler']['path'])=={k:inputs['compiler'][k] for k in ('bytes','sha256')}
        assert record(inputs['vcvars']['path'])=={k:inputs['vcvars'][k] for k in ('bytes','sha256')}
        before=source_closure(SDK)
        assert before==read(OLD/'base-source-before.json')==read(PREP/'base-source-before.json')
        scope=read(PREP/'extension-source-files.json')
        for family,repo,commit,base,prefixes in (
            ('root',CACHE,policy['compiled_test_root'],PREP/'source',['Tests/Integration']),
            ('Bin',CACHE/'Bin',policy['compiled_bin'],PREP/'source/Bin',policy['corpus_scopes'])):
            expected={}
            for prefix in prefixes:expected.update(files(GIT,repo,commit,prefix))
            assert set(expected)==set(scope[family])
            import hashlib
            for name,reference in scope[family].items():
                path=base/name;assert record(path)==reference
                raw=path.read_bytes()
                assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==expected[name]['oid']
        candidate=OLD/'runtime/Test_PulseLib_StorageComponents.exe'
        assert record(candidate)==policy['candidate_executable']
        runtime=OUT/'runtime';runtime.mkdir();exe=runtime/candidate.name
        shutil.copyfile(candidate,exe);assert record(exe)==policy['candidate_executable']
        deployed=deploy_runtime_assets(policy['base_runtime'],runtime)
        environment=dict(os.environ,PATH=str(runtime)+';'+str(GIT.parent)+r';C:\Windows\System32',QT_QPA_PLATFORM='offscreen')
        environment.pop('QT_PLUGIN_PATH',None)
        with (OUT/'linked-tests.stdout.log').open('xb') as stdout,(OUT/'linked-tests.stderr.log').open('xb') as stderr:
            listed=subprocess.run([str(exe),'--gtest_list_tests','--gtest_filter=P7PostcalCold/*'],
                cwd=runtime,env=environment,stdout=stdout,stderr=stderr,creationflags=0x08000000)
        assert listed.returncode==0,'actual_linked_test_inventory_failure'
        text=(OUT/'linked-tests.stdout.log').read_text(encoding='utf-8')
        assert 'P7PostcalCold/AxoneRetainedPostCalColdImport.' in text
        observed=[line.strip().split('  #',1)[0] for line in text.splitlines()
            if line.startswith('  RestoresExactPersistentGraphIntoResetDynamics/')]
        assert sorted(observed)==sorted('RestoresExactPersistentGraphIntoResetDynamics/'+case for case in policy['case_ids'])
        assert source_closure(SDK)==before
        assert record(candidate)==policy['candidate_executable'] and record(old_owner)==policy['old_owner']['record']
        assert all(record(path)==ref for path,ref in inputs['dependencies'].items())
        assert all(record(path)==ref for path,ref in deployed.items())
        from owned_compiler_auxiliaries import wait_nonconsole_auxiliaries
        closure=wait_nonconsole_auxiliaries(timeout_seconds=30)
        assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=policy['maximum_output_bytes']
        result.update(complete=True,producer_root=own['root_commit'],compiled_test_root=policy['compiled_test_root'],
            compiled_base_root=policy['compiled_base_root'],original_build_owner_accepted=False,
            original_unnamed_auxiliary_pid=1900,original_unnamed_auxiliary_image_known=False,
            sdk_unchanged=True,closed_dependencies_unchanged=True,linked_cold_import_cases=len(observed),
            executable=dict(path=str(exe),**record(exe)),runtime_assets=deployed,auxiliary=closure,
            actual_cold_import_and_global_accounted_catalog_still_required=True)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;save(OUT/'verification.json',result)
    return 0 if result['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state=dict(kind='axone_closed_native_test_extension_artifact_owner',complete=False,
        compiler_executed=False,test_bodies_executed=False,actual_cold_import_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],
            output=D/'Reviews/postcal-artifact365-job-01',memory_bytes=3*1024**3,
            maximum_processes=16,maximum_wall_seconds=1800) as worker:job=worker.wait()
        state['owned_job']=job
        proof=OUT/'verification.json'
        if proof.exists():
            state['verification']=dict(path=str(proof),**record(proof))
            state['complete']=(read(proof)['complete'] is True and job['execution']=='completed'
                and job['returncode']==0 and job['validity']=='valid' and job['all_processes_closed'] and not job['descendants_terminated'])
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
