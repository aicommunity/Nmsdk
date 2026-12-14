"""Read retained466 with its actual captured loader; never invoke a model."""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
VIEW = C.parent/'nmsdk-axone-sdks/4683d09e-p7read-01'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'p7-captured-loader470-source-01'
CONTROL = C/'p7-complete-control466-source-01'
OUT = D/'Reviews/p7-captured-loader470-01'
JOB = C/'p7-captured-loader470-job-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')


def need(condition, reason):
    if not condition:raise ValueError('P7_loader470_'+reason)


def record(path):
    path = Path(path);before = path.stat()
    need(path.is_file() and not path.is_symlink() and not path.is_junction() and 0 <= before.st_size <= 1024**2,
         'bounded_regular_file')
    raw = path.read_bytes();after = path.stat()
    need((before.st_ino, before.st_size, before.st_mtime_ns) == (after.st_ino, after.st_size, after.st_mtime_ns),
         'unchanged_read')
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path):record(path);return json.loads(Path(path).read_bytes())


def save(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()
    need(len(raw) <= 1024**2, 'output_budget')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(repo, commit, name):
    result = subprocess.run([str(GIT), '-C', str(repo), 'show', commit+':'+name],
                            capture_output=True, timeout=60, creationflags=0x08000000)
    need(result.returncode == 0 and 0 < len(result.stdout) <= 1024**2, 'git_source')
    return result.stdout


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and type(job['returncode']) is int and
            job['returncode'] == 0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path);module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module;spec.loader.exec_module(module);return module


def declaration():
    own = read(OWN/'source.json');policy = read(OWN/'protocol.json')
    need(own['kind'] == 'axone_P7_captured_loader_reader_source' and len(own['files']) == 3 and
         {row['name'] for row in own['files']} == {'p7_captured_loader_scope.py',
          'test_p7_captured_loader_scope.py', 'read-captured-loader470.py'}, 'source_schema')
    for row in own['files']:
        path = OWN/row['name'];ref = record(path)
        need(all(ref[k] == row[k] for k in ('bytes', 'sha256')) and
             path.read_bytes() == blob(CACHE, own['root_commit'], row['workspace_path']), 'actual_source_git_bytes')
        ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes() == (OWN/Path(__file__).name).read_bytes() and
         (OWN/'protocol.json').read_bytes() == blob(CACHE/'Bin', own['bin_commit'], own['policy_workspace_path']) and
         policy['kind'] == 'axone_P7_captured_loader_reader_protocol' and policy['schema_version'] == 1 and
         policy['control_family'] == 'p7wc-4683d09e-42780600b185' and policy['actual_cases'] == 11 and
         policy['new_source_tests'] == 6 and
         policy['limits'] == dict(memory_bytes=3*1024**3, maximum_processes=16, maximum_wall_seconds=7200) and
         all(policy[k] is True for k in ('complete_original_postflight_body_required', 'full_fresh_aggregate_required',
             'original_negative_preserved', 'actual_environment_not_relabelled')) and
         all(policy[k] is False for k in ('models_allowed', 'compiler_allowed', 'runtime_execution_allowed', 'scientific_P7_admitted')),
         'published_source_policy')
    pair = subprocess.run([str(GIT), '-C', str(CACHE), 'rev-parse', own['root_commit']+':Bin'],
                          capture_output=True, timeout=60, creationflags=0x08000000)
    need(pair.returncode == 0 and pair.stdout.decode().strip() == own['bin_commit'], 'source_gitlink')
    return own


def closed_evidence():
    refs = {}
    for phase, digest in (
            ('control', '44311a04b8556a5a99f223a47fa275c21d893dab7595c2fbb84b08c7c885012a'),
            ('aggregate', '6057428556b0e2a42d7f99074e06e22901507d28fba3109ff2ef1a1b6f5d3cd7'),
            ('postflight', 'b3edb0c97ce441fc14f0fa72b514106aa1bb86352d700039bf3448eb8849c41e')):
        proof_path = D/'Reviews'/('p7-complete-control466-'+phase+'-01')/'verification.json'
        owner_path = C/('p7-complete-control466-'+phase+'-owner-01')/'result.json'
        proof, owner = read(proof_path), read(owner_path)
        need(record(proof_path)['sha256'] == digest and owner['verification'] == record(proof_path) and
             owner['finished'] is True and proof['finished'] is True and owner['phase'] == proof['phase'] == phase,
             'original_phase_bytes_'+phase)
        job = owner['owned_job']
        if phase != 'postflight':
            need(owner['complete'] is True and proof['complete'] is True and natural(job), 'closed_positive_'+phase)
        else:
            need(owner['complete'] is False and proof['complete'] is False and
                 job['execution'] == 'process_error' and job['returncode'] == 1 and
                 job['all_processes_closed'] is True and job['descendants_terminated'] is False and
                 job['process_times']['creation_filetime'] == '134413432931805332' and
                 job['process_times']['exit_filetime'] == '134413441762645730' and
                 proof['error'].rstrip().endswith('ValueError: P7_runtime_bridge_explicit_loader_environment'),
                 'unchanged_original_postflight_negative')
        refs[phase+'_proof'], refs[phase+'_owner'] = record(proof_path), record(owner_path)
    return refs


