from pathlib import Path
import os, sys, json, hashlib, subprocess, shutil, traceback, time, threading, unittest
sys.dont_write_bytecode = True
C = Path(__file__).resolve().parent
q = json.loads((C/'request.json').read_bytes())
B, S, H = map(Path, (q['registry_root'], q['source_root'], q['home_root']))
O, N = B/'readbacks'/q['job_id'], H/'native-checks'/q['job_id']
assert not O.exists() and not N.exists()
O.mkdir(); N.mkdir(parents=True)
log = (N/'controller.log').open('x', encoding='utf8', buffering=1)
sys.stdout = sys.stderr = log
sys.path.insert(0, str(S))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate, supported_specification
from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
pool = disk = lease = dl = None
done = threading.Event(); errors = []; watcher = None

def require(value, reason):
    if not value:
        raise ValueError(reason)

def write(name, value):
    return write_json_record(O/name, value, output_root=O)

try:
    require(file_record(C/'worker.py')['sha256'] == q['worker_sha256'], 'H1_Linux_native_worker_changed')
    source_build = Path(q['build_output'])
    terminal = json.loads((source_build/'terminal.json').read_bytes())
    require(terminal['execution'] == 'completed' and terminal['validity'] == 'isolated_declared_SDK_built',
            'H1_Linux_SDK_not_built')
    state = subprocess.check_output(['systemctl', '--user', 'show', q['build_unit'],
                                    '-p', 'MainPID', '-p', 'ControlGroup', '-p', 'InvocationID'], text=True)
    require('MainPID=0\n' in state, 'H1_Linux_build_controller_still_live')
    manifest_path = Path(q['runtime_manifest'])
    require(file_record(manifest_path) == terminal['manifests']['Test_PulseLib_StorageComponents'],
            'H1_Linux_built_manifest_changed')
    closure = source_closure(S)
    require(closure == terminal['source_closure'], 'H1_Linux_compiled_sources_changed')
    before = _source_snapshot(S, q['source_commit'])
    require(shutil.disk_usage(N).free >= 33*1024**3, 'H1_Linux_native_home_admission')
    write('owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(') ', 1)[1].split()[19],
                             boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), unit=q['unit']))
    write('build-before-native.json', dict(build_terminal=file_record(source_build/'terminal.json'), state=state,
          source_closure=closure, runtime_manifest=file_record(manifest_path)))
    pool = Reservations.open_existing(B/'resource-reservations.sqlite3')
    disk = Reservations.open_existing(B/'resource-reservations-cadence-os.sqlite3')
    lease = pool.reserve(q['job_id'], [dict(path=str(p), access=a) for p, a in
        ((C, 'read'), (S, 'read'), (Path(q['runtime_root']), 'read'), (source_build, 'read'), (O, 'write'))],
        ttl_seconds=1200, demands=dict(slots=1, memory_bytes=3*1024**3, disk_bytes=4*1024**2))
    dl = disk.reserve(q['job_id'], [dict(path=str(N), access='write')], ttl_seconds=1200,
                      demands=dict(disk_bytes=1024**3))
    write('reservations.json', dict(main=lease, home=dl))

    def guard():
        require(not (C/'cancel.request').exists(), 'H1_Linux_native_cancelled')
        require(shutil.disk_usage(N).free >= 32*1024**3, 'H1_Linux_native_home_floor')
        require(shutil.disk_usage(B).free >= 8*1024**3, 'H1_Linux_native_data_floor')
        require(_allocated_output_bytes(N) <= 1024**3, 'H1_Linux_native_output_bound')
        pool.heartbeat(lease['token'], ttl_seconds=1200)
        disk.heartbeat(dl['token'], ttl_seconds=1200)

    def watch():
        while not done.wait(10):
            try:
                guard()
            except BaseException as error:
                errors.append(repr(error))
                cancel = N/'gate/process/cancel.request'
                if cancel.parent.is_dir() and not cancel.exists():
                    cancel.write_text('H1 owned resource monitor: '+repr(error)+'\n', 'utf8')

    guard(); watcher = threading.Thread(target=watch, daemon=True); watcher.start()
    spec = dict(kind='timelearner_native_test_gate', schema_version=6, runtime_manifest=str(manifest_path),
        source_root=str(S), expected_test_ids=q['expected_test_ids'], maximum_wall_seconds=1800,
        asan_options='', cooperative_runtime_capture=True,
        process_limits=dict(memory_bytes=2*1024**3, tasks=64), data_inputs=[],
        artifact_directories={key:'artifact-'+str(i) for i, key in enumerate(sorted(ARTIFACT_ENVIRONMENT))})
    require(supported_specification(spec), 'H1_Linux_gate_declaration_invalid')
    write_json_record(N/'gate.json', spec, output_root=N)
    result = run_native_gate(N/'gate.json', N/'gate')
    write('native-result.json', result)
    require(not errors, 'H1_Linux_resource_monitor_errors:'+repr(errors))
    require(result['execution'] == 'completed' and result['validity'] == 'valid' and
            result['assertion_status'] == 'passed' and result['inventory']['expected'] ==
            result['inventory']['observed'] == 12, 'H1_Linux_native12_not_passed')
    os.environ['TIMELEARNER_INHIBITION_OWNERSHIP_NATIVE'] = str(N/'gate/native')
    suite = unittest.defaultTestLoader.loadTestsFromName(
        'Scripts.StructTrain.TimeLearner.tests.test_native_inhibition_ownership')
    checked = unittest.TextTestRunner(verbosity=2).run(suite)
    reader = dict(testsRun=checked.testsRun, errors=len(checked.errors), failures=len(checked.failures),
                  skipped=len(checked.skipped))
    require(checked.wasSuccessful() and reader == dict(testsRun=4, errors=0, failures=0, skipped=0),
            'H1_Linux_actual_corpus_reader_not_passed')
    guard()
    require(_source_snapshot(S, q['source_commit']) == before and source_closure(S) == closure,
            'H1_Linux_sources_changed')
    write('terminal.json', dict(execution='completed', validity='valid', native_tests=12, reader=reader,
          native_output=str(N), native_result=file_record(N/'gate/result.json'),
          process_result=file_record(N/'gate/process/result.json'), junit=file_record(N/'gate/native.xml'),
          source_closure=closure, primary_publication='pending', scientific_Train_added=False,
          scientific_verdict=None))
except BaseException as error:
    write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(), no_automatic_Native_retry=True,
                              scientific_Train_added=False))
    raise
finally:
    done.set()
    if watcher is not None:
        watcher.join(timeout=15)
    if dl is not None:
        disk.release(dl['token'], note='H1 finite Linux native12 reader4 ended; native group closure recorded separately')
    if lease is not None:
        pool.release(lease['token'], note='H1 finite Linux native12 reader4 ended; no scientific Train added')
