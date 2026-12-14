"""Compile changed Cal, new ObservationStore and changed NativeProbe; list5 only.

Carried static objects remain bound to the accepted base SDK. The result is a
scoped extension, not a complete rebuild of the current root. No historical
Reports namespace scan, source tests, configuration generation or /Zs is run.
"""
import ast
from contextlib import ExitStack
import ctypes
import hashlib
import json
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
OWN = C/'arbor-store394-source-01'
OWNER = C/'arbor-store394-owner-01'
OUT = D/'Reviews/arbor-store394-build-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0',
                  PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import (argv, deploy_runtime_assets, files, git, link_inputs,
                                   materialize, read, record, resource_admission,
                                   run_command, save, saved_compiler_environment)
from owned_compiler_auxiliaries import compiler_auxiliary_scope
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure

NATIVE = 'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'
CAL = 'Core/TimeLearner/AxoneArborThresholdCalibration.cpp'
HEADER = 'Core/TimeLearner/AxoneArborThresholdCalibration.h'
STORE = 'Core/TimeLearner/AxoneArborObservationStore.cpp'
STORE_HEADER = 'Core/TimeLearner/AxoneArborObservationStore.h'


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def bound(reference):
    assert record(reference['path']) == {key: reference[key] for key in ('bytes', 'sha256')}
    return read(reference['path'])


def progress(phase, **values):
    raw = (json.dumps(dict(phase=phase, **values), sort_keys=True)+'\n').encode()
    assert len(raw) <= 16384
    temp = OUT/'progress.tmp'
    temp.write_bytes(raw)
    os.replace(temp, OUT/'progress.json')


def declaration():
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']
        assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            result = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']),
                                     'index-pack', '--stdin'], stdin=stream, capture_output=True,
                                    creationflags=0x08000000)
        assert result.returncode == 0, result.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name']
        assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path'])
        if path.suffix == '.py':
            ast.parse(path.read_bytes())
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Libraries/Nmsdk-PulseLib').decode().strip() == own['pulse_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_durable_arbor_observation_scoped_build_protocol'
    assert policy['schema_version'] == 1 and policy['test_bodies_allowed'] is False
    assert policy['training_allowed'] is False and policy['calibration_allowed'] is False
    assert policy['limits'] == dict(memory_bytes=6*1024**3, maximum_processes=16, maximum_wall_seconds=7200)
    assert len(policy['test_ids']) == len(set(policy['test_ids'])) == 5
    return own, policy


class Blobs:
    """One read-only process per repository; no full tracked Reports listing."""
    def __init__(self, repository, name):
        self.repository, self.name = repository, name

    def __enter__(self):
        self.errors = (OUT/('git-headers-'+self.name+'.stderr.log')).open('xb')
        self.process = subprocess.Popen([str(GIT), '-C', str(self.repository),
                                         '--work-tree='+str(self.repository), 'cat-file', '--batch'],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=self.errors, creationflags=0x08000000)
        return self

    def get(self, commit, path):
        assert len(commit) == 40 and '\n' not in path and '\r' not in path and '..' not in Path(path).parts
        self.process.stdin.write((commit+':'+path+'\n').encode())
        self.process.stdin.flush()
        header = self.process.stdout.readline(1024).split()
        assert len(header) == 3 and header[1] == b'blob', header
        size = int(header[2])
        assert 0 <= size <= 4*1024**2
        raw = self.process.stdout.read(size)
        assert len(raw) == size and self.process.stdout.read(1) == b'\n'
        return raw

    def __exit__(self, kind, error, tb):
        try:
            self.process.stdin.close()
            self.process.stdout.close()
            code = self.process.wait(timeout=30)
            if kind is None:
                assert code == 0
        except Exception:
            if kind is None:
                raise
        finally:
            self.errors.close()


def make_program(cache_text):
    rows = []
    for line in cache_text.splitlines():
        if line.startswith('CMAKE_MAKE_PROGRAM:'):
            match = re.fullmatch(r'CMAKE_MAKE_PROGRAM:([A-Z_]+)=(.*)', line)
            assert match is not None, 'malformed_make_program_cache_entry'
            rows.append(match.groups())
    assert len(rows) == 1, 'make_program_must_be_unique'
    kind, path = rows[0]
    assert kind in ('FILEPATH', 'STRING', 'UNINITIALIZED'), 'unsupported_make_program_cache_type'
    assert path and Path(path).is_absolute() and Path(path).name.lower() == 'ninja.exe', 'expected_absolute_ninja_executable'
    return path


