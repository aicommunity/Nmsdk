"""First machine code for IndependentEvaluation plus changed NativeProbe.

Carry accepted394 Cal/Store objects. Never repeat /Zs, earlier builds or model
bodies. A later metadata error must preserve newly produced objects/runtime.
"""
import ast
from contextlib import ExitStack
import hashlib
import importlib.util
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'p8-evaluation438-source-02'
OWNER = C/'p8-evaluation438-owner-02'
OUT = D/'Reviews/p8-evaluation438-build-02'
BASE394 = D/'Reviews/arbor-store394-build-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import (deploy_runtime_assets, files, git, read, record,
    resource_admission, run_command, save, saved_compiler_environment)
from owned_compiler_auxiliaries import compiler_auxiliary_scope
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure

NATIVE = 'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'
CHECKS = 'Tests/Integration/Support/AxoneArborIndependentEvaluationChecks.inc'
CORE = 'Core/TimeLearner/AxoneArborIndependentEvaluation.cpp'
HEADER = 'Core/TimeLearner/AxoneArborIndependentEvaluation.h'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and type(job['returncode']) is int and
            job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref, maximum=1024**2):
    assert record(ref['path']) == {k: ref[k] for k in ('bytes', 'sha256')}
    return read(ref['path'], maximum)


def progress(phase, **values):
    import json
    raw = (json.dumps(dict(phase=phase, **values), sort_keys=True)+'\n').encode()
    assert len(raw) <= 16384
    temporary = OUT/'progress.tmp'; temporary.write_bytes(raw)
    os.replace(temporary, OUT/'progress.json')


def declaration():
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    packet = own['packet_verification']; assert record(OWN/packet['name']) == {k: packet[k] for k in ('bytes', 'sha256')}
    verified = read(OWN/packet['name'])
    assert verified['complete'] and not verified['project_code_or_tests_executed'] and not verified['builds_or_models_executed']
    assert all(r['all_selected_objects_present'] and not r['alternates_or_remotes_used'] for r in verified['checks'])
    assert any(r['repository_path'] == '' and r['commit'] == own['root_commit'] and
        dict(path='Libraries/Nmsdk-PulseLib', commit=own['pulse_commit']) in r['gitlink_records']
        for r in verified['checks']), 'isolated_root_Pulse_gitlink_and_ancestor_required'
    for package in own['packs']:
        path = OWN/package['name']; assert record(path) == {k: package[k] for k in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name']; assert record(path) == {k: row[k] for k in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', row.get('source_commit', own['root_commit'])+':'+row['workspace_path'])
        if path.suffix == '.py': ast.parse(path.read_bytes(), filename=str(path))
    for module, commit in (('Bin', own['bin_commit']), ('Libraries/Nmsdk-PulseLib', own['pulse_commit'])):
        assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':'+module).decode().strip() == commit
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_P8_independent_evaluation_first_codegen' and policy['schema_version'] == 1
    assert policy['compiler_allowed'] and policy['link_allowed'] and not policy['test_bodies_allowed']
    assert not policy['models_allowed'] and not policy['training_allowed'] and not policy['calibration_allowed']
    assert policy['limits'] == dict(memory_bytes=6*1024**3, maximum_processes=16, maximum_wall_seconds=7200)
    assert policy['new_codegen_units'] == 2 and policy['compiler_auxiliary_wait_seconds'] == 1800
    for name in ('qualified_compile394.py', 'native_test_extension.py', 'owned_compiler_auxiliaries.py'):
        assert record(OWN/name) == policy['qualified_helpers'][name]
    failed_owner, failure = bound(policy['failed_source01']['owner']), bound(policy['failed_source01']['proof'])
    assert failed_owner['finished'] and not failed_owner['complete'] and failure['finished'] and not failure['complete']
    job = failed_owner['owned_job']
    assert job['execution'] == 'process_error' and job['returncode'] == 1 and job['validity'] == 'valid'
    assert job['all_processes_closed'] and not job['descendants_terminated']
    assert job['process_times']['creation_filetime'] == '134412945943138025'
    assert failure['compiler_executed'] is False and failure['models_executed'] is False
    assert 'Libraries/Nmsdk-PulseLib' in failure['error']
    return own, policy


