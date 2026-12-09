"""Compile only the new evaluation source and full modified native unit /Zs."""
import ast
import hashlib
import importlib.util
import os
from pathlib import Path
import re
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
BUILD = C.parent/'nmsdk-axone-builds/686dbaf1-axone-packet-ready-release-01'
OWN = C/'p8-native-evaluation429-source-03'
OWNER = C/'p8-native-evaluation429-owner-03'
OUT = D/'Reviews/p8-native-evaluation429-qualification-03'
SOURCE = OUT/'source'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import argv, git, files, read, record, save, saved_compiler_environment
from owned_compiler_auxiliaries import compiler_auxiliary_scope
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure

UNIT = 'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'
INC = 'Tests/Integration/Support/AxoneArborIndependentEvaluationChecks.inc'
CPP = 'Core/TimeLearner/AxoneArborIndependentEvaluation.cpp'
HEADER = 'Core/TimeLearner/AxoneArborIndependentEvaluation.h'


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
    for package in own['packs']:
        path = OWN/package['name']; assert record(path) == {k: package[k] for k in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name']; assert record(path) == {k: row[k] for k in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path'])
        if path.suffix == '.py': ast.parse(path.read_bytes(), filename=str(path))
    assert Path(__file__).read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+own['workspace_path'])
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Libraries/Nmsdk-PulseLib').decode().strip() == own['pulse_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_P8_native_independent_evaluation_source_qualification' and policy['schema_version'] == 1
    assert policy['compiler_allowed'] is True and policy['link_allowed'] is False
    assert policy['models_allowed'] is False and policy['native_fixture_bodies_allowed'] is False
    assert policy['declared_cpp_fixtures'] == 27 and policy['actual_syntax_units'] == 2
    assert policy['limits'] == dict(memory_bytes=4*1024**3, maximum_processes=16, maximum_wall_seconds=3600)
    for key in ('owner', 'proof'):
        ref = policy['accepted394'][key]; assert record(ref['path']) == {k: ref[k] for k in ('bytes', 'sha256')}
    owner = read(policy['accepted394']['owner']['path']); proof = read(policy['accepted394']['proof']['path'])
    assert owner['complete'] and owner['finished'] and natural(owner['owned_job']) and proof['complete']
    assert (OWN/'qualified_compile394.py').read_bytes() == git(GIT, CACHE, 'show',
        '112ae76f7060d37495817857adb3788f85b68e6f:Scripts/StructTrain/AxoneTimeLearner/Operations/store-runtime-394/compile-arbor-store394.py')
    assert (OWN/'owned_compiler_auxiliaries.py').read_bytes() == (C/'arbor-store394-source-01/owned_compiler_auxiliaries.py').read_bytes()
    old = ast.parse((C/'arbor-store394-source-01/native_test_extension.py').read_bytes())
    new = ast.parse((OWN/'native_test_extension.py').read_bytes())
    for name in ('argv', 'files', 'saved_compiler_environment'):
        a = next(n for n in old.body if isinstance(n, ast.FunctionDef) and n.name == name)
        b = next(n for n in new.body if isinstance(n, ast.FunctionDef) and n.name == name)
        assert ast.dump(a, include_attributes=False) == ast.dump(b, include_attributes=False)
    for key in ('owner', 'proof'):
        ref = policy['original_precompiler_refusal'][key]
        assert record(ref['path']) == {k: ref[k] for k in ('bytes', 'sha256')}
    refused_owner = read(policy['original_precompiler_refusal']['owner']['path'])
    refused = read(policy['original_precompiler_refusal']['proof']['path'])
    assert refused_owner['finished'] and not refused_owner['complete'] and refused_owner['owned_job']['returncode'] == 1
    assert refused_owner['owned_job']['all_processes_closed'] and not refused_owner['owned_job']['descendants_terminated']
    assert refused['finished'] and not refused['complete'] and refused['compiler_executed'] is False
    for key in ('owner', 'proof'):
        ref = policy['original_archive_refusal'][key]
        assert record(ref['path']) == {k: ref[k] for k in ('bytes', 'sha256')}
    archive_owner = read(policy['original_archive_refusal']['owner']['path'])
    archive_refused = read(policy['original_archive_refusal']['proof']['path'])
    assert archive_owner['finished'] and not archive_owner['complete'] and archive_owner['owned_job']['returncode'] == 1
    assert archive_owner['owned_job']['all_processes_closed'] and not archive_owner['owned_job']['descendants_terminated']
    assert archive_refused['finished'] and not archive_refused['complete'] and archive_refused['compiler_executed'] is False
    return own, policy


