"""Read the closed metadata results; preserve the unknown forced auxiliary."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OLD_SOURCE = C/'postcal-binding367-source-01'
OLD = D/'Reviews/postcal-binding367-source-01'
OWN = C/'postcal-binding367-review-source-01'
OWNER = C/'postcal-binding367-review-owner-01'
OUT = D/'Reviews/postcal-binding367-closed-review-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1')
sys.path[:0] = [str(OLD_SOURCE/'source/Scripts/StructTrain/AxoneTimeLearner'),str(SDK)]
from native_test_extension import record,read,save,git
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def worker():
    OUT.mkdir(exist_ok=False)
    result = dict(kind='axone_retained_postcal_p7_binding_closed_reading',complete=False,
        models_executed=False,compiler_executed=False,probe_repeated=False,parent_reader_repeated=False,
        original_whole_qualification_accepted=False,original_unknown_auxiliary_preserved=True,
        original_auxiliary_pid=7484,original_auxiliary_identity_known=False,full_P7_accepted=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        for row in own['packs']:
            path=OWN/row['name'];assert record(path)=={key:row[key] for key in ('bytes','sha256')}
            with path.open('rb') as stream:
                imported=subprocess.run([str(GIT),'-C',str(CACHE/row['repository_path']),'index-pack','--stdin'],
                    stdin=stream,capture_output=True,creationflags=0x08000000)
            assert imported.returncode==0
        assert git(GIT,CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        for row in own['files']:
            path=OWN/row['name'];assert record(path)=={key:row[key] for key in ('bytes','sha256')}
            assert git(GIT,CACHE,'show',own['root_commit']+':'+row['workspace_path'])==path.read_bytes()
        original_owner=read(C/'postcal-binding367-owner-01/result.json')
        old_job=original_owner['owned_job']
        assert original_owner['finished'] and not original_owner['complete'] and old_job['all_processes_closed']
        assert old_job['execution']=='descendants_remaining' and old_job['returncode']==1 and old_job['descendants_terminated']
        assert old_job['descendants_at_main_exit']==[7484]
        assert old_job['process_times']['creation_filetime']=='134411831429361061'
        assert old_job['process_times']['exit_filetime']=='134411840930040247'
        proof=read(OLD/'verification.json')
        assert not proof['complete'] and 'compiler_nonconsole_auxiliary_natural_exit_wait_expired' in proof['error']
        tests=proof['python_tests'];assert tests['tests_run']==tests['declared']==136
        assert tests['failures']==tests['errors']==tests['skipped']==0
        assert sum(tests['suites'].values())==136 and len(tests['suites'])==7
        log=(OLD/'source-tests.log').read_text(encoding='utf-8')
        assert 'Ran 136 tests' in log and log.rstrip().endswith('OK')
        source=read(OLD_SOURCE/'source.json')
        assert source['root_commit']=='0876b31443b08f9822a10947f12544d60a5326d1'
        assert source['bin_commit']=='2b6a7d9132432492ee1d473ba03d221152c72e87'
        for repository,commit,rows in ((CACHE,source['root_commit'],source['files']),
                                     (CACHE/'Bin',source['bin_commit'],source['bin_files'])):
            blobs={}
            for entry in git(GIT,repository,'ls-tree','-r','-z',commit).split(b'\0'):
                if entry:
                    metadata,path=entry.split(b'\t',1);mode,kind,oid=metadata.split()
                    if kind==b'blob':blobs[path.decode()]=oid.decode()
            for row in rows:
                path=OLD_SOURCE/row['name'];raw=path.read_bytes()
                assert record(path)=={key:row[key] for key in ('bytes','sha256')}
                assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blobs[row['workspace_path']]
        before=source_closure(SDK)
        assert before==read(D/'Reviews/native-extension361-build-04/base-source-before.json')
        import retained_postcal_p7_parent as parent
        index=read(OLD/'capsules/index.json');rows=index['cases']
        assert index['kind']=='axone_retained_postcal_p7_binding_probe' and len(rows)==10
        for i,row in enumerate(rows):
            path=OLD/'capsules'/row['name'];assert record(path)=={key:row[key] for key in ('bytes','sha256')}
            capsule=read(path,8*1024**2);bound=capsule['binding'];parent.shape(bound)
            assert bound['model_id']==parent.states.CASES[i]
            state=bound['retained_postcal_parent_evidence']['state']
            assert state==capsule['parent']['state'] and not state['original_p6_complete_test_attested']
        for ref in (parent.POLICY,*parent.COLD.values()):parent.imported.actual(ref)
        cpp=read(OLD/'cpp-probe.stdout.log')
        assert cpp['complete'] and cpp['actual_parents']==10 and cpp['refusals']==18
        assert not cpp['models_executed'] and not cpp['full_P7_accepted'] and not cpp['production_Native_executed']
        assert Path(cpp['loaded_qt_core'])==Path(r'C:\Qt\5.15.2\msvc2019_64\bin\Qt5Core.dll')
        profile=read(OLD/'cpp/compiler-profile.json')
        for key in ('compiler','qt_link_library','saved_environment'):
            ref=profile[key];assert record(ref['path'])=={key:ref[key] for key in ('bytes','sha256')}
        assert not profile['environment_bootstrap_executed'] and not profile['vcvars_executed'] and not profile['vcpkg_executed']
        assert source_closure(SDK)==before
        result.update(complete=True,producer_root=own['root_commit'],qualified_source_root=source['root_commit'],
            metadata_results_independently_verified=True,python_tests=tests,actual_selected_parent_bindings=10,cpp_probe=cpp,
            original_source_and_capsules_unchanged=True,base_sdk_unchanged=True,
            compiler_stderr_record=record(OLD/'cpp/compile.stderr.log'),probe_stderr_record=record(OLD/'cpp-probe.stderr.log'),
            executable=dict(path=str(OLD/'cpp/postcal-p7-probe.exe'),**record(OLD/'cpp/postcal-p7-probe.exe')),
            original_owner=dict(path=str(C/'postcal-binding367-owner-01/result.json'),**record(C/'postcal-binding367-owner-01/result.json')),
            auxiliary_cli_loaded_files_lifetime_capture_attested=False,
            full_production_TU_accounted_catalog_and_scientific_matrix_still_required=True)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;save(OUT/'verification.json',result)
    return 0 if result['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_retained_postcal_p7_binding_closed_reading_owner',complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/postcal-binding367-review-job-01',
                         memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=900) as owned:
            job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
