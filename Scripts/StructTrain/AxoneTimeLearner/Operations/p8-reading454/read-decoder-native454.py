"""Independently read closed pure6 Native444 without any execution replay."""
import ast
from contextlib import closing
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import socket
import sqlite3
import subprocess
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'decoder-reading454-source-01'
OWNER = C/'decoder-reading454-owner-01'
OUT = D/'Reviews/decoder-reading454-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def declaration():
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    packet=own['packet_verification'];assert record(OWN/packet['name'])=={key:packet[key] for key in ('bytes','sha256')}
    checked=read(OWN/packet['name'])
    assert checked['complete'] and not checked['project_code_or_tests_executed'] and not checked['builds_or_models_executed']
    assert all(row['all_selected_objects_present'] and not row['alternates_or_remotes_used'] for row in checked['checks'])
    for package in own['packs']:
        path = OWN/package['name']; assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')
    assert Path(__file__).read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+own['workspace_path'])
    for row in own['files']:
        path = OWN/row['name']; assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', row.get('source_commit', own['root_commit'])+':'+row['workspace_path'])
        if path.suffix == '.py':
            ast.parse(path.read_bytes(), filename=str(path))
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_closed_decoder6_readonly_archive_reader' and policy['schema_version'] == 1
    assert policy['models_allowed'] is policy['compiler_allowed'] is policy['automatic_native_retry_allowed'] is False
    assert policy['full_P8_accepted'] is False and policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=1800)
    assert policy['native_pid'] == 8924 and policy['native_creation_filetime'] == '134413054904206489'
    assert policy['expected_pure_cases'] == 6 and policy['models_allowed'] is False
    prior=policy['accepted_reader441']
    def checked_document(ref):
        assert record(ref['path'])=={key:ref[key] for key in ('bytes','sha256')}
        return read(ref['path'])
    prior_owner,prior_proof=checked_document(prior['owner']),checked_document(prior['proof'])
    assert prior_owner['complete'] and prior_owner['finished'] and natural(prior_owner['owned_job'])
    assert prior_owner['verification']==prior['proof'] and prior_proof['complete'] and prior_proof['finished']
    assert prior_proof['independent_physical_reading_complete'] and prior_proof['declared_physical_cases']==9
    for name,value in policy['qualified_helper_records'].items():assert record(OWN/name)==value
    return own, policy


def archive_primitives():
    # Compile only these eight original AST bodies, without importing unrelated
    # Store5 readers. Their closure consists solely of the explicit stdlib names.
    raw = (OWN/'qualified_archive_primitives.py').read_bytes()
    tree = ast.parse(raw)
    names = ('need', 'private', 'record', 'read', 'bound', 'member', 'snapshot', 'allocation')
    bodies = [next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name) for name in names]
    namespace = dict(closing=closing, hashlib=hashlib, json=json, Path=Path,
                     PurePosixPath=PurePosixPath, re=re, sqlite3=sqlite3)
    exec(compile(ast.Module(body=bodies, type_ignores=[]), str(OWN/'qualified_archive_primitives.py'), 'exec'), namespace)
    return namespace, names


