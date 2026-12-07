from pathlib import Path
import datetime, hashlib, json, os, shutil, subprocess, sys, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
q = json.loads((c / 'request.json').read_bytes())
source = Path(q['source'])
sys.path.insert(0, str(source))
from Scripts.StructTrain.TimeLearner.training_search_report import analyze_search_history
from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure, loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_pipeline_archive
from Scripts.StructTrain.TimeLearner.external_archive import store
out = Path(q['output'])
out.mkdir()
log = (out / 'worker.log').open('x', buffering=1)
sys.stdout = log
sys.stderr = log
registry = lease = None

def load(p):
    return json.loads(p.read_bytes())

def write(p, z):
    p.write_bytes((json.dumps(z, indent=2, allow_nan=False) + '\n').encode())

def git(p, *args):
    return subprocess.check_output(['git', '-C', str(p), *args])

def alive(z):
    try:
        s = Path('/proc', str(z['pid']), 'stat').read_text().rsplit(')', 1)[1].split()
        return s[19] == str(z['start_ticks']) and s[0] not in ('Z', 'X') and (Path('/proc/sys/kernel/random/boot_id').read_text().strip() == z['boot_id'])
    except FileNotFoundError:
        return False

def capture(label, files):
    rows = loaded_process_files(os.getpid(), Path(sys.executable))
    write(out / (label + '-loaded-files.json'), rows)
    for row in rows:
        p = Path(row['path'])
        assert file_record(p) == row
        files['actual-analysis-loaded-bytes/' + row['sha256']] = p
    return len(rows)
