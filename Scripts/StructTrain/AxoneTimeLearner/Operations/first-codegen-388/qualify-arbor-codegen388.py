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
OWN = C/'arbor-codegen388-source-01'
OUT = D/'Reviews/arbor-codegen388-preflight-01'
OWNER = C/'arbor-codegen388-preflight-owner-01'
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
        entry = C/'run-arbor-codegen388.py'
        assert record(entry) == read(OWN/'source.json')['entry_record']
        ast.parse(entry.read_bytes(), filename=str(entry))
        module = load('codegen388_only_preflight', entry)
        own, manifest = module.declaration()
        parser_checks = 0
        for kind in ('FILEPATH', 'STRING', 'UNINITIALIZED'):
            assert module.make_program('CMAKE_MAKE_PROGRAM:'+kind+'=C:/Qt/Tools/Ninja/ninja.exe') == 'C:/Qt/Tools/Ninja/ninja.exe'
            parser_checks += 1
        for raw in ('', 'CMAKE_MAKE_PROGRAM:FILEPATH=', 'CMAKE_MAKE_PROGRAM:FILEPATH=ninja.exe',
                    'CMAKE_MAKE_PROGRAM:FILEPATH=C:/Qt/make.exe',
                    'CMAKE_MAKE_PROGRAM:BOOL=C:/Qt/ninja.exe',
                    'CMAKE_MAKE_PROGRAM:FILEPATH=C:/Qt/ninja.exe\nCMAKE_MAKE_PROGRAM:UNINITIALIZED=C:/Qt/ninja.exe'):
            try:
                module.make_program(raw)
            except AssertionError:
                parser_checks += 1
            else:
                raise AssertionError('malformed_cache_accepted')
        original = module.read(module.ORIGINAL_SOURCE/'protocol.json')
        compiler = Path(original['compiler'])
        module.OUT = OUT/'templates'
        module.OUT.mkdir()
        selected, wanted = module.templates(Path(original['build']), compiler)
        assert set(selected) == set(wanted) == {'core', 'native'}
        module.OUT = D/'Reviews/arbor-codegen388-build-01'
        helper = C/'native-control385-source-01/qualify-native-control385.py'
        assert record(helper) == dict(bytes=12696, sha256='9c65614678d44174d658d568650ecaf6f5c75f3e8d34cb4a437a32332fd81168')
        spy = load('qualified_source385_spy_helper_only', helper)
        spy.OUT = OUT/'spies'
        spy.OUT.mkdir()
        actual = [module.OWNER, module.OUT, C/'arbor-codegen388-job-01']
        assert all(not path.exists() for path in actual)
        main = spy.main_spy(module, 'codegen388_main', [], dict(
            arguments=['--worker'], output=C/'arbor-codegen388-job-01',
            memory_bytes=6*1024**3, maximum_processes=16, maximum_wall_seconds=7200))
        route = spy.route_spy(module, 'codegen388_worker_route', ['--worker'], 'worker')
        assert all(not path.exists() for path in actual)
        state.update(complete=True, producer_root=own['root_commit'],
                     actual_source_declaration=True, new_controller_ast=True,
                     cache_parser_cases=parser_checks, actual_compiler_templates_read=True, compiler_template_count=len(selected),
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
                         output=C/'arbor-codegen388-preflight-job-01', memory_bytes=512*1024**2,
                         maximum_processes=16, maximum_wall_seconds=600) as owned:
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
