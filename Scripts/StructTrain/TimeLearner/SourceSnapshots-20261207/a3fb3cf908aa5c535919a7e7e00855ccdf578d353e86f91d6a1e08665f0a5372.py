from pathlib import Path
import sys, os, json, subprocess, shutil, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
q = json.loads((c / 'request.json').read_bytes())
source = Path(q['source'])
sys.path.insert(0, str(source))
out = Path(q['output'])
out.mkdir()
log = (out / 'worker.log').open('x', buffering=1)
sys.stdout = log
sys.stderr = log
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record, loaded_process_files
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest, audit_execution, run_job
from Scripts.StructTrain.TimeLearner.prepared_physical_study import declare
from Scripts.StructTrain.TimeLearner.native_process_policy import validate_policy
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.native_evidence import equal

def load(p):
    return json.loads(p.read_bytes())

def write(p, v):
    p.write_bytes((json.dumps(v, indent=2, allow_nan=False) + '\n').encode())

def capture(label):
    records = loaded_process_files(os.getpid(), Path(sys.executable))
    folder = out / 'actual-reader-loaded-bytes'
    folder.mkdir(exist_ok=True)
    for r in records:
        assert file_record(Path(r['path'])) == r
        p = folder / r['sha256']
        if not p.exists():
            shutil.copyfile(r['path'], p)
        a = file_record(p)
        assert (a['size'], a['sha256']) == (r['size'], r['sha256'])
    write(out / (label + '-loaded-files.json'), records)
registry = lease = None
import threading, time
from Scripts.StructTrain.TimeLearner.contained_process import stop
guard_done = threading.Event()
guard_failed = threading.Event()
watcher = None

def disk_guard():
    try:
        while not guard_done.is_set():
            used = sum((f.stat().st_size for f in out.rglob('*') if f.is_file()))
            nasfree = shutil.disk_usage(out).free
            localfree = shutil.disk_usage('/home/user/timelearner-refactor').free
            write(out / 'disk-latest.json', dict(output_bytes=used, output_filesystem_free_bytes=nasfree, local_free_bytes=localfree, monotonic=time.monotonic()))
            if used > q['maximum_output_bytes'] or nasfree < q['minimum_free_bytes'] + 1024 ** 3 or localfree < q['minimum_local_free_bytes'] + 256 * 1024 ** 2:
                raise RuntimeError('disk_or_output_limit')
            guard_done.wait(15)
    except BaseException as e:
        guard_failed.set()
        write(out / 'disk-failure.json', dict(error=str(e), traceback=traceback.format_exc()))
        owner = load(out / 'owner.json')
        for case in q['cases']:
            group = out / case['id'] / 'run/process/contained'
            if (group / 'owned-unit.json').is_file():
                request = load(group / 'request.json')
                assert request['controller'] == {k: owner[k] for k in ['pid', 'start_ticks']} and request['runtime_fingerprint'] == load(Path(q['runtime']['path']))['runtime_fingerprint']
                if not inspect(group)['all_processes_closed']:
                    stop(group)
