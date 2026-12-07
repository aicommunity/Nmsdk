from pathlib import Path
import os, sys, json, hashlib, subprocess, traceback, shutil, threading, time
sys.dont_write_bytecode = True
C = Path(__file__).resolve().parent
q = json.loads((C/'request.json').read_bytes())
B, A, D, AR = (Path(q[k]) for k in ('base', 'actor', 'data', 'archive'))
O = B/'readbacks'/q['job_id']
W = D/'workspaces/interrupted-source-readers'/q['job_id']
assert not O.exists() and not W.exists()
O.mkdir(); W.mkdir(parents=True)
log = (O/'worker.log').open('x', encoding='utf8', buffering=1)
sys.stdout = sys.stderr = log
sys.path.insert(0, str(A))
from Scripts.StructTrain.TimeLearner.external_archive import resolve, materialize, store_data2
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
p = d = lease = disk_lease = thread = None
stop = threading.Event(); errors = []; started = time.monotonic()
def req(v, reason):
    if not v: raise ValueError(reason)
def write(name, value):
    return write_json_record(O/name, value, output_root=O)
def guard():
    req(not errors and time.monotonic()-started < 5400 and not (C/'cancel.request').exists(), 'reader_cancel_wall_or_monitor')
    req(shutil.disk_usage(B).free >= 32*1024**3 and _allocated_output_bytes(O) <= 64*1024**2, 'reader_local_floor_or_bound')
    req(shutil.disk_usage(D).free >= 32*1024**3 and _allocated_output_bytes(W) <= 4*1024**3, 'reader_shared_floor_or_bound')
    if lease: p.heartbeat(lease['token'], ttl_seconds=1200)
    if disk_lease: d.heartbeat(disk_lease['token'], ttl_seconds=1200)
try:
    req(file_record(C/'worker.py')['sha256'] == q['worker_sha256'], 'reader_worker_changed')
    before = _source_snapshot(A, q['actor_commit'])
    p = Reservations.open_existing(B/'resource-reservations.sqlite3')
    d = Reservations.open_existing(q['data_registry'])
    lease = p.reserve(q['job_id'], [dict(path=str(v), access=a) for v,a in ((A,'read'),(C,'read'),(AR,'read'),(O,'write'))], ttl_seconds=1200, demands=dict(slots=1, memory_bytes=1024**3, disk_bytes=64*1024**2))
    disk_lease = d.reserve(q['job_id'], [dict(path=str(v), access='write') for v in (W,D/'archive')], ttl_seconds=1200, demands=dict(disk_bytes=4*1024**3))
    write('reservations.json', dict(main=lease, data2=disk_lease))
    write('owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), unit=q['unit']))
    def watch():
        while not stop.wait(10):
            try: guard()
            except BaseException as e:
                errors.append(repr(e)); import _thread; _thread.interrupt_main(); return
    thread = threading.Thread(target=watch, daemon=True); thread.start(); guard()
    cat = json.loads(resolve(q['catalogue'], AR, data_root=D).read_bytes())
    req(cat['kind'] == 'timelearner_interrupted_ClassicNsFast3_complete_available_primary' and cat['members'] == 1619 and cat['expanded_bytes'] == 2757406186, 'reader_catalogue_scope')
    req(cat['original_Native_execution'] == 'timeout' and cat['original_Native_runtime_provenance'] == 'incomplete_loaded_files' and not cat['full_final_training_history_audit_complete'], 'reader_original_failure_changed')
    source = W/'primary'; source.mkdir()
    for name in ('bundle.json','primary.tar.xz'):
        materialize(cat['objects'][name], source/name, AR, data_root=D); guard()
    restored = W/'restored'
    restoration = restore_native_bundle(source/'bundle.json', restored); guard()
    req(len(json.loads((source/'bundle.json').read_bytes())['members']) == 1619, 'reader_member_count')
    original = restored/'source-model-and-traces'
    verified = {}
    for name, record in cat['source_records'].items():
        actual = file_record(original/name)
        req(actual['sha256'] == record['sha256'] and actual['size'] == record['size'], 'reader_original_record:'+name)
        verified[name] = actual
    data = json.loads((original/'train/native/train_physical_model_data.json').read_bytes())
    audit = audit_physical_model_data(data)
    req(audit['model_revision'] == cat['source_model_revision'] and data['capture_record']['observed_probes'] == 434 and data['capture_record']['training_outcome'] == 'budget_exhausted', 'reader_physical_identity_or_boundary')
    closure = json.loads((restored/'producer/original-closure.json').read_bytes())
    req(closure['all_source_groups_closed'] and len(closure['groups']) == 7 and all(x['state']['all_processes_closed'] for x in closure['groups']), 'reader_original_host_closure_witness')
    gitdir = O/'Git-verifier'; gitdir.mkdir()
    subprocess.run(['git','init','-q',str(gitdir)], check=True, capture_output=True)
    bundle = restored/'Git-controls/original-controls.bundle'
    v = subprocess.run(['git','-C',str(gitdir),'bundle','verify',str(bundle)], capture_output=True, timeout=60)
    req(v.returncode == 0, 'reader_original_Git_bundle:'+v.stderr.decode(errors='replace'))
    req(_source_snapshot(A,q['actor_commit']) == before, 'reader_actor_changed'); guard()
    receipt = dict(kind='timelearner_interrupted_ClassicNsFast3_independent_primary_reader', schema_version=1, execution='completed', catalogue=q['catalogue'], restoration=restoration, members=1619, expanded_bytes=cat['expanded_bytes'], source_records_verified=verified, model_revision=audit['model_revision'], observed_probes=434, source_training_outcome='budget_exhausted', original_Native_execution='timeout', original_Native_runtime_provenance='incomplete_loaded_files', original_host_closure_witness_checked=True, original_host_live_inspect_attempted=False, full_training_history_audit_complete=False, original_paths_required=False, training_certificate_created=False, new_Native_calls=0, new_Train=False, scientific_verdict=None)
    write('receipt.json', receipt)
    ref = store_data2(O/'receipt.json', D); resolve(ref, data_root=D)
    write('terminal.json', dict(execution='completed', validity='independent_all1619_interrupted_source_bytes_and_DATA_identity', receipt=ref, original_failure_preserved=True, new_Native_calls=0, new_Train=False, scientific_verdict=None))
except BaseException as e:
    write('failure.json', dict(reason=repr(e), traceback=traceback.format_exc(), no_automatic_retry=True)); raise
finally:
    stop.set()
    if thread: thread.join(timeout=12)
    if disk_lease: d.release(disk_lease['token'], note='Independent all-available source restoration ended; no training/runtime certificate created.')
    if lease: p.release(lease['token'], note='Independent reader, no Native or Train calls.')
