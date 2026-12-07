from pathlib import Path
import os, sys, json, shutil, hashlib, traceback, unittest, time
sys.dont_write_bytecode = True
C = Path(__file__).resolve().parent
q = json.loads((C/'request.json').read_bytes())
B, A = Path(q['worker_root']), Path(q['actor'])
O = B/'readbacks'/q['job_id']
assert not O.exists()
O.mkdir()
log = (O/'reader.log').open('x', encoding='utf8', buffering=1)
sys.stdout = sys.stderr = log
sys.path.insert(0, str(A))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
pool = lease = None

def require(value, reason):
    if not value:
        raise ValueError(reason)

def write(name, value):
    return write_json_record(O/name, value, output_root=O)

try:
    require(file_record(C/'worker.py')['sha256'] == q['worker_sha256'], 'H1_reader_worker_changed')
    before = _source_snapshot(A, q['actor_commit'])
    for name, expected in q['source_sha256'].items():
        require(file_record(A/'Scripts/StructTrain/TimeLearner'/name)['sha256'] == expected,
                'H1_reader_source_changed:'+name)
    write('owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(') ', 1)[1].split()[19],
                             boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), unit=q['unit']))
    archive, data2 = Path(q['archive_root']), Path(q['data2_root'])
    pool = Reservations.open_existing(B/'resource-reservations.sqlite3')
    lease = pool.reserve(q['job_id'], [dict(path=str(p), access=a) for p, a in
        ((C, 'read'), (A, 'read'), (archive, 'read'), (data2, 'read'), (O, 'write'))],
        ttl_seconds=1200, demands=dict(slots=1, memory_bytes=1024**3, disk_bytes=1024**3))
    write('reservation.json', lease)

    def guard():
        require(not (C/'cancel.request').exists(), 'H1_reader_cancelled')
        require(shutil.disk_usage(O).free >= 24*1024**3, 'H1_reader_home_floor')
        require(_allocated_output_bytes(O) <= 512*1024**2, 'H1_reader_output_bound')
        pool.heartbeat(lease['token'], ttl_seconds=1200)

    guard()
    catalogue_path = resolve(q['catalogue_object'], archive, data_root=data2)
    catalogue = json.loads(catalogue_path.read_bytes())
    require(catalogue['objects'] == q['objects'] and catalogue['members'] == q['expected_members'] and
            catalogue['expanded_bytes'] == q['expected_expanded_bytes'], 'H1_actual_catalogue_differs')
    for name, reference in q['objects'].items():
        source = resolve(reference, archive, data_root=data2)
        shutil.copyfile(source, O/name)
        record = file_record(O/name)
        require(record['sha256'] == reference['sha256'] and record['size'] == reference['bytes'],
                'H1_local_object_copy_differs:'+name)
    restoration = restore_native_bundle(O/'bundle.json', O/'restored',
                                        compatibility='retain-regular-glog-aliases-v1')
    write('restoration.json', restoration)
    guard()
    native = O/'restored'/q['native_relative']
    junit = audit_junit(native/'native.xml', q['expected_test_ids'], full_names=True)
    require(junit['expected'] == junit['observed'] == 12 and junit['assertion_status'] == 'passed',
            'H1_restored_junit_not_exact12_passed')
    original_process = json.loads((native/'process/result.json').read_bytes())
    require(original_process['kind'] == 'timelearner_process_result' and original_process['schema_version'] == 2 and
            original_process['execution'] == 'completed' and original_process['returncode'] == 0 and
            original_process['ownership_scope'] == 'bound_cgroup' and original_process['all_processes_closed'] and
            original_process['mapping_error'] is None and original_process['runtime_provenance'] == 'loaded_files_captured', 'H1_retained_native_result_incomplete')
    os.environ['TIMELEARNER_INHIBITION_OWNERSHIP_NATIVE'] = str(native/'native')
    suite = unittest.defaultTestLoader.loadTestsFromName(
        'Scripts.StructTrain.TimeLearner.tests.test_native_inhibition_ownership')
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    reader = dict(testsRun=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
    require(result.wasSuccessful() and reader == dict(testsRun=4, failures=0, errors=0, skipped=0),
            'H1_restored_actual_corpus_reader_failed')
    actual = {}
    for p in (native/'native').glob('*actual_resistances.json'):
        value = json.loads(p.read_bytes())
        require(value['tip_before'] == 86e6 and value['tip_after'] == 43e6 and
                value['segei_before'] == 43e6 and value['segei_after'] == 21.5e6,
                'H1_actual_input_or_SegEI_differs:'+p.name)
        expected_next = 43e6 if p.name.startswith('Classic_') else 21.5e6 if '_20000000_1_' in p.name else 86e6 if '_Branch_0_3_' in p.name else 20e6
        require(value['nextseg_after'] == expected_next, 'H1_actual_NextSeg_differs:'+p.name)
        actual[p.name] = dict(record=file_record(p), values=value)
    require(len(actual) == 6, 'H1_actual_resistance_case_count')
    guard()
    require(_source_snapshot(A, q['actor_commit']) == before, 'H1_reader_actor_mutated')
    write('terminal.json', dict(execution='completed', validity='valid', archive_members_verified=q['expected_members'],
          expanded_bytes=q['expected_expanded_bytes'], junit=junit, reader=reader, actual_resistances=actual,
          source_actor_commit=q['actor_commit'], source_sha256=q['source_sha256'], catalogue=q['catalogue_object'],
          new_Native_calls=0, auxiliary_reader_loaded_map='unknown; no new model/runtime claim',
          original_native_group_closure='retained original M40 Linux evidence; independent reader does not recreate its kernel execution',
          scientific_verdict=None))
except BaseException as error:
    write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(), new_Native_calls=0,
                              no_automatic_Native_retry=True))
    raise
finally:
    if lease is not None:
        pool.release(lease['token'], note='H1 immutable primary independent reader ended; no scientific Train')
