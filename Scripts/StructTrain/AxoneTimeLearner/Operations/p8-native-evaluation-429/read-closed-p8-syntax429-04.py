"""Read closed syntax artifacts, retaining the original negative auxiliary Job.

No compiler/model/tests. Verifies the two successful /Zs operations and every
materialized code blob; never promotes the original whole Job to natural0.
"""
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
OWN = C/'p8-native-evaluation429-read-source-04'
OWNER = C/'p8-native-evaluation429-read-owner-04'
OUT = D/'Reviews/p8-native-evaluation429-read-04'
ORIGINAL = D/'Reviews/p8-native-evaluation429-qualification-03'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import argv, files, git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref):
    assert record(ref['path']) == {k: ref[k] for k in ('bytes', 'sha256')}
    return read(ref['path'])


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
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_P8_closed_syntax429_scoped_readback' and policy['schema_version'] == 1
    assert policy['compiler_allowed'] is False and policy['models_allowed'] is False
    assert policy['original_whole_job_may_be_promoted'] is False
    assert (OWN/'qualified_compile394.py').read_bytes() == git(GIT, CACHE, 'show',
        '112ae76f7060d37495817857adb3788f85b68e6f:Scripts/StructTrain/AxoneTimeLearner/Operations/store-runtime-394/compile-arbor-store394.py')
    return own, policy


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, models_executed=False,
        source_syntax_repeated=False, fixture_bodies_executed=False, original_whole_job_accepted=False, full_P8_accepted=False)
    try:
        own, policy = declaration(); before = source_closure(SDK)
        assert before['root']['head'] == '686dbaf1267f2844f9eab939038617f0e9f7ae5c'
        owner = bound(policy['original03']['owner']); proof = bound(policy['original03']['proof']); job = owner['owned_job']
        assert owner['finished'] and not owner['complete'] and proof['finished'] and not proof['complete']
        assert job['validity'] == 'valid' and job['execution'] == 'descendants_remaining' and job['returncode'] == 1
        assert job['all_processes_closed'] and job['descendants_terminated']
        assert set(job['descendants_at_main_exit']) == set(job['job_pids_after_main_signal']) == {5156}
        assert proof['compiler_executed'] is True and proof['models_executed'] is False
        lifecycle = read(ORIGINAL/'compiler-auxiliary-lifecycle.json')
        assert lifecycle['operation_completed'] is True and 'operation_error' not in lifecycle
        assert lifecycle['observation_error'] == dict(type='RuntimeError', message='compiler_nonconsole_auxiliary_natural_exit_wait_expired')
        timeout = read(ORIGINAL/'compiler-auxiliary-timeout.json')
        remaining = timeout['last_nonconsole_auxiliaries']; assert len(remaining) == 1
        assert remaining[0]['pid'] == 5156 and remaining[0]['creation_filetime'] == '134412792562640858'
        assert Path(remaining[0]['executable']).name.lower() == 'vctip.exe'
        assert len(proof['syntax']) == 2
        inputs = read(ORIGINAL/'source-records.json'); original_root = inputs['root']; pulse = inputs['pulse']
        assert original_root == 'ed78bd63d07310760961ef16a8b5870e3de4c19a' and pulse == '09bbaa9fe94d749cdaef31285eb44de4b352856b'
        source = ORIGINAL/'source'
        spec = importlib.util.spec_from_file_location('closed429_qualified_blob_reader', OWN/'qualified_compile394.py')
        module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; spec.loader.exec_module(module); module.OUT = OUT
        observed = {}; total = 0
        for repository, commit, scope, prefix, tag in (
            (CACHE, original_root, 'Tests/Integration', '', 'root'),
            (CACHE/'Libraries/Nmsdk-PulseLib', pulse, 'Core', 'Libraries/Nmsdk-PulseLib/', 'pulse')):
            expected = files(GIT, repository, commit, scope)
            with module.Blobs(repository, 'read429-'+tag) as reader:
                for name, metadata in expected.items():
                    key = prefix+name; path = source/key
                    assert '..' not in path.parts and not path.is_symlink() and not path.is_junction()
                    ref = inputs['files'][key]; assert 0 <= ref['bytes'] <= 1024**2
                    raw = reader.get(commit, name)
                    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == metadata['oid']
                    assert dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()) == ref == record(path)
                    observed[key] = ref; total += len(raw)
        assert set(observed) == set(inputs['files']) and len(observed) == 636
        roles = []
        expected_sources = dict(core='Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborIndependentEvaluation.cpp',
            native='Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp')
        for role, relative in expected_sources.items():
            result = read(ORIGINAL/role/'syntax.json')
            assert result in proof['syntax'] and result['returncode'] == 0 and result['actual_Zs'] is True
            assert result['codegen_performed'] is False and result['test_bodies_executed'] is False
            assert Path(result['source']['path']) == source/relative
            assert record(source/relative) == {k: result['source'][k] for k in ('bytes', 'sha256')}
            response = Path(result['response']['path']); assert record(response) == {k: result['response'][k] for k in ('bytes', 'sha256')}
            text = response.read_text(encoding='utf-8'); assert text.endswith('\n')
            args = argv(text[:-1]); assert subprocess.list2cmdline(args)+'\n' == text and args[-1] == '/Zs'
            assert args.count(str(source/relative)) == 1 and not any(a.lower() in ('/c', '-c', '/link', '/ld', '/e', '/ep', '/p') for a in args)
            assert record(result['compiler']['path']) == {k: result['compiler'][k] for k in ('bytes', 'sha256')}
            for name in ('stdout', 'stderr'): assert record(ORIGINAL/role/(name+'.log')) == result[name]
            assert not any(path.suffix.lower() in ('.obj', '.pdb', '.exe', '.dll') for path in (ORIGINAL/role).iterdir())
            roles.append(result)
        fixture_text = (source/'Tests/Integration/Support/AxoneArborIndependentEvaluationChecks.inc').read_text()
        names = re.findall(r'TEST(?:_F)?\((AxoneArbor(?:EvaluationDesign|IndependentEvaluationCheck)),\s*(\w+)\)', fixture_text)
        assert len(names) == len(set(names)) == 27
        assert source_closure(SDK) == before
        state.update(complete=True, producer_root=own['root_commit'], original_source_root=original_root, pulse_source=pulse,
            cpp_syntax_scope_verified=True, syntax=roles, verified_source_files=len(observed), verified_source_bytes=total,
            actual_source_after_closed03_matches_original_Git_and_inventory=True,
            original_auxiliary_failure_preserved=True, known_forced_auxiliary=remaining[0],
            original03_whole_job_accepted=False, base_sdk_current_clean_and_head_verified=True,
            base_sdk_unchanged_during_this_review=True, declared_fixture_ids=[a+'.'+b for a, b in names],
            native_runtime_and_first_actual27_still_required=True, full_scientific_400_panel_decoder_and_manifest_still_required=True)
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; OWNER.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, models_executed=False, original_whole_job_accepted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'p8-native-evaluation429-read-job-04', memory_bytes=2*1024**3,
                         maximum_processes=16, maximum_wall_seconds=1800) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