try:
    cleanup = load(Path(q['verified_cache_cleanup']))
    assert cleanup['validity'] == 'valid' and cleanup['verified_members'] == 1408 and cleanup['deleted_only_restorable_cache']
    assert shutil.disk_usage('/home/user/timelearner-refactor').free >= q['minimum_free_bytes'] + q['maximum_output_bytes']
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    before = _source_snapshot(source, q['source_commit'])
    write(out / 'source-before.json', before)
    capture('before')
    base = Path('/home/user/timelearner-refactor')
    original = base / 'readbacks/classic-count8-second-pulse-fr538/control/run'
    data = base / 'readbacks/classic-count8-second-pulse-fr538/restored/threshold/native/model.json'
    model = load(data)
    job = load(original / 'native/job.json')
    runtime_path = Path(q['runtime']['path'])
    assert file_record(runtime_path) == q['runtime']
    runtime = load(runtime_path)
    assert audit_run_manifest(original / 'run-manifest.json')['run_evidence_consistent']
    audit = audit_execution('physical-model-evaluate', original / 'native', job, (model,))
    assert audit['frozen_model_verified'] and model['model_revision'] == q['model_revision']
    assert all((audit['metrics']['pooled_counts'][k] == v for k, v in dict(TP=1, FP=1, FN=0, TN=6).items())) and audit['metrics']['effective_threshold'] == q['threshold']
    write(out / 'source-audit.json', audit)
    frozen = {str(p): file_record(p) for p in [runtime_path, data, original / 'run-manifest.json', original / 'native/job.json', original / 'native/execution.json', *[original / 'native' / ('trial-' + str(i) + '.json') for i in range(8)]]}
    write(out / 'source-file-records.json', frozen)
    registry = Reservations.open_existing(base / 'resource-reservations.sqlite3')
    lease = registry.reserve('classic-all-order-remainder-fr677', [dict(path=str(p), access=a) for p, a in [(source, 'read'), (Path(q['sdk']), 'read'), (c, 'read'), (original, 'read'), (data.parent, 'read'), (Path(runtime['executable']['path']).parent, 'read'), (out, 'write')]], ttl_seconds=124000, demands=dict(slots=1, memory_bytes=24 * 1024 ** 3, disk_bytes=3 * 1024 ** 3))
    write(out / 'reservation.json', lease)
    original = Path(q['original_output'])
    oldowner = load(original / 'owner.json')
    try:
        oldstat = Path('/proc', str(oldowner['pid']), 'stat').read_text().rsplit(')', 1)[1].split()
        assert oldstat[19] != str(oldowner['start_ticks']) or oldstat[0] in ('Z', 'X')
    except FileNotFoundError:
        pass
    assert (original / 'failure.json').is_file() and (not (original / 'terminal.json').exists())
    assert before == load(original / 'source-before.json') and frozen == load(original / 'source-file-records.json')
    assert sum(((original / z['id'] / 'terminal.json').is_file() for z in q['cases'])) == 9
    write(out / 'predecessor-binding.json', dict(original_failure=file_record(original / 'failure.json'), reused_observations=72, new_observations=56, scientific_jobs_predeclared_unchanged=True, new_Train=False, new_calibration=False))
    for case in q['cases']:
        directory = out / case['id']
        directory.mkdir()
        declared, design, identity = declare(job, q['job_id'] + '-' + case['id'], case['study'], runtime, threshold=q['threshold'], memory_bytes=8 * 1024 ** 3, wall_seconds=7200)
        write(directory / 'job.json', declared)
        write(directory / 'design.json', design)
        write(directory / 'condition.json', identity)
    write(out / 'all-cases-predeclared.json', dict(cases=q['cases'], no_Train=True, no_calibration=True, source_model_revision=model['model_revision'], source_threshold=q['threshold'], expected_observations=128))
    rows = []
    watcher = threading.Thread(target=disk_guard, daemon=True)
    watcher.start()
    for case in q['cases']:
        assert not guard_failed.is_set()
        old_directory = original / case['id']
        directory = out / case['id']
        for name in ['job.json', 'design.json', 'condition.json']:
            assert load(directory / name) == load(old_directory / name)
        if (old_directory / 'terminal.json').is_file():
            assert inspect(old_directory / 'run/process/contained')['all_processes_closed']
            assert audit_run_manifest(old_directory / 'run/run-manifest.json')['run_evidence_consistent']
            previous = load(old_directory / 'terminal.json')
            previous_audit = audit_execution('physical-model-evaluate', old_directory / 'run/native', load(old_directory / 'job.json'), (model,))
            assert previous_audit['frozen_model_verified'] and previous_audit['metrics']['pooled_counts'] == previous['counts'] and (previous['observations'] == 8)
            write(directory / 'reused-complete-case.json', dict(source_directory=str(old_directory), original_terminal=file_record(old_directory / 'terminal.json'), fresh_audit_valid=True, rerun=False))
            rows.append(previous)
            continue
        assert not (old_directory / 'run').exists()
        directory = out / case['id']
        declared = load(directory / 'job.json')
        rebuilt, design, identity = declare(job, q['job_id'] + '-' + case['id'], case['study'], runtime, threshold=q['threshold'], memory_bytes=8 * 1024 ** 3, wall_seconds=7200)
        assert rebuilt == declared and design == load(directory / 'design.json') and (identity == load(directory / 'condition.json'))
        assert shutil.disk_usage(out).free >= q['minimum_free_bytes'] + max(0, q['maximum_output_bytes'] - sum((p.stat().st_size for p in out.rglob('*') if p.is_file())))
        used = sum((p.stat().st_size for p in out.rglob('*') if p.is_file()))
        assert used + 256 * 1024 ** 2 <= 3 * 1024 ** 3
        assert {p: file_record(Path(p)) for p in frozen} == frozen
        policy = validate_policy(dict(kind='timelearner_native_process_policy', schema_version=1, backend='bound_cgroup', memory_bytes=8 * 1024 ** 3, tasks=64, cooperative_capture=True))
        run = run_job('physical-model-evaluate', directory / 'job.json', data, runtime_path, directory / 'run', 7200, process_policy=policy, job_source_transport=TRANSPORT)
        assert run['execution'] == 'completed' and run['validity'] == 'valid' and run['analysis']['frozen_model_verified']
        metrics = run['analysis']['metrics']
        assert metrics['validity'] == 'valid' and metrics['data_only'] and (metrics['model_revision'] == q['model_revision']) and (metrics['effective_threshold'] == q['threshold']) and (len(metrics['trials']) == 8)
        _, observations = load_physical_model_data_evaluation(directory / 'run/native/evaluation.json')
        by_id = {o['trial_id']: o for o in observations}
        ordered = [by_id[t['trial_id']] for t in declared['trials']]
        assert len(ordered) == len(by_id) == 8
        last = ordered[-1]
        quiet = last['end'] - last['stimulus_times'][-1]
        assert quiet > 2 or equal(quiet, 2)
        assert inspect(directory / 'run/process/contained')['all_processes_closed']
        loaded = load(directory / 'run/process/loaded-files.json')
        folder = out / 'actual-native-loaded-bytes'
        folder.mkdir(exist_ok=True)
        for r in loaded:
            assert file_record(Path(r['path'])) == r
            p = folder / r['sha256']
            if not p.exists():
                shutil.copyfile(r['path'], p)
            a = file_record(p)
            assert (a['size'], a['sha256']) == (r['size'], r['sha256'])
        timing = [dict(trial_id=o['trial_id'], sample_id=o['sample_id'], reset_policy=o['reset_policy'], stimulus_times=o['stimulus_times'], spike_times=o['spike_times']) for o in ordered]
        row = dict(case=case['id'], execution='completed', validity='valid', design=design, counts=metrics['pooled_counts'], actual_timing_and_events=timing, final_quiet_tail_seconds=quiet, frozen_model_verified=True, observations=8, loaded_files=len(loaded), condition_fingerprint=identity['condition_fingerprint'], new_Train=False, new_calibration=False, scientific_verdict=None)
        write(directory / 'terminal.json', row)
        rows.append(row)
    assert not guard_failed.is_set()
    after = _source_snapshot(source, q['source_commit'])
    assert before == after
    write(out / 'source-after.json', after)
    capture('after')
    assert {p: file_record(Path(p)) for p in frozen} == frozen
    write(out / 'terminal.json', dict(execution='completed', validity='valid', rows=rows, observations=128, source_model_revision=q['model_revision'], fixed_threshold=q['threshold'], new_Train=False, new_calibration=False, new_patterns=False, full_primary_archival_pending=True, all_temporal_figures_pending=True, scientific_verdict=None))
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc(), scientific_verdict=None))
    raise
finally:
    guard_done.set()
    if watcher is not None:
        watcher.join(20)
    if lease is not None and all((not (out / case['id'] / 'run/process/contained/request.json').exists() or inspect(out / case['id'] / 'run/process/contained')['all_processes_closed'] for case in q['cases'])):
        registry.release(lease['token'], note='Declared frozen cadence/reset cases closed; no learning authority created')
