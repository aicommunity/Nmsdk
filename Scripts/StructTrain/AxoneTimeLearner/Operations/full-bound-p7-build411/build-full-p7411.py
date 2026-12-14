"""First full bound P7 compile/listing after published410 data and execution SDK.

Not registered by source qualification. Actual policy/SDK require genuine
closed410 and a later published Bin; no model test bodies are authorized here.
"""
import importlib.util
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
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'full-bound-p7411-source-01'
OWNER = C/'full-bound-p7411-owner-01'
OUT = D/'Reviews/full-bound-p7411-build-01'
ADMISSION = D/'Reviews/full-bound-p7411-admission-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import build, files, git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref, maximum=1024**2):
    assert record(ref['path']) == {key: ref[key] for key in ('bytes', 'sha256')}
    return read(ref['path'], maximum)


def declaration():
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']; assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            result = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                stdin=stream, capture_output=True, creationflags=0x08000000)
        assert result.returncode == 0, result.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name']; assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path'])
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_actual_full_bound_P7_build_controller' and policy['schema_version'] == 1
    assert policy['actual_build_allowed'] is True and policy['compiler_allowed'] is True
    assert policy['models_allowed'] is False and policy['scientific_P7_admitted'] is False
    assert policy['limits'] == dict(memory_bytes=6*1024**3, maximum_processes=16, maximum_wall_seconds=7200)
    for name, count in (('source411', 18), ('common409', 12)):
        gate = policy['qualifications'][name]
        owner, proof = bound(gate['owner']), bound(gate['proof'])
        assert owner['complete'] and owner['finished'] and natural(owner['owned_job']) and proof['complete']
        assert owner['verification'] == gate['proof']
        assert proof['source_tests'] == dict(tests_run=count, failures=0, errors=0, skipped=0)
        for filename, ref in gate['source_records'].items(): assert record(OWN/filename) == ref
        if name == 'source411':
            for scope, tree in proof['qualified_control_trees'].items():
                assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':'+scope).decode().strip() == tree
    lifecycle = policy['compiler_lifecycle_qualification']
    owner, proof = bound(lifecycle['owner']), bound(lifecycle['proof'])
    assert owner['complete'] and natural(owner['owned_job']) and proof['complete']
    assert proof['source_tests'] == dict(tests_run=11, failures=0, errors=0, skipped=0)
    assert record(OWN/'owned_compiler_auxiliaries.py') == lifecycle['source_records']['owned_compiler_auxiliaries.py']
    old_helper = Path(r'C:\Projects\nmsdk-axone-control\native-extension373-source-01\native_test_extension.py')
    assert record(old_helper) == lifecycle['source_records']['native_test_extension.py']
    import p7_common_corpus
    p7_common_corpus.compiler_core_unchanged((OWN/'native_test_extension.py').read_bytes(), old_helper.read_bytes())
    return own, policy