def syntax(compiler, environment, commands, wanted, policy):
    results = []
    for role, relative in (('core', 'Libraries/Nmsdk-PulseLib/'+CPP), ('native', UNIT)):
        folder = OUT/role; folder.mkdir(); source = SOURCE/relative
        arguments = [str(compiler), '/I'+str(SOURCE/'Libraries/Nmsdk-PulseLib/Core'),
                     '/I'+str(SDK/'Libraries/Nmsdk-PulseLib/Core/TimeLearner'),
                     '/I'+str(SDK/'Tests/Integration/Libraries')]
        skip = False; selected = corpus = 0
        for value in commands[role][1:]:
            if skip: skip = False; continue
            low = value.lower()
            assert not value.startswith('@') and not low.startswith(('/yc', '/yu', '/fa', '/fr', '/sourcedependencies'))
            if low.startswith('/fp:'): arguments.append(value); continue
            if low in ('/fo', '/fd', '/fp'): skip = True; continue
            if low.startswith(('/fo', '/fd', '/fp')) or low in ('/c', '-c', '/fs', '/showincludes'): continue
            assert low not in ('/link', '/ld', '/e', '/ep', '/p', '/zs', '/mp')
            if value.startswith('-DNMSDK_AXONE_CORPUS_ROOT='):
                value = '-DNMSDK_AXONE_CORPUS_ROOT="'+SOURCE.as_posix()+'"'; corpus += 1
            if Path(value) == SDK/wanted[role]: value = str(source); selected += 1
            arguments.append(value)
        assert not skip and selected == 1 and corpus == (1 if role == 'native' else 0)
        arguments.append('/Zs')
        response = folder/'syntax.rsp'; response.write_text(subprocess.list2cmdline(arguments[1:])+'\n', encoding='utf-8')
        with (folder/'stdout.log').open('xb') as stdout, (folder/'stderr.log').open('xb') as stderr:
            process = subprocess.Popen([str(compiler), '@'+str(response)], cwd=folder, env=environment,
                stdout=stdout, stderr=stderr, creationflags=0x08000000)
            code = process.wait(timeout=900)
        result = dict(role=role, returncode=code, compiler_pid=process.pid,
            source=dict(path=str(source), **record(source)), response=dict(path=str(response), **record(response)),
            compiler=dict(path=str(compiler), **record(compiler)), stdout=record(folder/'stdout.log'), stderr=record(folder/'stderr.log'),
            actual_Zs=True, codegen_performed=False, test_bodies_executed=False)
        save(folder/'syntax.json', result); results.append(result)
        assert code == 0, 'new_cpp_syntax_refused:'+relative
        assert not any(path.suffix.lower() in ('.obj', '.pdb', '.exe', '.dll') for path in folder.iterdir())
        assert sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file()) <= policy['maximum_output_bytes']
    return results


def exact_scope(reader, repository, commit, scope, destination):
    expected = files(GIT, repository, commit, scope)
    assert expected and all(row['kind'] == 'blob' and row['mode'] in ('100644', '100755') for row in expected.values())
    observed = {}
    for name, metadata in sorted(expected.items()):
        path = destination/name
        assert path.is_relative_to(destination) and '..' not in path.parts
        raw = reader.get(commit, name)
        assert len(raw) <= 1024**2
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == metadata['oid']
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream: stream.write(raw)
        observed[name] = record(path)
    assert set(observed) == set(expected)
    return observed

