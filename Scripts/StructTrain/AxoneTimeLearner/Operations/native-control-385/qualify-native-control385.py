"""Exercise control boundaries with a non-spawning backend spy, never models.

No AST rerun: source383/384 already passed it. Real source/Git declarations are
read, but closed artifacts are not admitted and the disabled Native recipe must
be refused. Every main writes only into this qualification's fresh output.
"""
import importlib.util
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
OWN = C/'native-control385-source-01'
OWNER = C/'native-control385-owner-01'
OUT = C/'native-control385-output-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0',
                  PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def forbidden(*args, **kwargs):
    raise AssertionError('source_qualification_must_not_call_worker_body_native_or_artifact_audit')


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
    assert policy['kind'] == 'axone_native_control_source_qualification_protocol' and policy['schema_version'] == 1
    assert policy['models_allowed'] is False and policy['native_execution_allowed'] is False
    assert policy['limits'] == dict(memory_bytes=512*1024**2, maximum_processes=16, maximum_wall_seconds=1200)
    assert policy['minimum_available_physical_bytes'] == 1280*1024**2
    assert set(own['targets']) == {'artifact383', 'native384'}
    for name, row in own['targets'].items():
        path = Path(row['directory'])
        assert path == C/('native-control385-'+name+'-source-01')
        assert record(path/'source.json') == row['descriptor_record']
        target = read(path/'source.json')
        assert target['root_commit'] == own['root_commit'] and target['bin_commit'] == own['bin_commit']
        assert record(path/row['entry_name']) == target['entry_record']
        for item in target['files']:
            assert record(path/item['name']) == {key: item[key] for key in ('bytes', 'sha256')}
            assert (path/item['name']).read_bytes() == git(GIT, CACHE, 'show',
                own['root_commit']+':'+item['workspace_path'])
        assert record(path/'protocol.json') == target['policy_record']
        assert (path/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show',
            own['bin_commit']+':'+target['policy_workspace_path'])
    return own, policy


def load_target(name, row, arguments):
    saved = sys.argv[:]
    saved_path = sys.path[:]
    path = Path(row['directory'])/row['entry_name']
    try:
        sys.argv = [str(path), *arguments]
        sys.path.insert(0, str(path.parent))
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        module.DECLARED_PRODUCTION_OWN = module.OWN
        module.OWN = path.parent  # Isolated metadata, never occupy actual OWN01.
        return module
    finally:
        sys.argv = saved
        sys.path[:] = saved_path


def main_spy(module, label, arguments, expected):
    seen = []
    class NonSpawningWorker:
        def __init__(self, **values):
            seen.append(values)
        def __enter__(self):
            return self
        def __exit__(self, *values):
            return False
        def wait(self):
            return dict(execution='completed', validity='valid', returncode=0,
                        all_processes_closed=True, descendants_terminated=False,
                        synthetic_source_spy=True)
    module.OWNED_WORKER_SOURCE_CHECK_ONLY = True
    module.OwnedWorker = NonSpawningWorker
    module.worker = forbidden
    if hasattr(module, 'audit'):
        module.audit = forbidden
    if hasattr(module, 'seal_worker'):
        module.seal_worker = forbidden
        module.run_native_gate = forbidden
    owner = OUT/(label+'-owner')
    missing = OUT/(label+'-no-artifact-result')
    module.OWNER = owner
    if getattr(module, 'PREFLIGHT', False):
        module.PREFLIGHT_OWNER = owner
    module.OUT = missing
    assert not owner.exists() and not missing.exists()
    before_claim = getattr(module, 'CLAIM', None)
    if before_claim is not None:
        assert not before_claim.parent.exists()
    saved = sys.argv[:]
    try:
        sys.argv = [str(module.__file__), *arguments]
        assert module.main() == 1  # No fabricated closed artifact/result.
    finally:
        sys.argv = saved
    assert len(seen) == 1
    actual = seen[0]
    assert actual['python'] == sys.executable and actual['entry'] == Path(module.__file__)
    for key, value in expected.items():
        assert actual[key] == value, 'owned_dispatch_argument_changed:'+key
    report = read(owner/'result.json')
    assert report['complete'] is False and report['owned_job']['synthetic_source_spy']
    assert not missing.exists()
    if before_claim is not None:
        assert not before_claim.parent.exists()
    return dict(probe=label, passed=True, expected_returncode=1,
                note='Synthetic non-spawning backend; not an actual Job or model result.')


