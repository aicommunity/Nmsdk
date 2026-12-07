from pathlib import Path
import datetime, os, json, subprocess, sys, time, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
q = json.loads((c / 'request.json').read_bytes())
out = Path(q['output'])
out.mkdir()
log = (out / 'worker.log').open('x', buffering=1)
sys.stdout = log
sys.stderr = log
lease = registry = None

def write(p, v):
    with p.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(v, f, indent=2, allow_nan=False)
        f.write('\n')

def load(p):
    return json.loads(p.read_bytes())
try:
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    parent = Path(q['diagnostic_parent'])
    started = time.monotonic()
    while not (parent / 'source-before.json').is_file():
        assert not (parent / 'failure.json').exists(), 'diagnostic_source_preparation_failed'
        assert time.monotonic() - started < 14400
        time.sleep(15)
    source = Path(q['source'])
    sys.path.insert(0, str(source))
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    assert file_record(Path(q['primary']) / 'run-manifest.json') == q['expected_source_manifest']
    original_terminal = load(Path(q['diagnostic_parent']) / 'terminal.json')
    assert original_terminal['execution'] == 'completed' and original_terminal['validity'] == 'valid' and (original_terminal['training_outcome'] == 'budget_exhausted') and (original_terminal['model_revision'] == q['model_revision'])
    before = _source_snapshot(source, q['source_commit'])
    write(out / 'source-before.json', before)
    registry = Reservations.open_existing(Path('/home/user/Nmsdk-experiments/resource-reservations.sqlite3'))
    deadline = time.monotonic() + 14400
    while True:
        try:
            lease = registry.reserve('Classic-M40-Rs-cap24-search-report-fr1252', [dict(path=str(p), access=a) for p, a in [(source, 'read'), (c, 'read'), (out, 'write'), (Path(q['primary']), 'read')]], ttl_seconds=7800, demands=dict(slots=1, memory_bytes=14 * 1024 ** 3, disk_bytes=1024 ** 3))
            break
        except Exception as e:
            if str(e) not in ['reservation_capacity_exhausted', 'reservation_resource_conflict']:
                raise
            assert time.monotonic() < deadline
            time.sleep(15)
    write(out / 'reservation.json', lease)
    arguments = [sys.executable, '-B', '-m', 'Scripts.StructTrain.TimeLearner', 'analyze', str(Path(q['primary']) / 'run-manifest.json'), '--format', 'native-search-history', '--maximum-summary-bytes', str(512 * 1024 ** 2), '--output', str(out / 'search-report.json')]
    write(out / 'command.json', dict(arguments=arguments, full_production_audit_required=True, source_stub_used=False))
    with (out / 'stdout.log').open('xb') as stdout, (out / 'stderr.log').open('xb') as stderr:
        r = subprocess.run(arguments, cwd=source, stdout=stdout, stderr=stderr, timeout=7200)
    write(out / 'process-closed.json', dict(returncode=r.returncode))
    assert not r.returncode
    d = load(out / 'search-report.json')
    assert d['validity'] == 'valid' and d['evaluation_verdict'] is None
    a = d['analysis']
    assert a['data_audit']['run_evidence_consistent'] and a['actual_model_revision'] == q['model_revision'] and (a['outcome'] == 'budget_exhausted')
    h = a.get('historical_search', a)
    points = h['recorded_candidate_measurements']
    rows = {}
    for i in range(h['input_count']):
        p = [v for v in points if v['input_index'] == i]
        ready = [v for v in p if v['within_timing']]
        rows[str(i)] = dict(measured_candidates=len(p), timing_ready_candidates=len(ready), timing_and_amplitude_candidates=sum((v['within_timing'] and v['within_amplitude'] for v in p)), measured_resistances=sorted({v['parameters']['resistance'] for v in p}), timing_ready_resistances=sorted({v['parameters']['resistance'] for v in ready}), timing_ready_lengths=sorted({v['parameters']['length'] for v in ready}), timing_ready_Rs_different_from_initial86M=sum((v['parameters']['resistance'] != 86000000 for v in ready)), sequence=[{k: v[k] for k in ['trial_id', 'model_revision', 'parameters', 'full_parameters', 'timing_low', 'timing_high', 'amplitude_residual', 'within_timing', 'within_amplitude']} for v in p])
    result = dict(kind='timelearner_Classic_M40_cap24_measured_search_summary', schema_version=1, actual_model_revision=a['actual_model_revision'], actual_parameters=a['actual_parameters'], reason=a['reason'], outcome=a['outcome'], measured_candidate_count=len(points), by_input=rows, logical_probes=h['producer_reported_search_probes'], applied_edits=h['producer_reported_edits'], source_report=file_record(out / 'search-report.json'), historical_measurements_rebound_to_actual_epoch=False, new_Train=False, classification_performed=False, scientific_verdict=None)
    write(out / 'measured-summary.json', result)
    assert _source_snapshot(source, q['source_commit']) == before
    write(out / 'source-after.json', before)
    write(out / 'terminal.json', dict(execution='completed', validity='valid', actual_parameters=a['actual_parameters'], measured_candidates=len(points), summary=file_record(out / 'measured-summary.json'), new_Train=False, scientific_verdict=None))
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc(), scientific_verdict=None))
    raise
finally:
    if lease is not None:
        registry.release(lease['token'], note='Complete unchanged M40 Classic cap24 source audited and measured history reported; no classifier verdict inferred')
