from pathlib import Path
import json, os, shutil, subprocess, sys, threading, time, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
q = json.loads((c / 'request.json').read_bytes())
out = Path(q['output'])
out.mkdir()
log = (out / 'worker.log').open('x', buffering=1)
sys.stdout = log
sys.stderr = log
sys.path.insert(0, q['source'])

def dependency_live(z):
    try:
        s = Path('/proc', str(z['pid']), 'stat').read_text().rsplit(')', 1)[1].split()
        return s[19] == str(z['start_ticks']) and s[0] not in ('Z', 'X') and (Path('/proc/sys/kernel/random/boot_id').read_text().strip() == z['boot_id'])
    except FileNotFoundError:
        return False
try:
    (out / 'owner-wait.json').write_bytes((json.dumps(dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip())) + '\n').encode())
    started = time.monotonic()
    dependency = Path(q['export_native_output'])
    while True:
        if (dependency / 'exception.json').exists() or (Path(q['export_parent']) / 'failure.json').exists():
            raise RuntimeError('required Branch physical export failed; no new native replay started')
        closed = not dependency_live(q['export_owner'])
        if closed:
            assert (dependency / 'terminal.json').is_file(), 'Branch physical exporter closed without positive terminal'
            terminal = json.loads((dependency / 'terminal.json').read_bytes())
            process = json.loads((dependency / 'process-result.json').read_bytes())
            assert terminal['native_process_completed'] and terminal['physical_roundtrip_verified'] and (process['execution'] == 'completed') and process['all_processes_closed'] and (process['runtime_provenance'] == 'loaded_files_captured')
            from Scripts.StructTrain.TimeLearner.contained_process import inspect
            assert inspect(dependency / 'process/contained')['all_processes_closed']
            (out / 'dependency-closed.json').write_bytes((json.dumps(dict(required_export=str(dependency), original_owner=q['export_owner'], original_owner_kernel_missing=True, whole_native_group_closed=True, native_roundtrip_verified=True)) + '\n').encode())
            break
        assert time.monotonic() - started < 7200, 'Branch physical export dependency wait expired'
        time.sleep(15)
except BaseException as e:
    (out / 'failure.json').write_bytes((json.dumps(dict(error=str(e), traceback=traceback.format_exc(), scientific_verdict=None)) + '\n').encode())
    raise
from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job, validate_job, audit_run_manifest, _artifact_records
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect, stop
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT

def load(p):
    return json.loads(p.read_bytes())

def write(p, v):
    with p.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(v, f, indent=2, allow_nan=False)
        f.write('\n')

def git(*a):
    return subprocess.check_output(['git', '-C', str(c), *a], stderr=subprocess.STDOUT).decode().strip()
