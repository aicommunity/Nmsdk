"""Qualify only the new first-codegen wrapper; never repeat source3859."""
import ast
import importlib.util
from pathlib import Path
import socket
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN = C/'arbor-store394-source-01'
OUT = D/'Reviews/arbor-store394-preflight-01'
OWNER = C/'arbor-store394-preflight-owner-01'
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, source385_nine_repeated=False,
                 compiler_executed=False, models_executed=False, codegen_executed=False)
    try:
        entry = C/'compile-arbor-store394.py'
        assert record(entry) == read(OWN/'source.json')['entry_record']
        ast.parse(entry.read_bytes(), filename=str(entry))
        module = load('store394_only_preflight', entry)
        own, manifest = module.declaration()
        admitted = module.bound(manifest['accepted_codegen388_owner'])
        accepted = module.bound(manifest['accepted_codegen388_proof'])
        assert admitted['complete'] and admitted['finished'] and module.natural(admitted['owned_job'])
        assert accepted['complete'] and accepted['new_executable_linked']
        pulse_delta = module.git(module.GIT, module.CACHE/'Libraries/Nmsdk-PulseLib', 'diff', '--name-status',
            manifest['previous_cal_pulse_commit'], own['pulse_commit'], '--', 'Core').decode().splitlines()
        test_delta = module.git(module.GIT, module.CACHE, 'diff', '--name-status',
            manifest['previous_cal_root_commit'], own['root_commit'], '--', 'Tests/Integration').decode().splitlines()
        assert pulse_delta == manifest['genuine_pulse_code_changes'] and test_delta == manifest['genuine_test_code_changes']
        scope = OUT/'source'
        scope.mkdir()
        production_out = module.OUT
        module.OUT = OUT
        materialized = module.materialize(module.GIT,module.CACHE,own['root_commit'],'Tests/Integration',scope)
        for name in (module.CAL,module.HEADER,module.STORE,module.STORE_HEADER):
            rows = module.materialize(module.GIT,module.CACHE/'Libraries/Nmsdk-PulseLib',own['pulse_commit'],name,scope/'Libraries/Nmsdk-PulseLib')
            materialized.update({'Libraries/Nmsdk-PulseLib/'+key:value for key,value in rows.items()})
        for name in manifest['corpus_scopes']:
            rows = module.materialize(module.GIT,module.CACHE/'Bin',own['bin_commit'],name,scope/'Bin')
            materialized.update({'Bin/'+key:value for key,value in rows.items()})
        module.save(OUT/'materialized-source.json',materialized)
        compiler = Path(manifest['compiler'])
        selected,wanted = module.templates(Path(manifest['build']),compiler)
        commands = {}
        for role,relative in (('core',module.CAL),('store',module.STORE),('native',module.NATIVE)):
            base_role = 'native' if role=='native' else 'core'
            source = scope/relative if role=='native' else scope/'Libraries/Nmsdk-PulseLib'/relative
            commands[role] = module.compile_arguments(selected[base_role],wanted[base_role],source,scope,OUT/(role+'.obj'),role,manifest)
            assert str(source) in commands[role] and not (OUT/(role+'.obj')).exists()
        assert len(materialized) == 228 and set(commands) == {'core','store','native'}
        module.save(OUT/'compile-arguments.json',commands)
        module.OUT = production_out
        helper = C/'native-control385-source-01/qualify-native-control385.py'
        assert record(helper) == dict(bytes=12696, sha256='9c65614678d44174d658d568650ecaf6f5c75f3e8d34cb4a437a32332fd81168')
        spy = load('qualified_source385_spy_helper_only', helper)
        spy.OUT = OUT/'spies'
        spy.OUT.mkdir()
        actual = [module.OWNER, module.OUT, C/'arbor-store394-job-01']
        assert all(not path.exists() for path in actual)
        main = spy.main_spy(module, 'store394_main', [], dict(
            arguments=['--worker'], output=C/'arbor-store394-job-01',
            memory_bytes=6*1024**3, maximum_processes=16, maximum_wall_seconds=7200))
        route = spy.route_spy(module, 'store394_worker_route', ['--worker'], 'worker')
        assert all(not path.exists() for path in actual)
        state.update(complete=True, producer_root=own['root_commit'],
                     actual_source_declaration=True, new_controller_ast=True,
                     materialized_git_blobs=len(materialized), planned_compile_roles=sorted(commands), genuine_cpp_delta_checked=True,
                     probes=[main, route], real_recovery_paths_still_absent=True,
                     source_entry_record=record(entry), qualified_spy_helper_record=record(helper))
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    OWNER.mkdir(exist_ok=False)
    state = dict(complete=False, models_executed=False, source385_nine_repeated=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'arbor-store394-preflight-job-01', memory_bytes=2*1024**3,
                         maximum_processes=16, maximum_wall_seconds=1800) as owned:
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
