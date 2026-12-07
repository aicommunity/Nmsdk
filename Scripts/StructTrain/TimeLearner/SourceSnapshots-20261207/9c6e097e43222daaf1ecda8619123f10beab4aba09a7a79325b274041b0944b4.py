from pathlib import Path
import sys, os, json, subprocess, hashlib, shutil, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
q = json.loads((c / 'request.json').read_bytes())
source = Path('/home/user/Nmsdk')
sys.path.insert(0, str(source))
out = Path(q['output'])
out.mkdir()
log = (out / 'worker.log').open('x', buffering=1)
sys.stdout = log
sys.stderr = log
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record, loaded_process_files
from Scripts.StructTrain.TimeLearner.external_archive import resolve, store
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle, RETAIN_ALIASES, create_native_bundle
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.job_source_transport import verify_envelope

def load(p):
    return json.loads(p.read_bytes())

def write(p, v):
    p.write_bytes((json.dumps(v, indent=2, allow_nan=False) + '\n').encode())

def capture(label):
    rows = loaded_process_files(os.getpid(), Path(sys.executable))
    folder = out / 'actual-reader-loaded-bytes'
    folder.mkdir(exist_ok=True)
    for r in rows:
        assert file_record(Path(r['path'])) == r
        path = folder / r['sha256']
        if not path.exists():
            shutil.copyfile(r['path'], path)
        actual = file_record(path)
        assert (actual['size'], actual['sha256']) == (r['size'], r['sha256'])
    write(out / (label + '-loaded-files.json'), rows)
try:
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    before = _source_snapshot(source, q['source_commit'])
    write(out / 'source-before.json', before)
    capture('before')
    nas = Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
    old = Path('/home/user/Nmsdk-experiments/Native-dynamic-revision-analysis-fr686')
    owner = load(old / 'owner.json')
    try:
        f = Path('/proc', str(owner['pid']), 'stat').read_text().rsplit(')', 1)[1].split()
        assert f[19] != str(owner['start_ticks']) or f[0] in ('Z', 'X')
    except OSError:
        pass
    assert (old / 'failure.json').is_file()
    ref = q['catalog']
    path = nas / ref['relative_path']
    raw = path.read_bytes()
    assert (len(raw), hashlib.sha256(raw).hexdigest()) == (ref['bytes'], ref['sha256'])
    catalog = json.loads(raw)
    bundle_path = resolve(catalog['objects']['bundle.json'], nas)
    assert bundle_path.read_bytes() == (old / 'package/bundle.json').read_bytes()
    bundle = load(bundle_path)
    assert len(bundle['members']) == 4805
    restoration = load(old / 'restoration.json')
    assert restoration['archive_members_verified'] == 4805
    write(out / 'previous-restoration.json', restoration)
    shutil.copyfile(old / 'failure.json', out / 'predecessor-missing-AB-failure.json')
    records = load(old / 'all-dynamic-counter-rows.json')
    assert len(records) == 67
    rows = []
    folder = out / 'counters'
    folder.mkdir()
    for i, row in enumerate(records):
        path = old / 'restored' / row['member']
        raw = path.read_bytes()
        expected = bundle['members'][row['member']]
        assert dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()) == expected
        z = json.loads(raw)
        assert z['kind'] == 'native_probe_revision_reads' and z['scope'] == 'first_probe' and (z['revision_provider'] == 'typed') and (z['scientific_training_result'] is False)
        difference = z['tick_revision_reads'] - z['observer_full_reads'] - z['observer_cache_hits']
        assert difference == (1 if z['storage_profile'] == 'Classic_2000_N2_native_executor_fault11' else 0)
        target = folder / (str(i) + '.json')
        target.write_bytes(raw)
        rows.append(dict(member=row['member'], counter=file_record(target), **z))
    assert len({r['member'] for r in rows}) == 67
    selected = {r['storage_profile']: r for r in rows if r['storage_profile'] in ['Classic_2000_N4_native_executor', 'Branch_2000_N4_native_executor', 'Classic_20000_N4_native_executor', 'Branch_20000_N4_native_executor']}
    assert len(selected) == 4
    write(out / 'all-dynamic-counter-rows.json', rows)
    cpp = source / 'Tests/Integration/Libraries/Test_PulseLib_NativeExecution.cpp'
    text = cpp.read_text()
    enum = text.split('enum class Interference {', 1)[1].split('};', 1)[0]
    assert [s.strip() for s in enum.split(',')][11] == 'RevisionFailure'
    shutil.copyfile(cpp, out / 'counter-fixture-source.cpp')
    shutil.copyfile('/home/user/Nmsdk-experiments/Native-typed-dynamic-analysis-fr692/failure.json', out / 'predecessor-injected-call-accounting-failure.json')
    result = dict(kind='actual_typed_native_dynamics_revision_read_analysis', schema_version=1, source_catalog=ref, previous_full_restoration_reused=True, original4805_readback_previously_completed=True, counter_source_members_verified_now=67, counter_rows=len(rows), providers={'typed': 67, 'full': 0}, paired_providers=0, full_provider_AB_not_present_in_this_source=True, all_typed_read_accounting_consistent=True, selected_M4_cases=selected, new_native_calculation=False, new_Train=False, scope='actual native first-probe dynamics in archived integration fixtures; not the currently trained large graph', current_live_Train_not_profiled=True, wall_times_are_observations_not_speedup_estimates=True, scientific_training_result=False, scientific_verdict=None, revision_failure_fixture_source=file_record(cpp), intentional_failed_attempt_before_observer=dict(profile='Classic_2000_N2_native_executor_fault11', calls=1, reason='RevisionFailure thrown in provider before observer.Read'))
    write(out / 'analysis.json', result)
    assert _source_snapshot(source, q['source_commit']) == before
    write(out / 'source-after.json', before)
    capture('after')
    assert shutil.disk_usage('/').free > 33 * 1024 ** 3
    files = {path.relative_to(out).as_posix(): path for path in out.rglob('*') if path.is_file() and path != out / 'worker.log'}
    for name in ['.gitattributes', 'worker.py', 'request.json']:
        files['controls/' + name] = c / name
    controls = out / 'controls.bundle'
    subprocess.run(['git', '-C', str(c), 'bundle', 'create', str(controls), 'HEAD'], check=True, capture_output=True)
    files['controls.bundle'] = controls
    packed = create_native_bundle(files, out / 'evidence', dictionary_bytes=8 * 1024 ** 2, deduplicate_content=True)
    published = dict(kind='typed_native_dynamic_revision_counter_analysis_evidence', schema_version=1, objects={name: store(out / 'evidence' / name, nas) for name in ['bundle.json', 'primary.tar.xz']}, members=len(packed['members']), analysis=result, reader_controls_commit=subprocess.check_output(['git', '-C', str(c), 'rev-parse', 'HEAD']).decode().strip(), reader_loaded_maps_and_bytes_retained=True, independent_readback_pending=True, scientific_verdict=None)
    target = nas / 'experiments/2026-11-28/Native-typed-dynamic-revision-analysis-fr695.json'
    assert not target.exists()
    raw = (json.dumps(published, indent=2) + '\n').encode()
    target.write_bytes(raw)
    assert target.read_bytes() == raw
    write(out / 'terminal.json', dict(execution='completed', validity='valid', catalog=dict(path=str(target), size=len(raw), sha256=hashlib.sha256(raw).hexdigest()), counter_rows=67, paired_providers=0, AB_comparison_not_performed=True, new_native_calculation=False))
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc()))
    raise
