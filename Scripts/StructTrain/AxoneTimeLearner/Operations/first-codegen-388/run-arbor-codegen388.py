"""First real9475 Cal+NativeProbe codegen after scoped object recovery.

Original380 stopped before any compiler. It is not restarted or edited. This
fresh owner keeps its declaration/build; changes the cache type parser and output root.
Wrapper provenance is separate from the actual compiled9475/Pulse7e24/Bin27ff.
No source tests, /Zs, config generation or model/test bodies are repeated.
"""
import ctypes
import importlib.util
import os
import re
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
OWN = C/'arbor-codegen388-source-01'
OWNER = C/'arbor-codegen388-owner-01'
OUT = D/'Reviews/arbor-codegen388-build-01'
ORIGINAL_SOURCE = C/'arbor-runtime380-source-01'
ORIGINAL_ENTRY = C/'build-arbor-runtime380.py'
ORIGINAL_OUT = D/'Reviews/arbor-runtime380-build-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0',
                  PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import argv, git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref):
    assert record(ref['path']) == {key: ref[key] for key in ('bytes', 'sha256')}
    return read(ref['path'])


def declaration():
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']
        assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']),
                                   'index-pack', '--stdin'], stdin=stream,
                                  capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')
    assert Path(__file__).read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+own['workspace_path'])
    for row in own['files']:
        path = OWN/row['name']
        assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path'])
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show',
        own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_first_cal_machine_codegen_after_object_recovery_protocol' and policy['schema_version'] == 1
    assert policy['limits'] == dict(memory_bytes=6*1024**3, maximum_processes=16, maximum_wall_seconds=7200)
    assert policy['compiler_execution_allowed'] is True
    assert policy['test_bodies_allowed'] is False and policy['models_allowed'] is False
    old = bound(policy['prior_owner'])
    assert old['finished'] and not old['complete'] and old['owned_job']['all_processes_closed']
    assert old['owned_job']['execution'] == 'process_error' and old['owned_job']['returncode'] == 1
    assert old['owned_job']['validity'] == 'valid' and not old['owned_job']['descendants_terminated']
    prior = bound(policy['prior_proof'])
    assert prior['finished'] and not prior['complete']
    for name in ('joint-calibration.obj', 'native-probe.obj', 'compile-core-result.json', 'compile-native-result.json',
                 'link-result.json', 'runtime/Test_PulseLib_StorageComponents.exe'):
        assert not (ORIGINAL_OUT/name).exists(), 'prior_machine_codegen_exists_do_not_repeat_it'
    recovered_owner = bound(policy['recovery_owner'])
    recovered = bound(policy['recovery_proof'])
    assert recovered_owner['finished'] and recovered_owner['complete'] and natural(recovered_owner['owned_job'])
    assert recovered_owner['verification'] == policy['recovery_proof']
    assert recovered['finished'] and recovered['complete'] and recovered['source_files_verified'] == 225
    assert recovered['cache_heads_unchanged'] and recovered['declared_scoped_archives_verified']
    assert recovered['models_executed'] is False and recovered['compiler_executed'] is False
    assert [row['compiled_commit'] for row in recovered['repositories']] == [
        '9475c9f5406d809cd0c29889cdd97baacafb2674', '7e24d4f51883000d89be211dd0a5af9cdea19ef5',
        '27ff560bdefb4a0a8a59b607efb66f64ffefc3c3']
    assert all(row['missing_objects_after'] == 0 for row in recovered['repositories'])
    source_owner = bound(policy['source385_owner'])
    source = bound(policy['source385_proof'])
    assert source_owner['complete'] and source_owner['finished'] and natural(source_owner['owned_job'])
    assert source_owner['verification'] == policy['source385_proof']
    assert source['complete'] and source['models_executed'] is False
    assert len(source['probes']) == 9 and all(row['passed'] for row in source['probes'])
    assert record(ORIGINAL_SOURCE/'source.json') == policy['original_source_descriptor']
    descriptor = read(ORIGINAL_SOURCE/'source.json')
    assert descriptor['root_commit'] == '9475c9f5406d809cd0c29889cdd97baacafb2674'
    assert descriptor['pulse_commit'] == '7e24d4f51883000d89be211dd0a5af9cdea19ef5'
    assert descriptor['bin_commit'] == '27ff560bdefb4a0a8a59b607efb66f64ffefc3c3'
    assert record(ORIGINAL_ENTRY) == descriptor['entry_record']
    failed = bound(policy['prior387_owner'])
    prior387 = bound(policy['prior387_proof'])
    assert failed['finished'] and not failed['complete']
    failed_job = failed['owned_job']
    assert failed_job['execution'] == 'process_error' and failed_job['returncode'] == 1
    assert failed_job['validity'] == 'valid' and failed_job['all_processes_closed'] and not failed_job['descendants_terminated']
    assert prior387['finished'] and not prior387['complete']
    assert 'templates' in prior387['error'] and 'AssertionError' in prior387['error']
    prior_out = Path(policy['prior387_proof']['path']).parent
    for name in ('compiler-templates.json', 'build-plan.json', 'joint-calibration.obj', 'native-probe.obj',
                 'compile-core-result.json', 'compile-native-result.json', 'link-result.json',
                 'compile-core.stdout.log', 'compile-native.stdout.log', 'runtime/Test_PulseLib_StorageComponents.exe'):
        assert not (prior_out/name).exists(), 'prior387_codegen_or_plan_exists_do_not_repeat_it'
    assert policy['cache_program_types'] == ['FILEPATH', 'STRING', 'UNINITIALIZED']
    return own, policy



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

def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_first_cal_machine_codegen_after_recovery', complete=False,
                 models_executed=False, test_bodies_executed=False, full_P8_accepted=False)
    try:
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        assert kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x4000)
        own, policy = declaration()
        spec = importlib.util.spec_from_file_location('immutable_original_build380_for_first_codegen', ORIGINAL_ENTRY)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        original, original_policy = module.declaration()
        assert original_policy['limits'] == policy['limits']
        assert original_policy['compiler_auxiliary_wait_seconds'] == 1800
        assert original_policy['test_ids'] == policy['expected_test_ids'] and len(policy['expected_test_ids']) == 23
        # Source/git/compiler/library/math flags remain the original snapshot.
        # Cache parsing accepts the real declared type; compilation flags stay exact.
        module.OUT = OUT
        module.templates = templates
        state = module.build(original, original_policy)
        state.update(wrapper_producer_root=own['root_commit'], wrapper_record=record(__file__),
                     original_controller_record=record(ORIGINAL_ENTRY),
                     original_source_descriptor=policy['original_source_descriptor'],
                     recovery_owner=policy['recovery_owner'], recovery_proof=policy['recovery_proof'],
                     prior_failed_owner=policy['prior_owner'], original380_restarted=False,
                     new_attempt_namespace=True, successful_prior_codegen_repeated=False,
                     cache_make_program_parser_corrected=True, prior387_restarted=False,
                     prior387_failed_owner=policy['prior387_owner'])
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    # Original build preserves each successful obj/result before later checks;
    # do not recompile it if packaging/header/inventory metadata fails later.
    save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_arbor_codegen388_owner', complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'arbor-codegen388-job-01', memory_bytes=6*1024**3,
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
