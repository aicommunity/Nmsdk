"""Bounded qualification of exact full-scientific P7 input routing; no model."""
import ast
import hashlib
import importlib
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
OWN = C/'p7-scientific472-source-01'
CONTROL = C/'p7-complete-control466-source-01'
OUT = D/'Reviews/p7-scientific472-source-01'
JOB = C/'p7-scientific472-job-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB = 1024**2


def need(condition, reason):
    if not condition:raise ValueError('P7_scientific472_'+reason)


def record(path, bound=MIB):
    path = Path(path);before = path.stat()
    need(path.is_file() and not path.is_symlink() and not path.is_junction() and 0 <= before.st_size <= bound,
         'bounded_regular_file')
    raw = path.read_bytes();after = path.stat()
    need((before.st_ino, before.st_size, before.st_mtime_ns) == (after.st_ino, after.st_size, after.st_mtime_ns),
         'unchanged_file_read')
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path, bound=MIB):record(path, bound);return json.loads(Path(path).read_bytes())


def save(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()
    need(len(raw) <= MIB, 'output_budget')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(repo, commit, name):
    result = subprocess.run([str(GIT), '-C', str(repo), 'show', commit+':'+name],
                            capture_output=True, timeout=60, creationflags=0x08000000)
    need(result.returncode == 0 and 0 < len(result.stdout) <= MIB, 'git_source')
    return result.stdout


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and type(job['returncode']) is int and
            job['returncode'] == 0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path);module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module;spec.loader.exec_module(module);return module


def declaration():
    own = read(OWN/'source.json');policy = read(OWN/'protocol.json')
    need(own['kind'] == 'axone_P7_scientific_input128_source' and len(own['files']) == 4 and
         {row['name'] for row in own['files']} == {'p7_scientific_input_capacity.py', 'p7_scientific_input_scope.py',
          'test_p7_scientific_input_scope.py', 'qualify-scientific-inputs472.py'}, 'source_schema')
    for row in own['files']:
        path = OWN/row['name'];ref = record(path)
        need(all(ref[k] == row[k] for k in ('bytes', 'sha256')) and
             path.read_bytes() == blob(CACHE, own['root_commit'], row['workspace_path']), 'actual_source_git_bytes')
        ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes() == (OWN/Path(__file__).name).read_bytes() and
         (OWN/'protocol.json').read_bytes() == blob(CACHE/'Bin', own['bin_commit'], own['policy_workspace_path']) and
         policy['kind'] == 'axone_P7_scientific_input128_protocol' and policy['schema_version'] == 1 and
         policy['cases'] == 16740 and policy['groups'] == 1674 and policy['parents'] == 310 and
         policy['batches_per_parent'] == 54 and policy['maximum_members'] == 128 and
         policy['maximum_source_bytes'] == 32*MIB and policy['maximum_bundle_bytes'] == 64*MIB and
         policy['new_source_tests'] == 10 and
         all(policy[k] is True for k in ('closed_actual_capacity467_required', 'closed_actual_control466_required',
             'explicit_all_scientific_paths_required', 'historical32_and_control64_routes_preserved',
             'missing_scientific_receipt_must_not_fall_back')) and
         policy['limits'] == dict(memory_bytes=3*1024**3, maximum_processes=4, maximum_wall_seconds=1800) and
         all(policy[k] is False for k in ('models_allowed', 'compiler_allowed', 'scientific_P7_admitted', 'runtime_execution_allowed')),
         'published_source_policy')
    pair = subprocess.run([str(GIT), '-C', str(CACHE), 'rev-parse', own['root_commit']+':Bin'],
                          capture_output=True, timeout=60, creationflags=0x08000000)
    need(pair.returncode == 0 and pair.stdout.decode().strip() == own['bin_commit'], 'source_gitlink')
    return own, policy


def actual_audit():
    directory = D/'Reviews/p7-capacity467-01';job = C/'p7-capacity467-job-01'
    proof_path = directory/'verification.json';proof = read(proof_path);owner = read(directory/'owner.json')
    identity, request, closed = read(job/'owned-process.json'), read(job/'request.json'), read(job/'result.json')
    need(natural(owner) and owner == closed and identity['pid'] == 16400 and
         identity['creation_filetime'] == '134413411099154323' and
         identity['job_name'] == request['job_name'] == owner['job_name'] ==
         'Local\\AxoneWorker-7496afe2-0e4f-46d0-a583-1401f93c6291' and
         owner['process_times']['creation_filetime'] == identity['creation_filetime'] and
         int(owner['process_times']['exit_filetime']) > int(identity['creation_filetime']) and
         request['entry']['path'] == str(C/'audit-parent-inputs467.py') and
         request['arguments'] == ['--worker'] and
         (request['memory_bytes'], request['maximum_processes'], request['maximum_wall_seconds']) == (2*1024**3, 4, 14400),
         'exact_naturally_closed_original_audit467')
    source = read(C/'p7-capacity467-source-01/source.json');row = source['files'][0]
    raw = blob(CACHE, 'd75af293b7ce61c71fd5d7600f2987bb1afa0622', row['workspace_path'])
    need(source['root_commit'] == proof['producer_root'] == 'd75af293b7ce61c71fd5d7600f2987bb1afa0622' and
         source['bin_commit'] == proof['producer_bin'] == '027f8520ab307182730beca314a8ddc461e2ac5a' and
         raw == (C/'audit-parent-inputs467.py').read_bytes() == (C/'p7-capacity467-source-01'/row['name']).read_bytes() and
         request['entry']['size'] == len(raw) and request['entry']['sha256'] == hashlib.sha256(raw).hexdigest(),
         'actual_audit_producer_entry')
    counts_path = directory/'parent-member-counts.json'
    need(proof['detailed_counts'] == record(counts_path, 8*MIB), 'real_detailed_count_bytes')
    refs = {str(path):record(path, 8*MIB) for path in
            (proof_path, directory/'owner.json', job/'owned-process.json', job/'request.json', job/'result.json', counts_path)}
    return proof, read(counts_path, 8*MIB), refs


