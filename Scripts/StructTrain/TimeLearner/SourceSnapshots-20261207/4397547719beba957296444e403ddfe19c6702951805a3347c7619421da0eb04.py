from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys, threading, time, traceback, xml.etree.ElementTree as ET
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
q = json.loads((c / 'request.json').read_bytes())
out = Path(q['output'])
out.mkdir()
log = (out / 'worker.log').open('x', buffering=1)
sys.stdout = log
sys.stderr = log
sys.path.insert(0, q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record, resolved_libraries, runtime_content_identity, digest_json
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect, stop
from Scripts.StructTrain.TimeLearner.collector_provenance import capture_training_algorithm_inventory

def load(p):
    return json.loads(p.read_bytes())

def write(p, v):
    with p.open('x', encoding='utf8', newline='\n') as f:
        json.dump(v, f, indent=2, allow_nan=False)
        f.write('\n')

def git(source, *args, input=None):
    r = subprocess.run(['git', '-C', str(source), *args], input=input, capture_output=True, timeout=120, env={**os.environ, 'GIT_NO_LAZY_FETCH': '1', 'GIT_OPTIONAL_LOCKS': '0'})
    assert r.returncode == 0, r.stderr.decode()
    return r.stdout

def verify_source(source, projection):
    assert git(source, 'rev-parse', 'HEAD').decode().strip() == projection['commit'] and git(source, 'rev-parse', '--show-toplevel').decode().strip() == str(source)
    for name, row in projection['inventory'].items():
        p = source / name
        assert p.is_file() and (not p.is_symlink())
        raw = p.read_bytes()
        assert (len(raw), hashlib.sha256(raw).hexdigest()) == (row['bytes'], row['sha256']) and git(source, 'cat-file', 'blob', row['git_blob']) == raw
    assert git(source, 'status', '--porcelain', '--untracked-files=all', '--ignore-submodules=all') == b''

def restore_source(source, projection, packet):
    assert not source.exists()
    source.mkdir(parents=True)
    assert (packet.stat().st_size, file_record(packet)['sha256']) == (projection['pack']['bytes'], projection['pack']['sha256'])
    git(source, 'init', '--quiet')
    git(source, 'index-pack', '--stdin', '--promisor', input=packet.read_bytes())
    (source / '.git/shallow').write_bytes((projection['commit'] + '\n').encode())
    for a in [('config', 'core.repositoryformatversion', '1'), ('config', 'extensions.partialClone', 'source-packet'), ('config', 'remote.source-packet.promisor', 'true'), ('config', 'remote.source-packet.url', 'file:///nonexistent-offline-source-packet'), ('config', 'core.autocrlf', 'false'), ('config', 'gc.auto', '0'), ('config', 'maintenance.auto', 'false'), ('sparse-checkout', 'init', '--no-cone'), ('sparse-checkout', 'set', '--no-cone', '!/*', *('/' + p for p in projection['prefixes'])), ('-c', 'submodule.recurse=false', 'checkout', '-b', 'codex/n1-minimum-turn-candidate-fr1274-5', projection['commit'])]:
        git(source, *a)
    verify_source(source, projection)

def inventory(folder):
    return {str(p.relative_to(folder)): file_record(p) for p in folder.rglob('*') if p.is_file() and '.git' not in p.relative_to(folder).parts}
lease = registry = None
monitor_stop = threading.Event()
monitor_errors = []
current_process = [None]
monitor_thread = None
try:
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    source = Path(q['source'])
    build = Path(q['build'])
    gtest = Path(q['gtest_source'])
    projection = load(c / 'projection.json')
    roles = projection['roles']
    base = Path('/home/user/timelearner-refactor')
    assert out.parent == base / 'readbacks' and source.parent == base and (build.parent == base) and (not source.exists()) and (not build.exists())
    assert shutil.disk_usage(base).free >= q['minimum_free_bytes'] + q['maximum_new_bytes']
    registry = Reservations.open_existing(base / 'resource-reservations.sqlite3')
    policy = registry.inspect()
    assert policy['reserved']['slots'] == 0 and policy['capacity']['memory_bytes'] >= 8 * 1024 ** 3
    lease = registry.reserve(q['job_id'], [dict(path=str(p), access=a) for p, a in [(c, 'read'), (source, 'write'), (build, 'write'), (out, 'write'), (gtest, 'read')]], ttl_seconds=7800, demands=dict(slots=1, memory_bytes=8 * 1024 ** 3, disk_bytes=q['maximum_new_bytes']))
    write(out / 'reservation.json', lease)

    def monitor(_=None):
        registry.heartbeat(lease['token'], ttl_seconds=7800)
        assert shutil.disk_usage(base).free >= q['minimum_free_bytes'], 'Elder_decision_disk_floor'
        assert sum((_allocated_output_bytes(p) for p in [c, source, build, out] if p.exists())) <= q['maximum_new_bytes'], 'Elder_decision_output_ceiling'

    def background():
        while not monitor_stop.wait(5):
            try:
                monitor()
            except BaseException as e:
                monitor_errors.append(str(e))
                write(out / 'resource-limit.json', dict(reason=str(e), only_owned_unit_stopped=True))
                group = current_process[0]
                if group is not None and (group / 'request.json').exists() and (not inspect(group)['all_processes_closed']):
                    stop(group)
                actual = Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2]
                assert actual.endswith('/' + q['unit'] + '.service'), 'refuse_to_stop_unbound_unit'
                subprocess.run(['systemctl', '--user', 'kill', '--kill-whom=all', '--signal=SIGTERM', q['unit'] + '.service'], check=True)
                return
    monitor_thread = threading.Thread(target=background, daemon=True)
    monitor_thread.start()
    restore_source(source, roles['root'], c / 'root.pack')
    restore_source(source / 'Libraries/Nmsdk-PulseLib', roles['pulse'], c / 'pulse.pack')
    assert git(source, 'rev-parse', 'HEAD:Libraries/Nmsdk-PulseLib').decode().strip() == roles['pulse']['commit']
    compiled_inventory = capture_training_algorithm_inventory(source)
    write(out / 'declared-algorithm-inventory.json', compiled_inventory)
    dependency_before = inventory(gtest)
    write(out / 'gtest-source-before.json', dependency_before)
    commands = [['/usr/bin/cmake', '-S', str(source / 'Tests/Integration/Algorithms'), '-B', str(build), '-G', 'Unix Makefiles', '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_CXX_COMPILER=/usr/bin/c++', '-DCMAKE_MAKE_PROGRAM=' + q['make_program'], '-DQT_MAJOR=5', '-DQt5_DIR=/usr/lib/x86_64-linux-gnu/cmake/Qt5', '-DNMSDK_GTEST_SOURCE_ROOT=' + str(gtest), '-DNMSDK_TRAINING_ALGORITHM_SOURCE_ROOT=' + str(source), '-DCMAKE_EXPORT_COMPILE_COMMANDS=ON'], ['/usr/bin/cmake', '--build', str(build), '--target', 'Test_PulseLib_TrainingAlgorithms', '--parallel', '2']]
    environment = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'GIT_NO_LAZY_FETCH': '1'}
    for label, args in zip(['configure', 'build'], commands):
        write(out / (label + '-command.json'), dict(arguments=args))
        with (out / (label + '-stdout.log')).open('xb') as stdout, (out / (label + '-stderr.log')).open('xb') as stderr:
            r = subprocess.run(args, cwd=base, env=environment, stdout=stdout, stderr=stderr, timeout=3600)
        write(out / (label + '-result.json'), dict(returncode=r.returncode))
        assert r.returncode == 0, label + '_failed'
        assert not monitor_errors
        monitor()
    executable = build / 'runtime/Test_PulseLib_TrainingAlgorithms'
    runtime = dict(schema_version=2, source_closure=dict(kind='full_production_decision_translation_units', root=roles['root']['commit'], pulse=roles['pulse']['commit'], source_projection_sha256=file_record(c / 'projection.json')['sha256'], full_native_SDK_verified=False), executable=file_record(executable), app_ini=file_record(c / 'request.json'), compiler=file_record(Path('/usr/bin/c++').resolve()), resolved_libraries=resolved_libraries(executable), loaded_process_files=None, loader_environment={}, build_flags=dict(role='production decision regression baseline; synthetic controlled observations, no Rdk/model', cmake_cache=file_record(build / 'CMakeCache.txt')))
    runtime['runtime_identity'] = runtime_content_identity(runtime)
    runtime['runtime_fingerprint'] = digest_json(runtime['runtime_identity'])
    write(out / 'runtime.json', runtime)
    ids = ['BoundedTrainingN1LocalTurn.SmallCandidateLimitDoesNotDisableNormalizationOfALateTimingReadyGeometry', 'BoundedTrainingN1LocalTurn.OneRemainingCompleteProbePairCanMeasureAnAlternativeResistance']
    assert {value.replace('.', '/', 1) for value in ids} <= set(compiled_inventory['ids'])
    for key in list(os.environ):
        if key.startswith('GTEST_'):
            os.environ.pop(key)
    current_process[0] = out / 'regression-process/contained'
    result = execute(runtime, ['--gtest_filter=' + ':'.join(ids), '--gtest_output=xml:' + str(out / 'regression.xml')], executable.parent, out / 'regression-process', 300, memory_bytes=512 * 1024 ** 2, tasks=64, cooperative_capture=True, monitor=monitor)
    write(out / 'regression-result.json', result)
    assert result['all_processes_closed'] and result['runtime_provenance'] == 'loaded_files_captured'
    xml = ET.parse(out / 'regression.xml').getroot()
    cases = xml.findall('.//testcase')
    actual = {x.attrib['classname'] + '.' + x.attrib['name'] for x in cases}
    assert actual == set(ids) and len(cases) == 2 and (int(xml.attrib.get('disabled', '0')) == 0)
    skipped = sum((len(x.findall('skipped')) for x in cases))
    failed = sum((bool(x.findall('failure')) for x in cases))
    assert skipped == 0
    if q['expected_assertion_failure']:
        assert result['returncode'] == 1 and failed == 2, 'corrected_baseline_regression_not_reproduced'
        assert all((x.findall('failure') for x in cases))
        for x in cases:
            messages = '\n'.join((v.attrib.get('message', '') for v in x.findall('failure')))
            if x.attrib['name'].startswith('SmallCandidateLimit'):
                assert 'next.parameters.length' in messages or 'resistances.insert' in messages, 'baseline_failed_for_unrelated_reason'
            else:
                assert 'measured[2].parameters.' in messages, 'baseline_pair_failed_for_unrelated_reason'
        write(out / 'baseline-regression-proof.json', dict(testsRun=2, skipped=0, failed_cases=2, old_behavior_reproduced=True, failures_are_resistance_turn_expectations=True, whole_owned_group_closed=result['all_processes_closed']))
    else:
        assert result['returncode'] == 0 and failed == 0, 'candidate_small_limit_regressions_failed'
        current_process[0] = out / 'full-process/contained'
        full = execute(runtime, ['--gtest_output=xml:' + str(out / 'full.xml')], executable.parent, out / 'full-process', 900, memory_bytes=512 * 1024 ** 2, tasks=64, cooperative_capture=True, monitor=monitor)
        write(out / 'full-result.json', full)
        assert full['all_processes_closed'] and full['returncode'] == 0 and (full['runtime_provenance'] == 'loaded_files_captured')
        full_xml = ET.parse(out / 'full.xml').getroot()
        full_cases = full_xml.findall('.//testcase')
        full_ids = {v.attrib['classname'] + '/' + v.attrib['name'] for v in full_cases}
        assert full_ids == set(compiled_inventory['ids']) and len(full_cases) == compiled_inventory['count']
        assert all((not v.findall('failure') and (not v.findall('skipped')) for v in full_cases))
        write(out / 'full-suite-proof.json', dict(testsRun=len(full_cases), skipped=0, failures=0, errors=0, compiled_inventory_matches_declaration=True, all_test_ids=sorted(full_ids), native_storage_scheduler_or_scientific_admission=False))
    verify_source(source, roles['root'])
    verify_source(source / 'Libraries/Nmsdk-PulseLib', roles['pulse'])
    assert inventory(gtest) == dependency_before
    write(out / 'terminal.json', dict(execution='completed', validity='valid', scope='decision code only; not native storage/scheduler or science model', regression_reproduced=q['expected_assertion_failure'], test_assertions_passed=not q['expected_assertion_failure'], testsRun=2, skipped=skipped, failed_test_cases=failed, actual_test_ids=sorted(actual), production_sources_compiled_without_function_extraction=True, source_root_commit=roles['root']['commit'], source_pulse_commit=roles['pulse']['commit'], scientific_verdict=None))
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc(), monitor_errors=monitor_errors, scientific_verdict=None))
    raise
finally:
    monitor_stop.set()
    if monitor_thread is not None:
        monitor_thread.join(timeout=10)
    group = current_process[0]
    if lease is not None and (group is None or not (group / 'request.json').exists() or inspect(group)['all_processes_closed']):
        registry.release(lease['token'], note='Source receiver, actual decision build and baseline regression processes closed; no model or training verdict inferred')