def readonly_artifact(controller,original,native):
    tree=ast.parse(Path(controller.__file__).read_bytes())
    function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='artifact')
    boundary=next(i for i,node in enumerate(function.body) if isinstance(node,ast.Expr) and
                  isinstance(node.value,ast.Call) and isinstance(node.value.func,ast.Name) and node.value.func.id=='save')
    prefix=function.body[:boundary]
    assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in
                   ('save','build','run_native_gate','OwnedWorker') for node in prefix for n in ast.walk(node))
    # Execute every original pre-save artifact check without changing its AST.
    # __file__/paths remain the original444 values, including its manifest flag.
    result=ast.Return(value=ast.Tuple(elts=[ast.Name(id='manifest',ctx=ast.Load()),
        ast.Call(func=ast.Name(id='len',ctx=ast.Load()),args=[ast.Name(id='sources',ctx=ast.Load())],keywords=[]),
        ast.Call(func=ast.Name(id='len',ctx=ast.Load()),args=[ast.Name(id='headers',ctx=ast.Load())],keywords=[])],ctx=ast.Load()))
    function.name='read_only_artifact444';function.body=prefix+[result]
    namespace=dict(controller.__dict__)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[function],type_ignores=[])),
                 str(controller.__file__),'exec'),namespace)
    return namespace['read_only_artifact444'](original,native)


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,
        native_repeated=False,full_P8_accepted=False,scientific_P8_accepted=False,
        classification_evaluated=False,external_kernel_handle_retained_by_this_reader=False,
        original_native_externally_witnessed_live=False,physical_model_windows_applicable=False)
    try:
        own,policy=declaration();before=source_closure(SDK)
        prefix='Scripts.StructTrain.AxoneTimeLearner.'
        for name in ('readiness21_closed_reading','scoped_native_process_reading'):
            load(prefix+name,OWN/(name+'.py'))
        retained=sys.modules[prefix+'readiness21_closed_reading']
        scoped=sys.modules[prefix+'scoped_native_process_reading']
        archive,primitives=archive_primitives();bound=archive['bound']
        ref=policy['original_controller'];assert record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')}
        controller=load('original_decoder_native444',Path(ref['path']))
        original,native=controller.declaration()
        assert original['root_commit']==policy['native_producer_root'] and original['bin_commit']==policy['native_producer_bin']
        manifest,sources,headers=readonly_artifact(controller,original,native)
        assert sources==643 and headers==577
        owner=bound(policy['native_owner']);result=bound(policy['native_proof'])
        assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and natural(owner['seal_job'])
        assert owner['quantity_settled'] and owner['verification']==policy['native_proof']
        assert result['finished'] and result['complete'] and result['producer_root']==original['root_commit']
        assert result['models_executed'] is result['compiler_executed'] is result['full_P8_accepted'] is False
        assert result['execution_scope']=='pure_evaluation_decoder6' and result['actual_decoder_tests_observed']==6
        seal=bound(owner['seal_verification']);assert seal['complete'] and seal['archive_fully_verified']
        assert seal['pointer']==policy['native_pointer']
        controller.archive_sealer.root_identity(D,native['archive_id'])
        snap=archive['snapshot'](D,native,policy['native_pointer']);attempt=snap['attempt']
        assert len(snap['files'])==policy['expected_archive_files']==36 and snap['total_bytes']==policy['expected_archive_bytes']==257090
        assert archive['read'](attempt/'result.json')==result
        assert archive['read'](attempt/'whole-worker-job.json')==owner['owned_job']
        assert archive['read'](attempt/'runtime.json')==manifest
        artifact=bound(result['artifact_proof'])
        assert artifact['complete'] and artifact['runtime_fingerprint']==manifest['runtime_fingerprint']
        assert artifact['materialized_git_blobs']==sources and artifact['consumed_headers']==headers
        for name in ('source.json','protocol.json','native_test_extension.py','archive_sealer.py',
                     'runtime_backend_binding.py','qualified_native_lifecycle417.py','qualified_artifact439.py','legacy_helper394.py'):
            assert (attempt/('execution-source-'+name)).read_bytes()==(controller.OWN/name).read_bytes()
        assert (attempt/'execution-source-run-decoder-native444.py').read_bytes()==Path(controller.__file__).read_bytes()
        assert archive['read'](attempt/'source-protocol.json')==native
        claim=bound(policy['permanent_claim']);assert archive['read'](attempt/'first-native-claim.json')==claim
        assert claim['producer_root']==original['root_commit'] and claim['expected_test_ids']==native['expected_test_ids']
        assert claim['artifact_admission']==result['artifact_proof']
        assert claim['runtime_fingerprint']==manifest['runtime_fingerprint']
        assert bound(claim['runtime_manifest'])==manifest
        quantity=archive['allocation'](D,native,snap['pointer'],result['capacity_ticket'])
        gate=attempt/'native-gate';process_dir=gate/'process'
        process=archive['read'](process_dir/'result.json');identity=archive['read'](process_dir/'owned-process.json')
        request=archive['read'](process_dir/'request.json');specification=archive['read'](gate/'specification.json')
        assert specification==archive['read'](attempt/'gate-specification.json')
        process_binding=scoped.audit_process_binding(process,identity,request,specification,manifest,
            expected_test_ids=native['expected_test_ids'],expected_pid=policy['native_pid'],
            expected_creation_filetime=policy['native_creation_filetime'],gate_directory=str(gate),source_root=str(SDK),
            runtime_manifest_path=native['runtime_manifest']['path'],native_limits=native['native_limits'])
        loaded=archive['read'](process_dir/'loaded-files.json')
        capture=retained.capture_binding(process,identity,archive['read'](process_dir/'capture-ready.json'),
            archive['read'](process_dir/'capture-ack.json'),archive['read'](process_dir/'boundary-loaded-files.json'),loaded,manifest)
        for row in loaded:assert record(row['path'])==dict(bytes=row['size'],sha256=row['sha256'])
        junit=retained.junit_reading(gate/'native.xml',native['expected_test_ids'],audit_junit)
        engineering=retained.engineering_acceptance(result,process_binding,capture,junit)
        assert engineering['engineering_gate_accepted'] and capture['observed_files']==44
        again=archive['snapshot'](D,native,policy['native_pointer'])
        assert again['files']==snap['files'] and source_closure(SDK)==before
        checked_manifest,checked_sources,checked_headers=readonly_artifact(controller,original,native)
        assert checked_manifest==manifest and checked_sources==sources and checked_headers==headers
        assert bound(policy['native_owner'])==owner and bound(policy['native_proof'])==result
        state.update(complete=True,producer_root=own['root_commit'],process=process_binding,capture=capture,junit=junit,
            engineering_execution=engineering,allocation=quantity,archive_files=len(snap['files']),archive_bytes=snap['total_bytes'],
            immutable_archive_checked_twice=True,readonly_original_artifact_prefix_AST_reused=True,
            materialized_git_blobs=sources,consumed_headers=headers,current_loaded_files_rehashed=len(loaded),
            original_preseal_quantity_settled=result['quantity_settled'],final_owner_quantity_settled=owner['quantity_settled'],
            unchanged_archive_primitives=list(primitives),base_sdk_unchanged=True,independent_archive_reading_complete=True,
            pure_cases=6,physical_model_windows=0,runtime_fingerprint=manifest['runtime_fingerprint'])
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(complete=False, finished=False, models_executed=False, native_repeated=False, full_P8_accepted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                output=C/'decoder-reading454-job-01', **read(OWN/'protocol.json')['limits']) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