def worker():
    state = dict(complete=False, finished=False, models_executed=False, compiler_executed=False,
                 scientific_P7_admitted=False, runtime_execution_authorized=False)
    try:
        need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
        os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
        own, policy = declaration();proof, counts, refs = actual_audit()
        sys.path[:0] = [str(OWN), str(CONTROL), str(VIEW), str(VIEW/'Scripts/StructTrain/AxoneTimeLearner')]
        operations = load('P7_scientific472_qualified_control_operations', CONTROL/'p7_complete_control_operations.py')
        need((CONTROL/'p7_complete_control_operations.py').read_bytes() == blob(CACHE,
             'fdb47a02526909f762c4a86fcbc6b5cda14856cb', 'Scripts/StructTrain/AxoneTimeLearner/p7_complete_control_operations.py'),
             'qualified_control_operations')
        operations.legacy().operations().configure_environment();p, binding = operations.source_binding()
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before = source_closure(VIEW)
        import robustness_group_plan as group
        import p7_input_execution_adapter as adapter
        control_capacity, _ = operations.legacy().capacity_binding(p)
        capacity = load('p7_scientific_input_capacity', OWN/'p7_scientific_input_capacity.py')
        raw_bundle = (VIEW/'Scripts/StructTrain/AxoneTimeLearner/native_input_bundle.py').read_bytes()
        original = importlib.import_module(capacity.BASE_MODULE)
        need(original.MAXIMUM_MEMBERS == 32 and Path(adapter.__file__).resolve() == CONTROL/'p7_input_execution_adapter.py',
             'actual_qualified_bundle_routes')
        control_proof_path = D/'Reviews/p7-complete-control466-control-01/verification.json'
        control_proof = read(control_proof_path)
        control_owner = read(C/'p7-complete-control466-control-owner-01/result.json')
        need(record(control_proof_path)['sha256'] == '44311a04b8556a5a99f223a47fa275c21d893dab7595c2fbb84b08c7c885012a' and
             control_proof['complete'] is True and control_owner['complete'] is True and natural(control_owner['owned_job']) and
             control_owner['verification'] == record(control_proof_path), 'closed_actual_1plus10')
        control_gate = D/'NativeChecks/p7wc-4683d09e-42780600b185-s0-01'
        packed = read(control_gate/'external-inputs.bundle.json', 64*MIB)
        bundler = capacity.module(raw_bundle)
        control_capacity.module(raw_bundle).verify(control_gate/'external-inputs.bundle.json', verify_originals=False)
        index_path = VIEW/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/window-group-plan-v1/index.json'
        index = read(index_path);source_refs = {}
        def source_bytes(name):
            path = VIEW/name;ref = record(path);source_refs[name] = ref;return path.read_bytes()
        tests = load('P7_scientific472_actual_tests', OWN/'test_p7_scientific_input_scope.py')
        tests.ACTUAL = dict(index=index, load=source_bytes, root='4683d09e347a2fcbfe3e8cdf60458204e24365ba',
            data=str(D), pending=group.pending, proof=proof, counts=counts, capacity=capacity, bundler=bundler,
            adapter=adapter, control_capacity=control_capacity, original_bundle=original, raw_bundle=raw_bundle,
            package_fixture=str(OUT/'source-only-package-fixtures'), record=record, control_members=packed['members'],
            control_gate=str(control_gate), control_rows=[m['declaration'] for m in packed['members']],
            legacy_gate=str(D/'NativeChecks/alme-41f4f1c4-049-01'), scratch=str(OUT/'prospective-only-not-written'))
        with (OUT/'source-tests.log').open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        state['source_tests'] = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        need(state['source_tests'] == dict(tests_run=10, failures=0, errors=0, skipped=0), 'ten_new_scope_and_capacity_checks')
        scope = tests.ScientificRouting.scope
        scope.validate_counts(proof, counts);state['scope'] = scope.summary()
        for path, ref in refs.items():need(record(path, 8*MIB) == ref, 'audit_evidence_changed')
        for name, ref in source_refs.items():need(record(VIEW/name) == ref, 'group_source_changed')
        need(source_closure(VIEW) == before and operations.source_binding()[1] == binding and declaration()[0] == own,
             'source_or_control_binding_changed')
        state.update(complete=True, producer_root=own['root_commit'], producer_bin=own['bin_commit'],
                     actual_audit_evidence=refs, capacity_audit_maximum_members=proof['maximum_projected_scientific_members'],
                     source_groups_checked=len(source_refs), old_suites_repeated=False,
                     actual_scientific_actor_integration_complete=False)
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    need(not sys.argv[1:], 'arguments');OUT.mkdir(exist_ok=False)
    sys.path.insert(0, str(VIEW))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'], output=JOB,
                     memory_bytes=3*1024**3, maximum_processes=4, maximum_wall_seconds=1800) as owned:
        closed = owned.wait()
    save(OUT/'owner.json', closed)
    return 0 if natural(closed) else 1


if __name__ == '__main__':raise SystemExit(main())