def route_spy(module, label, arguments, function):
    calls = []
    def selected():
        calls.append(True)
        return 73
    setattr(module, function, selected)
    saved = sys.argv[:]
    try:
        sys.argv = [str(module.__file__), *arguments]
        assert module.main() == 73 and len(calls) == 1
    finally:
        sys.argv = saved
        setattr(module, function, forbidden)
    return dict(probe=label, passed=True, body_invoked=False)


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_native_control_source_qualification', complete=False,
                 models_executed=False, compiler_executed=False, native_executed=False,
                 full_P8_accepted=False, native_or_artifact_runtime_admitted=False, probes=[])
    try:
        state['initial_available_physical_bytes'] = memory()['available_physical_bytes']
        assert state['initial_available_physical_bytes'] >= 1280*1024**2, 'wait_for_memory_before_source_probes'
        own, policy = declaration()
        assert not (C/'arbor-artifacts383-source-01').exists() and not (C/'arbor-native384-source-01').exists(), 'production_source_already_staged_do_not_requalify'
        artifact = load_target('artifact383_source_qualification', own['targets']['artifact383'], [])
        native = load_target('native384_source_qualification', own['targets']['native384'], [])
        preflight = load_target('native384_preflight_source_qualification', own['targets']['native384'], ['--preflight'])
        real_paths = [artifact.DECLARED_PRODUCTION_OWN, native.DECLARED_PRODUCTION_OWN,
                      artifact.OWNER, artifact.OUT, native.OWNER, native.PREFLIGHT_OWNER, native.OUT,
                      native.PREFLIGHT_OUT, native.CLAIM.parent, C/'arbor-artifacts383-job-01',
                      C/'arbor-native384-job-01', C/'arbor-native384-preflight-job-01', C/'arbor-native384-seal-job-01']
        assert all(not path.exists() for path in real_paths), 'actual_controller_attempt_already_exists_do_not_qualify_it_again'
        artifact.declaration()
        state['probes'].append(dict(probe='artifact383_real_source_declaration', passed=True))
        try:
            native.declaration()
        except AssertionError as error:
            assert str(error) == 'publish_actual_closed_runtime_recipe_first'
        else:
            raise AssertionError('disabled_null_record_recipe_was_admitted')
        state['probes'].append(dict(probe='native384_disabled_recipe_refused_before_artifacts', passed=True))
        state['probes'].append(main_spy(artifact, 'artifact383_main', [], dict(
            arguments=['--worker'], output=C/'arbor-artifacts383-job-01',
            memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=1800)))
        state['probes'].append(main_spy(native, 'native384_main', [], dict(
            arguments=['--worker'], output=C/'arbor-native384-job-01',
            memory_bytes=8*1024**3, maximum_processes=32, maximum_wall_seconds=203400)))
        state['probes'].append(main_spy(preflight, 'native384_preflight_main', ['--preflight'], dict(
            arguments=['--worker', '--preflight'], output=C/'arbor-native384-preflight-job-01',
            memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=1800)))
        state['probes'].append(route_spy(artifact, 'artifact383_worker_route', ['--worker'], 'worker'))
        state['probes'].append(route_spy(native, 'native384_worker_route', ['--worker'], 'worker'))
        state['probes'].append(route_spy(preflight, 'native384_preflight_worker_route', ['--worker', '--preflight'], 'worker'))
        state['probes'].append(route_spy(native, 'native384_seal_route', ['--seal'], 'seal_worker'))
        assert all(not path.exists() for path in real_paths)
        assert [row['probe'] for row in state['probes']] == policy['expected_probes']
        state.update(complete=True, producer_root=own['root_commit'],
                     actual_attempt_paths_still_absent=True, source_only=True,
                     isolated_source_descriptor_copies=True,
                     ast_repeated=False, full_main_preflight_still_required=True,
                     physical_windows_checked=0)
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
    state = dict(kind='axone_native_control385_owner', complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'native-control385-job-01', memory_bytes=512*1024**2,
                         maximum_processes=16, maximum_wall_seconds=1200) as owned:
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