try:
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    train = Path(q['train'])
    controls = Path(q['train_controls'])
    nas = Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
    assert load(nas / 'archive.root.json')['authoritative_root'] == '/media/user/Data/Nmsdk-StructTrainExpArchive'
    assert not alive(load(train / 'owner.json')) and file_record(train / 'terminal.json') == q['train_terminal']
    terminal = load(train / 'terminal.json')
    assert terminal['validity'] == 'valid' and terminal['training_outcome'] == 'budget_exhausted' and (terminal['completed_boundary'] is False) and (terminal['classification_performed'] is False)
    for phase in ['preflight', 'factor-preflight', 'train']:
        assert inspect(train / phase / 'process/contained')['all_processes_closed']
    assert git(controls, 'rev-parse', 'HEAD').decode().strip() == q['train_controls_commit'] and (not git(controls, 'status', '--porcelain'))
    runtime = load(controls / 'runtime.json')
    assert source_closure(Path(q['sdk'])) == runtime['source_closure']
    before = _source_snapshot(source, q['source_commit'])
    write(out / 'source-before.json', before)
    assert shutil.disk_usage(out).free > 16 * 1024 ** 3 and shutil.disk_usage(nas).free > 16 * 1024 ** 3
    registry = Reservations.open_existing(Path(q['registry']))
    lease = registry.reserve(q['job_id'], [dict(path=str(p), access=a) for p, a in [(source, 'read'), (Path(q['sdk']), 'read'), (train, 'read'), (controls, 'read'), (c, 'read'), (out, 'write')]], ttl_seconds=7200, demands=dict(slots=1, memory_bytes=10 * 1024 ** 3, disk_bytes=4 * 1024 ** 3))
    write(out / 'reservation.json', lease)
    files = {}
    loaded_before = capture('before', files)
    import unittest, io
    test_output = out / 'test-artifacts'
    test_output.mkdir()
    os.environ['TMPDIR'] = str(test_output)
    os.environ['TIMELEARNER_TERMINAL_SEARCH_REPORT_PRIMARY'] = str(train / 'train')
    suite = unittest.TestSuite((unittest.defaultTestLoader.loadTestsFromName(n) for n in q['tests']))
    stream = io.StringIO()
    unit = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    (out / 'tests.log').write_text(stream.getvalue())
    write(out / 'tests.json', dict(declared=q['tests'], tests=unit.testsRun, failures=len(unit.failures), errors=len(unit.errors), skipped=len(unit.skipped)))
    assert unit.testsRun == len(q['tests']) == 23 and unit.wasSuccessful() and (not unit.skipped)
    document = load(test_output / 'actual-terminal-training-search-report.json')
    assert document['validity'] == 'valid' and document['evaluation_verdict'] is None
    report = document['analysis']
    write(out / 'search-history.json', report)
    history = report.get('historical_search', report)
    candidates = history['recorded_candidate_measurements']
    rows = [{k: a[k] for k in ['input_index', 'trial_id', 'anchor_trial_id', 'measurement_group_id', 'model_epoch', 'model_revision', 'parameters', 'full_parameters', 'timing_low', 'timing_high', 'amplitude_residual', 'within_timing', 'within_amplitude', 'parameter_change_cost'] if k in a} for a in candidates]
    summary = dict(kind='actual_Branch_tip_resistance_cold_search_history', schema_version=1, UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(), source_manifest=report['source_manifest'], source_summary=report['source_summary'], source_controls_commit=q['train_controls_commit'], runtime_fingerprint=report['runtime_fingerprint'], outcome=report['outcome'], reason=report['reason'], actual_model_revision=report['actual_model_revision'], actual_model_epoch=report.get('actual_model_epoch'), actual_parameters=report['actual_parameters'], reference_complete=history['reference_complete'], candidate_history_retained=history['candidate_history_retained'], observed_candidates=len(candidates), per_input_counts={str(i): sum((a['input_index'] == i for a in candidates)) for i in range(4)}, recorded_candidates=rows, producer_reported_search_probes=history['producer_reported_search_probes'], producer_reported_edits=history['producer_reported_edits'], rejection_count=len(history['recorded_rejections']), assessed_resistance_domains=history['assessed_resistance_domains'], tolerances=history['tolerances'], final_verification_group_ids=history['final_verification_group_ids'], fresh_all_input_verification=report.get('producer_reported_fresh_all_input_verification'), matches_at_actual_epoch=report.get('matching_candidate_trial_ids_at_actual_epoch'), any_measured_candidate_with_both_tolerances=any((a['within_timing'] and a['within_amplitude'] for a in candidates)), native_execution_attested_by_this_report=False, new_Train=False, new_native_calculation=False, classification_performed=False, certificate_inferred=False, scientific_verdict=None)
    write(out / 'analysis-summary.json', summary)
    for f in train.rglob('*'):
        assert not f.is_symlink()
        if f.is_file():
            files['training/' + f.relative_to(train).as_posix()] = f
    previous = Path('/home/user/Nmsdk-experiments/branch-Rs-primary-analysis-fr787')
    assert not alive(load(previous / 'owner.json')) and load(previous / 'failure.json')['error'] == "dict() got multiple values for keyword argument 'native_execution_attested'"
    for f in previous.rglob('*'):
        if f.is_file():
            files['previous-failed-analysis/' + f.relative_to(previous).as_posix()] = f
    files['previous-failed-analysis/source-training_search_report.py'] = Path('/home/user/Nmsdk-operators/shared-sdk-recognition-fr555/Scripts/StructTrain/TimeLearner/training_search_report.py')
    app_ini = Path(runtime['app_ini']['path'])
    assert file_record(app_ini) == runtime['app_ini']
    files['runtime/deployed.ini'] = app_ini
    control_rows = []
    for role, p in [('training', controls), ('analysis', c), ('failed_analysis', Path('/home/user/Nmsdk-experiments/branch-Rs-primary-analysis-controls-fr787')), ('source_delivery', Path('/home/user/Nmsdk-experiments/search-summary9-source-controls-fr793'))]:
        commit = git(p, 'rev-parse', 'HEAD').decode().strip()
        assert not git(p, 'status', '--porcelain')
        for name in git(p, 'ls-tree', '-r', '--name-only', 'HEAD').decode().splitlines():
            f = p / name
            assert f.read_bytes() == git(p, 'show', 'HEAD:' + name)
            files['controls/' + role + '/' + name] = f
        bundle = out / (role + '-controls.bundle')
        subprocess.run(['git', '-C', str(p), 'bundle', 'create', str(bundle), 'HEAD'], capture_output=True, check=True)
        subprocess.run(['git', '-C', str(p), 'bundle', 'verify', str(bundle)], capture_output=True, check=True)
        files['control-bundles/' + role + '.bundle'] = bundle
        control_rows.append(dict(role=role, path=str(p), commit=commit, exact_tracked_bytes=True))
    for f in (source / 'Scripts/StructTrain/TimeLearner').glob('*.py'):
        files['reader-code/' + f.name] = f
    assert file_record(train / 'terminal.json') == q['train_terminal'] and _source_snapshot(source, q['source_commit']) == before and (source_closure(Path(q['sdk'])) == runtime['source_closure'])
    write(out / 'source-after.json', before)
    loaded_after = capture('after', files)
    for f in out.iterdir():
        if f.is_file() and f.name != 'worker.log':
            files['analysis/' + f.name] = f
    assert sum((f.stat().st_size for f in files.values())) < 4 * 1024 ** 3
    packed = create_native_bundle(files, out / 'packed', dictionary_bytes=8 * 1024 ** 2, deduplicate_content=True)
    closure = verify_pipeline_archive(out / 'packed/primary.tar.xz', packed, maximum_bytes=4 * 1024 ** 3)
    write(out / 'archive-closure.json', closure)
    objects = {name: store(out / 'packed' / name, nas) for name in ['bundle.json', 'primary.tar.xz']}
    catalog = dict(kind='Branch_tip_resistance_cold_train_complete_primary_and_search_history', schema_version=1, members=len(packed['members']), expanded_bytes=packed['expanded_bytes'], objects=objects, source_train=str(train), source_controls_commit=q['train_controls_commit'], source_code_commit=q['source_commit'], PulseLib_commit=q['PulseLib_commit'], runtime_fingerprint=runtime['runtime_fingerprint'], analysis_summary=summary, production_run_inventory=closure, controls=control_rows, loaded_analysis_files_before=loaded_before, loaded_analysis_files_after=loaded_after, full_primary_independent_readback_pending=True, classification_performed=False, scientific_verdict=None)
    target = nas / 'experiments/2026-11-28/Worker4-Branch-Rs-cold-primary-analysis-fr794.json'
    assert not target.exists()
    write(target, catalog)
    write(out / 'terminal.json', dict(execution='completed', validity='valid', catalog=file_record(target), members=len(packed['members']), analysis_summary=file_record(out / 'analysis-summary.json'), training_outcome=report['outcome'], reason=report['reason'], observed_candidates=len(candidates), per_input_counts=summary['per_input_counts'], classification_performed=False, new_Train=False))
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc(), new_Train=False))
    raise
finally:
    if lease is not None:
        registry.release(lease['token'], note='Read-only Branch history and complete primary publication process finishing')