def sources(own, policy, helper, syntax):
    scope = OUT/'source'; scope.mkdir()
    materialized = helper.materialize(GIT, CACHE, own['root_commit'], 'Tests/Integration', scope)
    rows = helper.materialize(GIT, CACHE/'Libraries/Nmsdk-PulseLib', own['pulse_commit'], 'Core', scope/'Libraries/Nmsdk-PulseLib')
    materialized.update({'Libraries/Nmsdk-PulseLib/'+key: value for key, value in rows.items()})
    original = read(Path(policy['syntax_original_directory'])/'source-records.json')
    assert original['root'] == syntax['original_source_root'] and original['pulse'] == syntax['pulse_source']
    assert materialized == original['files'] and len(materialized) == 636
    for corpus in policy['corpus_scopes']:
        rows = helper.materialize(GIT, CACHE/'Bin', own['bin_commit'], corpus, scope/'Bin')
        old = files(GIT, CACHE/'Bin', policy['carried394_bin'], corpus)
        new = files(GIT, CACHE/'Bin', own['bin_commit'], corpus)
        assert new == old, 'engineering_corpus_changed_since394'
        materialized.update({'Bin/'+key: value for key, value in rows.items()})
    fixtures = re.findall(r'TEST(?:_F)?\((AxoneArbor(?:EvaluationDesign|IndependentEvaluationCheck)),\s*(\w+)\)', (scope/CHECKS).read_text())
    test_ids = [suite+'.'+case for suite, case in fixtures]
    assert len(test_ids) == len(set(test_ids)) == 27 and test_ids == syntax['declared_fixture_ids'] == policy['test_ids']
    save(OUT/'materialized-source.json', materialized)
    return scope, materialized


def link_plan(base_plan, native_obj, evaluation_obj, runtime):
    old_native = str(BASE394/'native-probe.obj')
    assert base_plan['object_inputs'].count(old_native) == 1
    objects = [str(native_obj) if value == old_native else value for value in base_plan['object_inputs']]
    objects.append(str(evaluation_obj))
    for name in ('joint-calibration.obj', 'observation-store.obj'):
        assert objects.count(str(BASE394/name)) == 1
    assert len(objects) == len(set(objects)) == 92
    link = list(base_plan['link_arguments']); changed = set()
    for index, value in enumerate(link):
        if value == '--intdir='+str(BASE394/'link'):
            link[index] = '--intdir='+str(OUT/'link'); changed.add('directory')
        elif value == '@'+str(BASE394/'link-inputs.rsp'):
            link[index] = '@'+str(OUT/'link-inputs.rsp'); changed.add('response')
        else:
            for prefix, destination in (('/out:', runtime/'Test_PulseLib_StorageComponents.exe'),
                                        ('/pdb:', OUT/'extension.pdb'), ('/implib:', OUT/'extension.lib')):
                if value.lower().startswith(prefix):
                    link[index] = prefix+str(destination); changed.add(prefix)
    assert changed == {'directory', 'response', '/out:', '/pdb:', '/implib:'}
    return objects, list(base_plan['library_arguments']), link