def worker():
    state = dict(complete=False, compiler_executed=False, models_executed=False, scientific_P7_admitted=False)
    context = {}
    try:
        own, policy = declaration(); ADMISSION.mkdir(exist_ok=False)
        import full_bound_p7_build as full
        import closed_p7_projection as original
        execution = C.parent/'nmsdk-axone-sdks'/own['root_commit'][:8]
        assert policy['execution_sdk_rule'] == 'C:/Projects/nmsdk-axone-sdks/<root8>'
        assert policy['build_policy_mode'] == 'qualified_full_bound_P7_from_closed410'
        # All runtime-controller modules come from one published execution SDK.
        sys.path[:0] = [str(execution/'Scripts/StructTrain/AxoneTimeLearner'), str(execution)]
        snapshot = load('full411_snapshot407', OWN/'author-bound-p7407.py')
        snapshot.pin_source(execution)
        compute = load('accounted_compute_handoff', execution/'Scripts/StructTrain/AxoneTimeLearner/accounted_compute_handoff.py')
        import bound_p7_authoring as authoring
        initial = source_closure(execution); compiled = source_closure(SDK)
        identity = full.execution_identity(own, initial, compiled)
        save(ADMISSION/'execution-source-identity.json', identity)
        seal = load('full411_actual_seal', execution/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
        data, marker, unused = seal.root_identity(D, '7d37d9df-beda-4bdd-9cc2-7068e364f154'); assert data == D
        def prepare():
            gate = full.closed_derivative(policy['closed410_publication'],
                lambda ref: authoring.read_reference(ref, maximum=32*1024**2),
                lambda ref: original.closed_authoring(ref, lambda row: authoring.read_reference(row, maximum=32*1024**2)))
            inventory = authoring.read_reference(gate['inventory'], maximum=32*1024**2)
            scope = Path(gate['projection_directory'])
            def physical(name):
                original.member(name); path = scope/name
                for part in (path, *path.parents):
                    assert not part.is_symlink() and not part.is_junction()
                    if part == scope: break
                assert path.is_file() and 0 < path.stat().st_size <= 1024**2
                return path.read_bytes()
            entries = files(GIT, CACHE/'Bin', own['bin_commit'], full.P7.removeprefix('Bin/').rstrip('/'))
            admitted = full.admitted_data(gate, inventory, physical,
                lambda name: entries.get(name.removeprefix('Bin/'), {}).get('oid'))
            pred = json.loads(physical(full.PRED))
            handoff = compute.readback(data, pred, seal)
            base_raw = git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+policy['base_build_template_workspace_path'])
            assert 0 < len(base_raw) <= 1024**2
            import hashlib
            assert dict(bytes=len(base_raw), sha256=hashlib.sha256(base_raw).hexdigest()) == policy['base_build_template_record']
            selected = full.build_policy(json.loads(base_raw), own, policy['frozen_test_source'], identity, admitted)
            assert selected['limits'] == policy['limits']
            assert selected['compiler_lifecycle_qualification'] == policy['compiler_lifecycle_qualification']
            context.update(gate=gate, inventory=inventory, physical=physical, handoff=handoff, build_policy=selected)
            save(ADMISSION/'resolved-build-policy.json', selected)
            save(ADMISSION/'published-data-admission.json', admitted)
            save(ADMISSION/'closed-input-records.json', gate['records'])
            return admitted

        def recheck(unused):
            assert source_closure(execution) == initial and source_closure(SDK) == compiled
            assert compute.changed(dict(P4_terminal_readback=context['handoff'])) is None
            for ref in context['gate']['records']:
                assert record(ref['path']) == {key: ref[key] for key in ('bytes', 'sha256')}
            import hashlib
            for name, ref in context['inventory']['files'].items():
                raw = context['physical'](name)
                assert dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()) == ref

        def compile_once(unused):
            context['build_entered'] = True
            result = build(own, context['build_policy'], OUT, GIT, CACHE, source_closure)
            context['completed_build_result'] = result
            return result

        state = full.execute(prepare=prepare, recheck=recheck, compile_and_list=compile_once)
        state.update(execution_source_identity=identity, actual_closed410_source_readback=True,
            actual_closed375_handoff_readback=True, models_executed=False, compiler_executed=True,
            actual_full_bound_compile_completed=True, scientific_P7_admitted=False,
            wrapper_producer_root=own['root_commit'], wrapper_record=record(__file__),
            runtime_artifact_and_actual1plus10_still_required=True)
    except Exception:
        state['complete'] = False; state['error'] = traceback.format_exc()
        completed = context.get('completed_build_result')
        state['compiler_executed'] = True if (OUT/'compile-result.json').is_file() else (
            None if context.get('build_entered') else False)
        if completed is not None:
            state['completed_build_result'] = completed
            state['successful_codegen_must_not_be_repeated'] = True
    state['finished'] = True; OUT.mkdir(exist_ok=True); save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(complete=False, models_executed=False, scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'full-bound-p7411-job-01', memory_bytes=6*1024**3,
                         maximum_processes=16, maximum_wall_seconds=7200) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