def templates(build, compiler):
    cache = build/'CMakeCache.txt'
    assert cache.stat().st_size <= 1024**2
    program = make_program(cache.read_text())
    result = subprocess.run([program, '-C', str(build), '-t', 'commands', 'Test_PulseLib_StorageComponents'],
                            capture_output=True, creationflags=0x08000000)
    assert result.returncode == 0, result.stderr.decode(errors='replace')
    assert len(result.stdout) <= 16*1024**2
    selected = {}
    wanted = {'core': 'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborReadout.cpp',
              'native': 'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'}
    for line in result.stdout.decode('utf-8-sig').splitlines():
        if not any(Path(path).name in line for path in wanted.values()):
            continue
        arguments = argv(line)
        for key, path in wanted.items():
            if any(value.replace('\\', '/').endswith('/'+path) for value in arguments):
                assert key not in selected and os.path.samefile(arguments[0], compiler)
                selected[key] = arguments
    assert set(selected) == set(wanted)
    save(OUT/'compiler-templates.json', dict(commands=selected, ninja=dict(path=program, **record(program)),
         cache_record=record(cache), cache_type_independent_path_read=True))
    return selected, wanted

def compile_arguments(original, template, source, scope, obj, stem, policy):
    result = [str(policy['compiler']), '/I'+str(scope/'Libraries/Nmsdk-PulseLib/Core'),
              '/I'+str(SDK/'Libraries/Nmsdk-PulseLib/Core/TimeLearner')]
    selected, corpus = 0, 0
    skip = False
    for value in original[1:]:
        if skip:
            skip = False
            continue
        low = value.lower()
        assert not value.startswith('@') and not low.startswith(('/yc', '/yu', '/fa', '/fr'))
        # /fp:precise or /fp:fast controls floating point and is not /Fp output.
        if low.startswith('/fp:'):
            result.append(value)
            continue
        assert not low.startswith('/sourcedependencies')
        if low in ('/fo', '/fd', '/fp'):
            skip = True
            continue
        if low.startswith(('/fo', '/fd', '/fp')) or low in ('/showincludes', '/fs'):
            continue
        assert low not in ('/link', '/ld', '/e', '/ep', '/p', '/zs', '/mp')
        if value.startswith('-DNMSDK_AXONE_CORPUS_ROOT='):
            value = '-DNMSDK_AXONE_CORPUS_ROOT="'+scope.as_posix()+'"'
            corpus += 1
        if Path(value) == SDK/template:
            value = str(source)
            selected += 1
        value = value.replace(str(SDK/'Tests/Integration'), str(scope/'Tests/Integration'))
        value = value.replace((SDK/'Tests/Integration').as_posix(), (scope/'Tests/Integration').as_posix())
        result.append(value)
    assert not skip and selected == 1 and corpus == (1 if stem == 'native' else 0)
    result += ['/Fo'+str(obj), '/Fd'+str(OUT/(stem+'.pdb')),
               '/sourceDependencies', str(OUT/(stem+'-dependencies.json'))]
    return result


def actual_headers(stem, source, scope, materialized, before, external_roots, stack, readers, all_inputs):
    dependencies = read(OUT/(stem+'-dependencies.json'), 16*1024**2)
    assert dependencies['Version'] in ('1.0', '1.1', '1.2')
    data = dependencies['Data']
    assert os.path.samefile(data['Source'], source)
    assert not data.get('ImportedModules') and not data.get('ImportedHeaderUnits')
    paths = sorted({str(Path(value).resolve(strict=True)) for value in data['Includes']})
    assert paths and len(paths) <= 4096
    by_kind = dict(new_scope=0, base_project=0, external_toolchain=0)
    for raw_path in paths:
        path = Path(raw_path)
        assert path.stat().st_size <= 16*1024**2
        value = record(path)
        if path.is_relative_to(scope):
            relative = path.relative_to(scope).as_posix()
            assert relative in materialized and value == materialized[relative]
            by_kind['new_scope'] += 1
        elif path.is_relative_to(SDK):
            relative = path.relative_to(SDK).as_posix()
            module = next((name for name in ('Libraries/Nmsdk-PulseLib', 'Rdk', 'Bin')
                           if relative.startswith(name+'/')), '')
            repository = SDK/module
            commit = before[module or 'root']['head']
            key = module or 'root'
            if key not in readers:
                readers[key] = stack.enter_context(Blobs(repository, key.replace('/', '-')))
            item = relative[len(module)+1:] if module else relative
            expected = readers[key].get(commit, item)
            assert path.read_bytes().replace(b'\r\n', b'\n') == expected.replace(b'\r\n', b'\n'), 'base_header_differs_from_Git:'+relative
            by_kind['base_project'] += 1
        else:
            assert any(path.is_relative_to(root) for root in external_roots), 'undeclared_external_header:'+str(path)
            by_kind['external_toolchain'] += 1
        if str(path) in all_inputs:
            assert all_inputs[str(path)] == value
        all_inputs[str(path)] = value
    save(OUT/(stem+'-consumed-headers.json'), dict(header_count=len(paths), by_kind=by_kind,
         dependencies_record=record(OUT/(stem+'-dependencies.json')),
         observation='MSVC sourceDependencies records consumed headers; hashes read after this closed compile and rechecked at build end.'))