def worker():
    state = dict(complete=False, finished=False, models_executed=False, compiler_executed=False,
                 native_execution_allowed=False, scientific_P7_admitted=False,
                 original_negative_promoted=False, arbitrary_Qt_modes_accepted=False)
    try:
        need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
        os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
        own = declaration();refs = closed_evidence();state['original_phase_evidence'] = refs
        sys.path[:0] = [str(OWN), str(CONTROL), str(VIEW), str(VIEW/'Scripts/StructTrain/AxoneTimeLearner')]
        path = CONTROL/'p7_complete_control_operations.py'
        need(path.read_bytes() == blob(CACHE, 'fdb47a02526909f762c4a86fcbc6b5cda14856cb',
             'Scripts/StructTrain/AxoneTimeLearner/'+path.name), 'qualified_immutable_control_operations')
        operations = load('P7_loader470_qualified_operations', path)
        operations.legacy().operations().configure_environment();p, binding = operations.source_binding()
        base = operations.base_preflight(p);plan = operations.plan_for(binding, base)
        need(plan['control_family'] == 'p7wc-4683d09e-42780600b185', 'exact_control_plan')
        projected = operations.legacy().operations().actual_context(p, binding, base['before']['context'])
        controls = {};raw_refs = {}
        for case in ('serial_0', *('parallel_'+str(i) for i in range(10))):
            suffix = 's0' if case == 'serial_0' else 'p'+case.split('_')[1]
            attempt = plan['control_family']+'-'+suffix+'-01';gate = D/'NativeChecks'/attempt
            paths = [gate/'runtime.json', gate/'native-gate/process/boundary-loaded-files.json',
                     gate/'native-gate/process/loaded-files.json']
            manifest, boundary, loaded = [read(path) for path in paths]
            controls[case] = dict(manifest=manifest, boundary=boundary, loaded=loaded,
                                 inventory=base['io'].runtime(str(D/'Runtime'/attempt)))
            for path in paths:raw_refs[str(path)] = record(path)
        loader = load('p7_captured_loader_scope', OWN/'p7_captured_loader_scope.py')
        scope = loader.CapturedLoaderScope(projected, controls)
        original_guard = base['guard'];bridge = loader.clone_bridge(original_guard.bridge, scope)
        tests = load('P7_loader470_actual_tests', OWN/'test_p7_captured_loader_scope.py')
        tests.ACTUAL = dict(context=projected, controls=controls, bridge=original_guard.bridge, guard=original_guard)
        with (OUT/'source-tests.log').open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        state['source_tests'] = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        need(state['source_tests'] == dict(tests_run=6, failures=0, errors=0, skipped=0), 'six_new_scoped_loader_checks')
        base['guard'] = loader.clone_guard(original_guard, bridge)
        state['runtime_control_binding'] = operations.legacy().postflight(p, binding, base, plan, OUT)
        final = read(OUT/'runtime-control-binding.json')
        need(final['complete'] is True and final['artifact_bound_control_accepted'] is True and
             final['all_eleven_physical_copies_rehashed'] is True and
             final['resource_aware_control_admission']['runtime_execution_authorized'] is True and
             final['actual_control_family'] == plan['control_family'] and final['scientific_P7_admitted'] is False,
             'complete_original_physical_and_independent_readback')
        for path, ref in raw_refs.items():need(record(path) == ref, 'retained_capture_changed')
        need(closed_evidence() == refs and operations.source_binding()[1] == binding and declaration() == own,
             'immutable_evidence_and_source_after_reading')
        state.update(complete=True, producer_root=own['root_commit'], producer_bin=own['bin_commit'],
                     loader_scope=scope.summary(), original_control_source_binding=binding,
                     full_original_postflight_statements_executed=True, old_suites_repeated=False,
                     retained_manifest_files=len(raw_refs), actual_control_models_replayed=False)
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    need(not sys.argv[1:], 'arguments');OUT.mkdir(exist_ok=False)
    sys.path.insert(0, str(VIEW))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'], output=JOB,
                     memory_bytes=3*1024**3, maximum_processes=16, maximum_wall_seconds=7200) as owned:
        closed = owned.wait()
    save(OUT/'owner.json', closed)
    return 0 if natural(closed) else 1


if __name__ == '__main__':raise SystemExit(main())
