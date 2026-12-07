from pathlib import Path
import json, os, shutil, sys, time, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
q = json.loads((c / 'request.json').read_bytes())
out = Path(q['output'])
out.mkdir()
log = (out / 'worker.log').open('x', buffering=1)
sys.stdout = log
sys.stderr = log
sys.path.insert(0, q['source'])
from Scripts.StructTrain.TimeLearner.runtime import file_record, resolved_libraries, runtime_content_identity, digest_json
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect

def write(p, v):
    p.write_bytes((json.dumps(v, indent=2, allow_nan=False) + '\n').encode())

def load(p):
    return json.loads(p.read_bytes())
registry = lease = None
children = []
try:
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    source = Path(q['source'])
    before = _source_snapshot(source, q['source_commit'])
    write(out / 'source-before.json', before)
    producer = Path(q['input_directory'])
    started = time.monotonic()
    while not (producer/'manifest.json').is_file():
        assert time.monotonic()-started < 14400, 'audited_input_subset_wait_expired'
        time.sleep(15)
    manifest = load(producer/'manifest.json')
    assert manifest['kind']=='timelearner_audited_report_input_subset' and manifest['controls_commit']==q['producer_controls_commit']
    assert manifest['cases']['candidate']['counts']==dict(TP=1,FP=0,FN=0,TN=7)
    for row in manifest['cases'].values():
        for name,record in row['files'].items():
            p=producer/name; actual=file_record(p)
            assert p.is_file() and not p.is_symlink() and (actual['size'],actual['sha256'])==(record['bytes'],record['sha256'])
    write(out/'input-manifest.json',manifest)
    audits = {name: file_record(Path(row['audit'])) for name, row in q['cases'].items()}
    write(out / 'bound-audits.json', audits)
    assert all((load(Path(row['audit']))['complete_source_history_audited'] for row in q['cases'].values()))
    cache = out / 'cache'
    cache.mkdir()
    os.environ['MPLCONFIGDIR'] = str(cache / 'matplotlib')
    os.environ['XDG_CACHE_HOME'] = str(cache / 'xdg')
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    registry = Reservations.open_existing(Path('/home/user/timelearner-refactor/resource-reservations.sqlite3'))
    lease = registry.reserve('Classic-Rs-16-response-figures-fr1054', [dict(path=str(p), access=a) for p, a in [(source, 'read'), (c, 'read'), (out, 'write'), *[item for row in q['cases'].values() for item in [(Path(row['audit']).parent, 'read'), (Path(row['native']), 'read')]]]], ttl_seconds=1800, demands=dict(slots=1, memory_bytes=4 * 1024 ** 3, disk_bytes=6 * 1024 ** 3))
    write(out / 'reservation.json', lease)
    executable = Path(sys.executable).resolve(strict=True)
    runtime = dict(schema_version=2, source_closure=dict(kind='owned_python_metadata_projection', tool_root=q['source_commit'], SDK_source_verified=False), executable=file_record(executable), app_ini=file_record(c / 'request.json'), compiler=file_record(executable), resolved_libraries=resolved_libraries(executable), loaded_process_files=None, loader_environment={}, build_flags=dict(role='render recorded complete native reactions; no model execution', legacy_compiler_field_is_Python_interpreter=True))
    runtime['runtime_identity'] = runtime_content_identity(runtime)
    runtime['runtime_fingerprint'] = digest_json(runtime['runtime_identity'])
    write(out / 'runtime.json', runtime)
    last = [0.0]

    def monitor(_):
        if time.monotonic() - last[0] < 2:
            return
        last[0] = time.monotonic()
        registry.heartbeat(lease['token'], ttl_seconds=1800)
        free = shutil.disk_usage('/home/user').free
        allocated = _allocated_output_bytes(out)
        with (out / 'monitor.jsonl').open('a') as stream:
            stream.write(json.dumps(dict(free_bytes=free, allocated_bytes=allocated)) + '\n')
        assert free > 4 * 1024 ** 3 and allocated < 6 * 1024 ** 3, 'recorded_response_figure_disk_budget'
    reports = {}
    for name, row in q['cases'].items():
        monitor(None)
        folder = out / name
        result = execute(runtime, ['-B', '-m', 'Scripts.StructTrain.TimeLearner.prepared_diagnostic_report', '--audit', row['audit'], '--output', str(folder), '--python-source', str(source), '--native-directory', row['native']], source, out / (name + '-process'), 1800, memory_bytes=3 * 1024 ** 3, tasks=128, monitor=monitor)
        children.append(out / (name + '-process/contained'))
        write(out / (name + '-process-result.json'), result)
        assert result['execution'] == 'completed' and result['all_processes_closed']
        report = load(folder / 'report.json')
        assert report['trial_count'] == 8 and report['all_patterns_and_somas_rendered'] and report['native_input_overlay'] and (report['downsampling'] is False) and report['source_classifications_unchanged']
        reports[name] = dict(report=file_record(folder / 'report.json'), counts=report['counts'], threshold=report['threshold'], timing_summary=file_record(folder / 'timing-summary.json'), all8_patterns_rendered=True, visual_acceptance_complete=False)
    assert _source_snapshot(source, q['source_commit']) == before and audits == {name: file_record(Path(row['audit'])) for name, row in q['cases'].items()}
    write(out / 'source-after.json', before)
    write(out / 'terminal.json', dict(execution='completed', validity='valid', reports=reports, observations=16, native_models_recalculated=False, new_Train=False, source_classifications_unchanged=True, all_temporal_figures_generated=True, manual_visual_review_pending=True, external_archival_pending=True, scientific_verdict=None))
except BaseException as error:
    write(out / 'failure.json', dict(error=str(error), traceback=traceback.format_exc(), scientific_verdict=None))
    raise
finally:
    if lease is not None and all((inspect(p)['all_processes_closed'] for p in children)):
        registry.release(lease['token'], note='Recorded-response plotting groups closed; visual review and primary publication remain separate')