def materialize(git_exe, repository, commit, prefix, destination):
    """Read only declared blob OIDs; never let git archive visit unrelated Docs."""
    assert Path(git_exe) == GIT
    declared = files(GIT, repository, commit, prefix)
    assert declared and len(declared) <= 10000
    name = hashlib.sha256((str(repository)+':'+prefix).encode()).hexdigest()[:16]
    result = {}
    with Blobs(repository, 'materialize-'+name) as reader:
        for relative, expected in declared.items():
            assert expected['kind'] == 'blob' and expected['mode'] in ('100644', '100755')
            path = Path(relative)
            assert not path.is_absolute() and '..' not in path.parts
            raw = reader.get(commit, relative)
            assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == expected['oid']
            target = Path(destination)/path
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(raw)
            result[relative] = record(target)
    return result

def build(own, policy):
    progress('validating_declared_source_and_carried_build')
    assert own['pulse_commit'] == policy['new_pulse_commit']
    assert policy['store5_model_execution_requires_first23_closed_accounting'] is True
    upstream_owner = bound(policy['accepted_codegen388_owner'])
    upstream_proof = bound(policy['accepted_codegen388_proof'])
    assert upstream_owner['complete'] and upstream_owner['finished'] and natural(upstream_owner['owned_job'])
    assert upstream_owner['verification'] == policy['accepted_codegen388_proof']
    assert upstream_proof['complete'] and upstream_proof['new_executable_linked']
    assert upstream_proof['test_bodies_executed'] is False
    assert git(GIT, CACHE/'Libraries/Nmsdk-PulseLib', 'diff', '--name-status',
               policy['previous_cal_pulse_commit'], own['pulse_commit'], '--', 'Core').decode().splitlines() == policy['genuine_pulse_code_changes']
    assert git(GIT, CACHE, 'diff', '--name-status', policy['previous_cal_root_commit'],
               own['root_commit'], '--', 'Tests/Integration').decode().splitlines() == policy['genuine_test_code_changes']
    admitted = resource_admission(OUT)
    before = source_closure(SDK)
    assert before['root']['head'] == policy['compiled_base_root']
    assert before['Libraries/Nmsdk-PulseLib']['head'] == policy['base_pulse_commit']
    assert before['Rdk']['head'] == policy['rdk_commit']
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Rdk').decode().strip() == policy['rdk_commit']
    pulse_changes = git(GIT, CACHE/'Libraries/Nmsdk-PulseLib', 'diff', '--name-status',
                        policy['base_pulse_commit'], own['pulse_commit']).decode().splitlines()
    assert sorted(pulse_changes) == sorted('A\t'+path for path in
        (CAL, HEADER, STORE, STORE_HEADER,
         'Docs/Components/AxoneArborThresholdCalibration.md', 'Docs/Components/AxoneArborObservationStore.md'))
    root_changes = git(GIT, CACHE, 'diff', '--name-only', policy['compiled_base_root'],
                       own['root_commit'], '--', 'Libraries', 'Rdk').decode().splitlines()
    assert root_changes == ['Libraries/Nmsdk-PulseLib']
    for key in ('proof', 'owner', 'inputs'):
        bound(policy['accepted_base_extension'][key])
    old_owner = bound(policy['accepted_base_extension']['owner'])
    assert old_owner['complete'] and old_owner['finished'] and natural(old_owner['owned_job'])
    old_proof = bound(policy['accepted_base_extension']['proof'])
    assert old_proof['complete'] and old_proof['new_executable_linked'] and old_proof['test_bodies_executed'] is False
    for name in ('native_test_extension.py', 'owned_compiler_auxiliaries.py'):
        assert record(OWN/name) == policy['qualified_helpers'][name]
    gate = policy['compiler_lifecycle_qualification']
    qualification = bound(gate['proof'])
    qualification_owner = bound(gate['owner'])
    assert qualification['complete'] and qualification_owner['complete'] and natural(qualification_owner['owned_job'])
    assert qualification['source_tests'] == dict(tests_run=11, failures=0, errors=0, skipped=0)
    build_dir = Path(policy['build'])
    profile = read(policy['compile_profile']['path'])
    assert record(policy['compile_profile']['path']) == policy['compile_profile']['record']
    link_profile = read(policy['link_profile']['path'])
    assert record(policy['link_profile']['path']) == policy['link_profile']['record']
    assert record(build_dir/'CMakeCache.txt') == profile['cache_record']
    build_records = {str(path): record(path) for path in (build_dir/'CMakeCache.txt', build_dir/'build.ninja')}
    scope = OUT/'source'
    scope.mkdir()
    progress('materializing_declared_new_source')
    materialized = materialize(GIT, CACHE, own['root_commit'], 'Tests/Integration', scope)
    pulse = scope/'Libraries/Nmsdk-PulseLib'
    for name in (CAL, HEADER, STORE, STORE_HEADER):
        rows = materialize(GIT, CACHE/'Libraries/Nmsdk-PulseLib', own['pulse_commit'], name, pulse)
        materialized.update({'Libraries/Nmsdk-PulseLib/'+key: value for key, value in rows.items()})
    for corpus in policy['corpus_scopes']:
        rows = materialize(GIT, CACHE/'Bin', own['bin_commit'], corpus, scope/'Bin')
        materialized.update({'Bin/'+key: value for key, value in rows.items()})
    save(OUT/'materialized-source.json', materialized)
    compiler = Path(policy['compiler'])
    admitted_compiler = bound(policy['accepted_base_extension']['inputs'])['compiler']
    assert os.path.samefile(compiler, admitted_compiler['path'])
    assert record(compiler) == {key: admitted_compiler[key] for key in ('bytes', 'sha256')}
    selected, wanted = templates(build_dir, compiler)
    native_obj, cal_obj, store_obj = OUT/'native-probe.obj', OUT/'joint-calibration.obj', OUT/'observation-store.obj'
    compiles = {'store': compile_arguments(selected['core'], wanted['core'], pulse/STORE, scope, store_obj, 'store', policy),
                'core': compile_arguments(selected['core'], wanted['core'], pulse/CAL, scope, cal_obj, 'core', policy),
                'native': compile_arguments(selected['native'], wanted['native'], scope/NATIVE, scope, native_obj, 'native', policy)}
    old_target = Path(policy['base_runtime'])/'Test_PulseLib_StorageComponents.exe'
    inputs, libraries, _ = link_inputs(build_dir, old_target, None)
    objects, replacements = [], 0
    for value in inputs:
        if value.replace('\\', '/').endswith('/Test_PulseLib_AxoneNativeProbe.cpp.obj'):
            objects.append(str(native_obj))
            replacements += 1
        else:
            objects.append(str(build_dir/Path(value)))
    assert replacements == 1
    objects += [str(cal_obj), str(store_obj)]
    runtime = OUT/'runtime'
    runtime.mkdir()
    exe = runtime/old_target.name
    assert len(link_profile['commands']) == 1
    pieces = link_profile['commands'][0].split(' && ', 2)
    assert len(pieces) == 3 and pieces[0].lower().endswith(' /c "cd .')
    link = argv(pieces[1])
    assert link[1:3] == ['-E', 'vs_link_exe'] and '--' in link
    switches, responses, directories = set(), 0, 0
    for index, value in enumerate(link):
        if value.startswith('--intdir='):
            link[index] = '--intdir='+str(OUT/'link')
            directories += 1
        elif value.startswith('@'):
            assert value == '@CMakeFiles\\Test_PulseLib_StorageComponents.rsp'
            link[index] = '@'+str(OUT/'link-inputs.rsp')
            responses += 1
        else:
            for prefix, destination in (('/out:', exe), ('/pdb:', OUT/'extension.pdb'), ('/implib:', OUT/'extension.lib')):
                if value.lower().startswith(prefix):
                    link[index] = prefix+str(destination)
                    switches.add(prefix)
    assert switches == {'/out:', '/pdb:', '/implib:'} and responses == directories == 1
    (OUT/'link').mkdir()
    save(OUT/'build-plan.json', dict(compile_arguments=compiles, link_arguments=link, object_inputs=objects,
         library_arguments=libraries, compiler_executed=False, model_test_bodies_allowed=False))
    started = time.monotonic()
    compiled, consumed = {}, {}
    with compiler_auxiliary_scope(OUT, timeout_seconds=policy['compiler_auxiliary_wait_seconds']) as auxiliary:
        environment = saved_compiler_environment(policy['compiler_environment_record'], compiler, OUT)
        resolved, libraries, dependencies = link_inputs(build_dir, old_target, environment)
        assert resolved == inputs
        assert dependencies == bound(policy['accepted_base_extension']['inputs'])['dependencies']
        save(OUT/'carried-inputs.json', dict(dependencies=dependencies, base_source=before,
             source_lineage='Base686 immutable libraries/objects plus genuinely changed Cal, new ObservationStore and changed NativeProbe TUs; not full current SDK.'))
        external_roots = [Path(path).resolve(strict=True) for path in policy['external_header_roots']]
        with ExitStack() as stack:
            readers = {}
            for stem, source, obj in (('core', pulse/CAL, cal_obj), ('store', pulse/STORE, store_obj), ('native', scope/NATIVE, native_obj)):
                progress('compiling_'+stem, source=str(source))
                compiled[stem] = run_command(compiles[stem], OUT, 'compile-'+stem, environment, OUT)
                save(OUT/('compile-'+stem+'-result.json'), compiled[stem])
                assert compiled[stem]['returncode'] == 0 and obj.is_file(), 'new_'+stem+'_machine_compile_failed'
                progress('binding_consumed_'+stem+'_headers')
                actual_headers(stem, source, scope, materialized, before, external_roots, stack, readers, consumed)
        save(OUT/'consumed-header-inputs.json', consumed)
        (OUT/'link-inputs.rsp').write_text(subprocess.list2cmdline(objects+libraries)+'\n', encoding='utf-8')
        progress('linking_new_runtime')
        linked = run_command(link, OUT, 'link', environment, OUT)
        save(OUT/'link-result.json', linked)
        assert linked['returncode'] == 0 and exe.is_file(), 'new_arbor_runtime_link_failed'
        deployed = deploy_runtime_assets(policy['base_runtime'], runtime)
        arguments = [str(exe), '--gtest_list_tests', '--gtest_filter='+':'.join(policy['test_ids'])]
        listed = run_command(arguments, OUT, 'linked-tests', environment, runtime)
        save(OUT/'linked-tests-result.json', listed)
        assert listed['returncode'] == 0
        observed, suite = [], None
        for line in (OUT/'linked-tests.stdout.log').read_text(encoding='utf-8-sig').splitlines():
            if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.', line.strip()) and not line.startswith(' '):
                suite = line.strip()[:-1]
            elif line.startswith('  ') and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', line.strip()):
                assert suite is not None
                observed.append(suite+'.'+line.strip())
        assert sorted(observed) == sorted(policy['test_ids']) and len(observed) == 5
        save(OUT/'linked-inventory.json', dict(test_ids=observed, test_bodies_executed=False))
        progress('waiting_for_owned_compiler_auxiliaries', linked_required_tests=len(observed))
    for collection in (dependencies, deployed, consumed, build_records):
        assert all(record(path) == expected for path, expected in collection.items())
    assert all(record(scope/name) == expected for name, expected in materialized.items())
    assert source_closure(SDK) == before
    assert sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file()) <= policy['maximum_output_bytes']
    return dict(kind='axone_durable_arbor_observation_scoped_build', complete=True,
                producer_root=own['root_commit'], pulse_commit=own['pulse_commit'], bin_commit=own['bin_commit'],
                compiled_base_root=policy['compiled_base_root'], full_current_sdk_rebuilt=False,
                new_joint_calibration_object_compiled=True, new_observation_store_object_compiled=True,
                changed_native_probe_TU_compiled=True,
                new_executable_linked=True, actual_required_linked_ids=len(observed),
                base_tracked_source_closure_unchanged=True, carried_inputs_unchanged=True,
                consumed_headers_rechecked=True, models_executed=False, test_bodies_executed=False,
                training_performed=False, calibration_performed=False, full_P8_accepted=False,
                executable=dict(path=str(exe), **record(exe)), compile_results=compiled, link_result=linked,
                initial_resource_admission=admitted, auxiliary=auxiliary, wall_seconds=time.monotonic()-started)


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_arbor_store394_build_worker', complete=False, models_executed=False,
                 test_bodies_executed=False, full_P8_accepted=False)
    try:
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        assert kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x4000)
        own, policy = declaration()
        state = build(own, policy)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_arbor_store394_build_owner', complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'arbor-store394-job-01', memory_bytes=6*1024**3,
                         maximum_processes=16, maximum_wall_seconds=7200) as owned:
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