def build(own, policy, state):
    helper = load('codegen438_qualified394', OWN/'qualified_compile394.py'); helper.OUT = OUT
    owner, accepted = bound(policy['accepted394']['owner']), bound(policy['accepted394']['proof'])
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and accepted['complete']
    assert owner['verification'] == policy['accepted394']['proof'] and accepted['new_executable_linked']
    assert accepted['test_bodies_executed'] is False
    lifecycle = policy['compiler_lifecycle_qualification']
    lifecycle_owner, lifecycle_proof = bound(lifecycle['owner']), bound(lifecycle['proof'])
    assert lifecycle_owner['complete'] and lifecycle_owner['finished'] and natural(lifecycle_owner['owned_job'])
    assert lifecycle_owner['verification'] == lifecycle['proof'] and lifecycle_proof['complete']
    assert lifecycle_proof['source_tests'] == dict(tests_run=11, failures=0, errors=0, skipped=0)
    read_owner, syntax = bound(policy['syntax429']['owner']), bound(policy['syntax429']['proof'])
    assert read_owner['complete'] and read_owner['finished'] and natural(read_owner['owned_job'])
    assert read_owner['verification'] == policy['syntax429']['proof'] and syntax['complete'] and syntax['cpp_syntax_scope_verified']
    assert syntax['original_whole_job_accepted'] is False and syntax['fixture_bodies_executed'] is False
    assert syntax['models_executed'] is False and all(row['returncode'] == 0 for row in syntax['syntax'])
    progress('validating_genuine_delta_and_carried394')
    assert git(GIT, CACHE, 'diff', '--name-status', policy['carried394_root'], own['root_commit'], '--', 'Tests/Integration').decode().splitlines() == [
        'M\t'+NATIVE, 'A\t'+CHECKS]
    assert git(GIT, CACHE/'Libraries/Nmsdk-PulseLib', 'diff', '--name-status', policy['carried394_pulse'], own['pulse_commit'], '--', 'Core').decode().splitlines() == [
        'A\t'+CORE, 'A\t'+HEADER]
    initial = source_closure(SDK); assert initial['root']['head'] == policy['compiled_base_root']
    assert all(initial[name]['head'] == commit for name, commit in policy['compiled_submodule_heads'].items())
    admission = resource_admission(OUT)
    base_plan = bound(policy['carried394_plan']); carried = bound(policy['carried394_inputs'])
    dependencies = carried['dependencies']; assert dependencies
    for path, ref in dependencies.items(): assert record(path) == ref
    for ref in policy['carried394_new_objects'].values(): assert record(ref['path']) == {k: ref[k] for k in ('bytes', 'sha256')}
    scope, materialized = sources(own, policy, helper, syntax)
    build_dir = Path(policy['build']); before_build = {str(path): record(path) for path in (build_dir/'CMakeCache.txt', build_dir/'build.ninja')}
    compiler = Path(policy['compiler']); assert record(compiler) == policy['compiler_record']
    selected, wanted = helper.templates(build_dir, compiler)
    templates = bound(policy['carried394_templates'])
    assert selected == templates['commands'] and record(build_dir/'CMakeCache.txt') == templates['cache_record']
    native_obj, evaluation_obj = OUT/'native-probe.obj', OUT/'independent-evaluation.obj'
    units = [('evaluation', scope/'Libraries/Nmsdk-PulseLib'/CORE, evaluation_obj, 'core'), ('native', scope/NATIVE, native_obj, 'native')]
    commands = {stem: helper.compile_arguments(selected[role], wanted[role], source, scope, obj, stem, policy)
                for stem, source, obj, role in units}
    runtime = OUT/'runtime'; runtime.mkdir(); (OUT/'link').mkdir()
    objects, libraries, link = link_plan(base_plan, native_obj, evaluation_obj, runtime)
    carried_objects = {path: record(path) for path in objects if path not in (str(native_obj), str(evaluation_obj))}
    assert len(carried_objects) == 90
    save(OUT/'build-plan.json', dict(compile_arguments=commands, link_arguments=link, object_inputs=objects,
        library_arguments=libraries, carried_object_records=carried_objects, compiler_executed=False,
        old394_objects_recompiled=False, models_allowed=False))
    compiled, consumed = {}, {}
    with compiler_auxiliary_scope(OUT, timeout_seconds=policy['compiler_auxiliary_wait_seconds']) as auxiliary:
        environment = saved_compiler_environment(policy['compiler_environment_record'], compiler, OUT)
        external = [Path(path).resolve(strict=True) for path in policy['external_header_roots']]
        with ExitStack() as stack:
            readers = {}
            for stem, source, obj, role in units:
                progress('compiling_new_'+stem)
                state['compiler_executed'] = True
                compiled[stem] = run_command(commands[stem], OUT, 'compile-'+stem, environment, OUT)
                save(OUT/('compile-'+stem+'-result.json'), compiled[stem])
                assert compiled[stem]['returncode'] == 0 and obj.is_file(), 'first_machine_compile_failed:'+stem
                save(OUT/(stem+'-object.json'), dict(source=dict(path=str(source), **record(source)),
                    object=dict(path=str(obj), **record(obj)), compile_result=compiled[stem], compiler=record(compiler)))
                helper.actual_headers(stem, source, scope, materialized, initial, external, stack, readers, consumed)
        save(OUT/'consumed-header-inputs.json', consumed)
        (OUT/'link-inputs.rsp').write_text(subprocess.list2cmdline(objects+libraries)+'\n', encoding='utf-8')
        progress('linking_new_evaluation_runtime')
        linked = run_command(link, OUT, 'link', environment, OUT); save(OUT/'link-result.json', linked)
        exe = runtime/'Test_PulseLib_StorageComponents.exe'
        assert linked['returncode'] == 0 and exe.is_file(), 'first_evaluation_link_failed'
        save(OUT/'linked-executable.json', dict(executable=dict(path=str(exe), **record(exe)), test_bodies_executed=False))
        state['new_executable_linked'] = True
        deployed = deploy_runtime_assets(BASE394/'runtime', runtime)
        listed = run_command([str(exe), '--gtest_list_tests', '--gtest_filter='+':'.join(policy['test_ids'])], OUT, 'linked-tests', environment, runtime)
        save(OUT/'linked-tests-result.json', listed); assert listed['returncode'] == 0
        observed, suite = [], None
        for line in (OUT/'linked-tests.stdout.log').read_text(encoding='utf-8-sig').splitlines():
            if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.', line.strip()) and not line.startswith(' '): suite = line.strip()[:-1]
            elif line.startswith('  ') and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', line.strip()):
                assert suite is not None; observed.append(suite+'.'+line.strip())
        assert sorted(observed) == sorted(policy['test_ids']) and len(observed) == 27
        save(OUT/'linked-inventory.json', dict(test_ids=observed, test_bodies_executed=False, scientific_P8_accepted=False))
        progress('waiting_for_owned_compiler_auxiliaries', linked_required_tests=27)
    for collection in (dependencies, carried_objects, deployed, consumed, before_build):
        assert all(record(path) == ref for path, ref in collection.items())
    assert all(record(scope/name) == ref for name, ref in materialized.items())
    assert source_closure(SDK) == initial
    assert sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file()) <= policy['maximum_output_bytes']
    return dict(complete=True, producer_root=own['root_commit'], pulse_commit=own['pulse_commit'], bin_commit=own['bin_commit'],
        kind='axone_P8_independent_evaluation_first_codegen_result', compiled_base_root=policy['compiled_base_root'],
        first_independent_evaluation_machine_code=True, changed_native_probe_TU_compiled=True, new_executable_linked=True,
        compiled_units=2, carried394_object_count=90, carried_object_hash_origin='observed_before_first438_codegen',
        old394_objects_recompiled=False, original429_syntax_repeated=False,
        original429_whole_job_promoted=False, base_sdk_unchanged=True, carried_inputs_unchanged=True, consumed_headers_rechecked=True,
        test_bodies_executed=False, models_executed=False, training_performed=False, calibration_performed=False,
        scientific_P8_accepted=False, actual27_and_independent_reading_still_required=True,
        executable=dict(path=str(exe), **record(exe)), compiled_objects={stem: read(OUT/(stem+'-object.json')) for stem, _, _, _ in units},
        linked_required_tests=27, auxiliary=auxiliary, initial_resource_admission=admission)


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, new_executable_linked=False, models_executed=False,
        test_bodies_executed=False, old_builds_repeated=False, source_syntax_repeated=False, scientific_P8_accepted=False)
    try:
        own, policy = declaration(); result = build(own, policy, state); state.update(result)
    except Exception:
        state['error'] = traceback.format_exc()
        state['successful_new_codegen_must_not_be_repeated_for_metadata'] = any((OUT/(stem+'-object.json')).is_file() for stem in ('evaluation', 'native'))
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(complete=False, models_executed=False, scientific_P8_accepted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                output=C/'p8-evaluation438-job-02', **read(OWN/'protocol.json')['limits']) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