lease = registry = None
thread = None
finished = threading.Event()
guard_errors = []
native_out = Path(q['native_output'])
contained = native_out / 'process/contained'
try:
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    source = Path(q['source'])
    head = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD']).decode().strip()
    assert head == q['source_commit']
    before = _source_snapshot(source, head)
    write(out / 'source-before.json', before)
    assert not native_out.exists()
    inputs = Path(q['inputs'])
    assert not inputs.exists()
    inputs.mkdir()
    oldc = Path(q['original_controls'])
    olds = load(oldc / 'specification.json')
    old = Path(olds['output']) / 'native'
    audit = Path(q['accepted_audit'])
    assert file_record(audit)['sha256'] == q['accepted_audit_sha256']
    audited = load(audit)
    metrics = audited['native_evidence']['metrics']
    assert audited['complete_source_history_audited'] and audited['all_input_bytes_unchanged'] and audited['native_evidence']['frozen_model_verified'] and (metrics['validity'] == 'valid') and (len(metrics['trials']) == 8)
    assert Path(audited['output']).resolve() == old.parent.resolve()
    export_c = Path(q['export_controls'])
    export_s = load(export_c / 'specification.json')
    export_out = Path(export_s['output'])
    terminal = load(export_out / 'terminal.json')
    process = load(export_out / 'process-result.json')
    assert terminal['native_process_completed'] and terminal['physical_roundtrip_verified'] and (process['execution'] == 'completed') and process['all_processes_closed'] and (process['runtime_provenance'] == 'loaded_files_captured')
    modelpath = export_out / 'native/model.json'
    model_before = file_record(modelpath)
    _artifact_records(export_out / 'native', load(export_out / 'native' / 'execution.json'))
    model = load(modelpath)
    assert model['model_revision'] == terminal['model_revision'] == metrics['model_revision'] == q['model_revision']
    assert model['sha256'] == terminal['model_sha256']
    original_execution = load(old / 'execution.json')
    assert original_execution['sha256'] == sha({k: v for k, v in original_execution.items() if k != 'sha256'})
    _artifact_records(old, original_execution)
    assert model['source_boundary']['sha256'] == original_execution['model_sha256']
    old_request = Path(olds['inputs']) / 'native-job-source.json'
    r = file_record(old_request)
    assert dict(bytes=r['size'], sha256=r['sha256']) == olds['input_inventory']['native-job-source.json']
    envelope = load(old_request)
    assert envelope['sha256'] == sha({k: v for k, v in envelope.items() if k != 'sha256'}) and envelope['job']['sha256'] == original_execution['job_sha256'] == audited['resolved_job_sha256']
    original = envelope['job']
    job = {k: v for k, v in original.items() if k not in ('sha256', 'source_stopped', 'conversion_spec', 'diagnostic_threshold')}
    job.update(kind='timelearner_native_physical_model_evaluation_job', schema_version=1, source_model_data=model, run_id=q['run_id'], trials=[dict(t, run_id=q['run_id'], trial_id=q['run_id'] + '/trial-' + str(i)) for i, t in enumerate(original['trials'])])
    job['sha256'] = sha(job)
    validate_job('physical-model-evaluate', job, (model,))
    assert [{k: v for k, v in t.items() if k not in ('run_id', 'trial_id')} for t in original['trials']] == [{k: v for k, v in t.items() if k not in ('run_id', 'trial_id')} for t in job['trials']]
    assert job['criterion'] == original['criterion'] and job['coverage_policy'] == original['coverage_policy']
    runtime = load(export_c / 'runtime.json')
    assert Path(export_s['sdk_source']) == Path(olds['sdk_source']) and source_closure(Path(export_s['sdk_source'])) == runtime['source_closure']
    shutil.copyfile(modelpath, inputs / 'model.json')
    assert file_record(inputs / 'model.json')['sha256'] == model_before['sha256']
    write(inputs / 'job.json', job)
    write(c / 'resolved-job-binding.json', dict(job_sha256=job['sha256'], model_revision=q['model_revision'], model_file=model_before, source_audit=file_record(audit), source_request=r, original_runtime_fingerprint=runtime['runtime_fingerprint'], original_protocol='historical_same_matrix', new_Train=False))
    write(c / 'runtime.json', runtime)
    git('add', '.')
    git('commit', '-qm', 'Bind actual eight-pattern physical DATA replay to complete source audit and unchanged protocol')
    write(out / 'prepared-controls.json', dict(commit=git('rev-parse', 'HEAD'), controls=str(c)))
    original_records = {str(p): file_record(p) for p in [audit, old_request, old / 'execution.json', *[old / f'trial-{i}.json' for i in range(8)], modelpath]}
    write(out / 'original-bindings.json', original_records)
    policy = dict(kind='timelearner_native_process_policy', schema_version=1, backend='bound_cgroup', memory_bytes=2 * 1024 ** 3, tasks=128, cooperative_capture=True)
    write(c / 'process-policy.json', policy)
    git('add', '.')
    git('commit', '-qm', 'Freeze native bound-cgroup replay policy with existing resource ledger and explicit disk guard')
    write(out / 'execution-controls.json', dict(commit=git('rev-parse', 'HEAD'), legacy_registry=True, managed_v3_claimed=False))
    registry = Reservations.open_existing(Path(q['registry']))
    assert registry.managed_units is False
    assert shutil.disk_usage(out).free > q['minimum_free_bytes'] + q['maximum_output_bytes']
    lease = registry.reserve(q['run_id'], [dict(path=str(p), access=a) for p, a in [(source, 'read'), (c, 'read'), (old, 'read'), (export_out, 'read'), (Path(export_s['sdk_source']), 'read'), (Path(runtime['executable']['path']).parent, 'read'), (inputs, 'read'), (out, 'write'), (native_out, 'write')]], ttl_seconds=14400, demands=dict(slots=1, memory_bytes=6 * 1024 ** 3, disk_bytes=q['maximum_output_bytes']))
    write(out / 'reservation.json', lease)

    def guard():
        while not finished.wait(2):
            try:
                registry.heartbeat(lease['token'], ttl_seconds=14400)
                free = shutil.disk_usage(out).free
                size = sum((_allocated_output_bytes(p) for p in (out, native_out, inputs) if p.exists()))
                if free < q['minimum_free_bytes'] or size > q['maximum_output_bytes']:
                    raise RuntimeError('physical_replay_disk_budget')
            except BaseException as e:
                guard_errors.append(str(e))
                if not (out / 'disk-guard-failure.json').exists():
                    write(out / 'disk-guard-failure.json', dict(reason=str(e), scope='this replay bound invocation only', scientific_verdict=None))
                if (contained / 'request.json').exists():
                    try:
                        stop(contained)
                    except BaseException as e:
                        guard_errors.append('stop_not_yet_confirmed:' + str(e))
    thread = threading.Thread(target=guard, daemon=True)
    thread.start()
    write(out / 'phase.json', dict(stage='actual frozen physical DATA eight-pattern replay', training_completed=False))
    result = run_job('physical-model-evaluate', inputs / 'job.json', inputs / 'model.json', c / 'runtime.json', native_out, q['wall_seconds'], process_policy=policy, job_source_transport=TRANSPORT)
    finished.set()
    thread.join(timeout=5)
    assert not guard_errors, guard_errors
    assert result['execution'] == 'completed' and result['validity'] == 'valid' and result['analysis']['frozen_model_verified']
    reaudit = audit_run_manifest(native_out / 'run-manifest.json')
    write(out / 'run-reaudit.json', reaudit)
    assert reaudit['run_evidence_consistent']
    now = result['analysis']['metrics']
    assert now['validity'] == 'valid' and now['data_only'] and (now['pooled_counts'] == metrics['pooled_counts']) and (now['effective_threshold'] == metrics['effective_threshold'])
    old_by_id = {load(old / f'trial-{i}.json')['sample_id']: load(old / f'trial-{i}.json') for i in range(8)}
    assert len(old_by_id) == 8
    rows = []
    with trial_response_comparison(model, physical_data=True) as compare:
        for i in range(8):
            observation = load(native_out / 'native' / f'trial-{i}.json')
            comparison = compare(old_by_id[observation['sample_id']], observation)
            rows.append(comparison)
    preserved = all((r['waveforms_equal_within_declared_tolerance'] and r['stimulus_and_spike_events_equal'] for r in rows))
    comparison = dict(kind='timelearner_actual_linux_Branch_physical_replay', schema_version=1, model_revision=model['model_revision'], source_model_data_sha256=model['sha256'], threshold=now['effective_threshold'], counts=now['pooled_counts'], rows=rows, all_eight_waveforms_and_events_preserved=preserved, transfer_valid=preserved, training_certificate_transferred=False, training_completed=False, independently_heldout_evaluation=False, scientific_verdict=None)
    write(out / 'comparison.json', comparison)
    assert preserved, 'physical DATA responses differ from the complete original eight-pattern run'
    assert {p: file_record(Path(p)) for p in original_records} == original_records and _source_snapshot(source, head) == before
    write(out / 'source-after.json', before)
    write(out / 'terminal.json', dict(execution='completed', validity='valid', run_manifest=file_record(native_out / 'run-manifest.json'), comparison=file_record(out / 'comparison.json'), all_eight_waveforms_and_events_preserved=True, counts=now['pooled_counts'], new_Train=False, scientific_verdict=None))
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc(), scientific_verdict=None))
    raise
finally:
    finished.set()
    if thread is not None:
        thread.join(timeout=5)
    if lease is not None and (not (contained / 'request.json').exists() or inspect(contained)['all_processes_closed']):
        registry.release(lease['token'], note='Actual physical DATA replay and complete source comparisons closed; original Train unchanged')