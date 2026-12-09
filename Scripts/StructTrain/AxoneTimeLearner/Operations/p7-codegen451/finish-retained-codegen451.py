"""Complete the failed artifact receipt without compiler/Native/test replay.

Every original physical audit statement is executed again. Only the final
metadata key is corrected; all three old save calls become equality checks
against immutable saved documents, including the original runtime manifest.
"""
import ast
import importlib.util
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
from types import FunctionType

assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/4683d09e'
CACHE=C.parent/'nmsdk-axone-timelearner'
OWN=C/'p7-codegen451-completion-source-02'
OWNER=C/'p7-codegen451-completion-owner-02'
OUT=D/'Reviews/p7-codegen451-completion-02'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0]=[str(OWN),str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
from native_test_extension import git,read,record,save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and
            job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref):
    assert record(ref['path'])=={key:ref[key] for key in ('bytes','sha256')}
    return read(ref['path'])


def declaration():
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    for package in own['packs']:
        path=OWN/package['name'];assert record(path)=={key:package[key] for key in ('bytes','sha256')}
        with path.open('rb') as stream:
            done=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    for row in own['files']:
        path=OWN/row['name'];assert record(path)=={key:row[key] for key in ('bytes','sha256')}
        assert path.read_bytes()==git(GIT,CACHE,'show',own['root_commit']+':'+row['workspace_path'])
        if path.suffix=='.py':ast.parse(path.read_bytes(),filename=str(path))
    packet=own['packet_verification'];assert record(OWN/packet['name'])=={key:packet[key] for key in ('bytes','sha256')}
    checked=read(OWN/packet['name'])
    assert checked['complete'] and not checked['project_code_or_tests_executed'] and not checked['builds_or_models_executed']
    assert all(row['all_selected_objects_present'] and not row['alternates_or_remotes_used'] for row in checked['checks'])
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    assert record(OWN/'protocol.json')==own['policy_record']
    assert (OWN/'protocol.json').read_bytes()==git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    p=read(OWN/'protocol.json')
    assert p['kind']=='axone_retained_P7_codegen_receipt_completion' and p['schema_version']==1
    assert p['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=7200)
    assert all(p[key] is False for key in ('compiler_allowed','models_allowed','native_execution_allowed','old_tests_replay_allowed'))
    return own,p


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(complete=False,models_executed=False,compiler_executed=False,native_execution_allowed=False,
               scientific_P7_admitted=False,old_source_suites_repeated=False)
    try:
        own,p=declaration();prior=p['original451']
        failed_owner,failed_proof=bound(prior['owner']),bound(prior['proof'])
        assert failed_owner['finished'] and not failed_owner['complete'] and failed_proof['finished'] and not failed_proof['complete']
        job=failed_owner['owned_job']
        assert job['execution']=='process_error' and job['validity']=='valid' and job['returncode']==1
        assert job['all_processes_closed'] and not job['descendants_terminated']
        assert job['process_times']['creation_filetime']=='134413153126008032'
        assert failed_owner['verification']==prior['proof']
        assert failed_proof['error'].rstrip().endswith("KeyError: 'build_worker_identity'")
        assert failed_proof['new_source_tests']==dict(tests_run=8,failures=0,errors=0,skipped=0)
        for key in ('controller','runtime','context','origin','tests'):
            assert record(prior[key]['path'])=={k:prior[key][k] for k in ('bytes','sha256')}
        spec=importlib.util.spec_from_file_location('original_retained451_receipt',prior['controller']['path'])
        original=importlib.util.module_from_spec(spec);spec.loader.exec_module(original)
        original_own,original_policy=original.declaration()
        assert original_own['root_commit']=='4273b65783ef26ee1ac1de65ea83e5d20747597c'
        assert original_own['bin_commit']=='89a4dcb449a13dca602695937aaec5b0673e06ba'
        namespace=dict(original.__dict__)
        # Preserve original globals/paths/__file__, rebinding only the save sink.
        for name,value in list(namespace.items()):
            if isinstance(value,FunctionType) and value.__globals__ is original.__dict__:
                namespace[name]=FunctionType(value.__code__,namespace,name,value.__defaults__,value.__closure__)
        expected={str(Path(prior[key]['path'])):prior[key] for key in ('runtime','context','origin')}
        checked_saves=[]
        def verify_saved(path,value):
            path=str(Path(path));assert path in expected
            assert bound(expected[path])==value
            checked_saves.append(path)
        namespace['save']=verify_saved
        tree=ast.parse(Path(original.__file__).read_bytes())
        audit=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='audit')
        changed=[]
        for node in ast.walk(audit.body[-1]):
            if isinstance(node,ast.Subscript) and isinstance(node.value,ast.Name) and node.value.id=='policy' and \
               isinstance(node.slice,ast.Constant) and node.slice.value=='build_worker_identity':
                node.slice.value='worker_identity';changed.append(node)
        assert len(changed)==1 and isinstance(audit.body[-1],ast.Return)
        exec(compile(ast.fix_missing_locations(ast.Module(body=[audit],type_ignores=[])),original.__file__,'exec'),namespace)
        result=namespace['audit'](original_own,original_policy)
        assert sorted(checked_saves)==sorted(expected) and len(checked_saves)==3
        assert result['build_worker_identity']==original_policy['worker_identity']
        assert result['runtime_manifest']==prior['runtime']
        state.update(result)
        state.update(kind='axone_retained_P7_codegen_completed_artifact_receipt',producer_root=own['root_commit'],
            runtime_producer_root=original_own['root_commit'],runtime_producer_bin=original_own['bin_commit'],
            runtime_producer_source=dict(path=str(original.OWN/'source.json'),**record(original.OWN/'source.json')),
            completion_controller_record=record(__file__),original_artifact_failure=prior['proof'],
            original_artifact_owner=prior['owner'],original_artifact_owner_promoted=False,
            retained_source_tests=failed_proof['new_source_tests'],old_source_suites_repeated=False,
            corrected_metadata_key_only=True,original_physical_audit_reexecuted=True,
            original_runtime_bytes_and_fingerprint_preserved=True,original_saves_checked_without_rewriting=3)
        for ref in prior.values():
            assert record(ref['path'])=={key:ref[key] for key in ('bytes','sha256')}
    except Exception:state['complete']=False;state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(complete=False,finished=False,models_executed=False,scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],
                         output=C/'p7-codegen451-completion-job-02',**read(OWN/'protocol.json')['limits']) as owned:
            job=owned.wait()
        state['owned_job']=job
        if (OUT/'verification.json').is_file():
            state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