def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, models_executed=False, native_fixture_bodies_executed=False,
        old_source_suites_repeated=False, previous_builds_repeated=False, scientific_P8_accepted=False)
    try:
        before = source_closure(SDK); own, policy = declaration()
        root_delta = git(GIT, CACHE, 'diff', '--name-only', policy['previous_root'], own['root_commit'], '--', 'Tests/Integration').decode().splitlines()
        pulse_delta = git(GIT, CACHE/'Libraries/Nmsdk-PulseLib', 'diff', '--name-only', policy['previous_pulse'], own['pulse_commit'], '--', 'Core').decode().splitlines()
        assert set(root_delta) == {UNIT, INC} and set(pulse_delta) == {CPP, HEADER}
        qualified = load('evaluation429_qualified_compiler_templates', OWN/'qualified_compile394.py'); qualified.OUT = OUT
        with qualified.Blobs(CACHE, 'evaluation429-root') as reader:
            sources = exact_scope(reader, CACHE, own['root_commit'], 'Tests/Integration', SOURCE)
        with qualified.Blobs(CACHE/'Libraries/Nmsdk-PulseLib', 'evaluation429-pulse') as reader:
            overlay = exact_scope(reader, CACHE/'Libraries/Nmsdk-PulseLib', own['pulse_commit'], 'Core', SOURCE/'Libraries/Nmsdk-PulseLib')
        sources.update({'Libraries/Nmsdk-PulseLib/'+k: v for k, v in overlay.items()})
        save(OUT/'source-records.json', dict(root=own['root_commit'], pulse=own['pulse_commit'], files=sources))
        fixtures = re.findall(r'TEST(?:_F)?\((AxoneArbor(?:EvaluationDesign|IndependentEvaluationCheck)),\s*(\w+)\)', (SOURCE/INC).read_text())
        assert len(fixtures) == len(set(fixtures)) == 27
        assert sum(group == 'AxoneArborEvaluationDesign' for group, unused in fixtures) == 18
        assert sum(group == 'AxoneArborIndependentEvaluationCheck' for group, unused in fixtures) == 9
        cache_before = {str(path): record(path) for path in (BUILD/'CMakeCache.txt', BUILD/'build.ninja')}
        compiler = Path(policy['compiler']); assert record(compiler) == policy['compiler_record']
        with compiler_auxiliary_scope(OUT, timeout_seconds=900):
            environment = saved_compiler_environment(policy['compiler_environment_record'], compiler, OUT)
            commands, wanted = qualified.templates(BUILD, compiler)
            state['compiler_executed'] = True
            state['syntax'] = syntax(compiler, environment, commands, wanted, policy)
        assert cache_before == {str(path): record(path) for path in (BUILD/'CMakeCache.txt', BUILD/'build.ninja')}
        assert source_closure(SDK) == before
        assert all(record(SOURCE/name) == ref for name, ref in sources.items())
        state.update(complete=True, producer_root=own['root_commit'], pulse_source=own['pulse_commit'], bin_source=own['bin_commit'],
            actual_Msvc_Zs_units=2, declared_cpp_fixtures=27, declared_design_fixtures=18, declared_native_fixtures=9,
            source_files=len(sources), source_bytes=sum(row['bytes'] for row in sources.values()), base_sdk_unchanged=True,
            no_objects_or_runtime_built=True, native_runtime_and_actual27_still_required=True,
            complete_scientific_400_panel_decoder_and_manifest_still_required=True)
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; OWNER.mkdir(exist_ok=False)
    state = dict(complete=False, models_executed=False, scientific_P8_accepted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'p8-native-evaluation429-job-03', memory_bytes=4*1024**3,
                         maximum_processes=16, maximum_wall_seconds=3600) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
