from pathlib import Path
import os, sys, json, subprocess, hashlib, shutil, time, traceback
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
from Scripts.StructTrain.TimeLearner.runtime import snapshot, file_record, source_closure, loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve, store
from Scripts.StructTrain.TimeLearner.contained_process import inspect

def load(p):
    return json.loads(p.read_bytes())

def write(p, z):
    p.write_bytes((json.dumps(z, indent=2, allow_nan=False) + '\n').encode())

def live(z):
    try:
        s = Path('/proc', str(z['pid']), 'stat').read_text().rsplit(')', 1)[1].split()
        return s[19] == str(z['start_ticks']) and s[0] not in ('Z', 'X') and (Path('/proc/sys/kernel/random/boot_id').read_text().strip() == z['boot_id'])
    except FileNotFoundError:
        return False
try:
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    build = Path(q['build_output'])
    assert load(build / 'owner.json') == q['build_owner']
    write(out / 'waiting.json', dict(owner=q['build_owner'], build_output=str(build), no_restart=True))
    start = time.monotonic()
    while live(q['build_owner']):
        assert time.monotonic() - start < 16200 and shutil.disk_usage(out).free > 36 * 1024 ** 3
        time.sleep(10)
    assert not (build / 'failure.json').exists()
    done = load(build / 'terminal.json')
    assert done['execution'] == 'completed' and done['validity'] == 'valid' and (done['root_commit'] == q['source_commit'])
    before = _source_snapshot(source, q['source_commit'])
    write(out / 'source-before.json', before)
    runtime_dir = Path(done['new_isolated_runtime'])
    os.environ['LD_LIBRARY_PATH'] = str(runtime_dir / 'Lib.CMake')
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    os.environ.pop('QT_PLUGIN_PATH', None)
    os.environ['TIMELEARNER_TEST_MODEL_TIME_US'] = '0'
    runtime = snapshot(source, runtime_dir / 'Test_PulseLib_StorageComponents', runtime_dir / 'NeuroModelerConsole.ini', build / 'build/CMakeCache.txt')
    write(out / 'runtime.json', runtime)
    assert source_closure(source) == runtime['source_closure']
    nas = Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
    assert load(nas / 'archive.root.json')['authoritative_root'] == '/media/user/Data/Nmsdk-StructTrainExpArchive'
    reference = load(source / 'Tests/Integration/Data/NativeWindowPackage6Classic/learned-state.json.qz.archive.json')
    actual = resolve(reference, nas)
    folder = out / 'data-source'
    folder.mkdir()
    staged = folder / 'classic-package6.qz'
    shutil.copyfile(actual, staged)
    assert file_record(staged)['size'] == 323020 and file_record(staged)['sha256'] == 'd58ce13f3759a9e7c38f65c2cdb3059bb7ddccbd152d7e4144564c1efa36b234'
    spec = dict(kind='timelearner_native_test_gate', schema_version=6, runtime_manifest=str(out / 'runtime.json'), source_root=str(source), expected_test_ids=q['expected_test_ids'], maximum_wall_seconds=5400, asan_options='', cooperative_runtime_capture=True, process_limits=dict(memory_bytes=8 * 1024 ** 3, tasks=64), data_inputs=[dict(name='classic-package6.qz', path=str(staged), bytes=323020, sha256=reference['sha256'])], artifact_directories={name: 'fixture-' + str(i) for i, name in enumerate(sorted(ARTIFACT_ENVIRONMENT))})
    assert len(spec['expected_test_ids']) == 12
    write(out / 'gate.json', spec)
    r = run_native_gate(out / 'gate.json', out / 'native-gate')
    assert inspect(out / 'native-gate/process/contained')['all_processes_closed']
    assert r['validity'] == 'valid' and r['inventory']['observed'] == 12
    write(out / 'gate-result.json', r)
    assert _source_snapshot(source, q['source_commit']) == before
    write(out / 'source-after.json', before)
    native_loaded = load(out / 'native-gate/process/loaded-files.json')
    native_bytes = out / 'actual-native-loaded-bytes'
    native_bytes.mkdir()
    for row in native_loaded:
        assert file_record(Path(row['path'])) == row
        p = native_bytes / row['sha256']
        if not p.exists():
            shutil.copyfile(row['path'], p)
        b = p.read_bytes()
        assert (len(b), hashlib.sha256(b).hexdigest()) == (row['size'], row['sha256'])
    loaded = loaded_process_files(os.getpid(), Path(sys.executable))
    write(out / 'reader-loaded-files.json', loaded)
    folder = out / 'reader-loaded-bytes'
    folder.mkdir()
    for row in loaded:
        assert file_record(Path(row['path'])) == row
        p = folder / row['sha256']
        if not p.exists():
            shutil.copyfile(row['path'], p)
        b = p.read_bytes()
        assert (len(b), hashlib.sha256(b).hexdigest()) == (row['size'], row['sha256'])
    result = dict(kind='new_source_twelve_private_membrane_image_and_recorded_input_native_controls', schema_version=1, source_commit=q['source_commit'], runtime_fingerprint=runtime['runtime_fingerprint'], expected_test_ids=q['expected_test_ids'], gate_result=r, source_before_after_equal=True, actual_native_loaded_bytes_preserved=True, staged_and_source_input_bytes_unchanged=r['data_inputs']['source_bytes_unchanged'] and r['data_inputs']['staged_bytes_unchanged'], assertions_not_promoted_on_failure=True, Windows_CSV_handle_behavior_not_proved_by_Linux=True, new_Train=False, scientific_verdict=None, whole_plan_or_stage_accepted=False)
    write(out / 'analysis.json', result)
    files = {p.relative_to(out).as_posix(): p for p in out.rglob('*') if p.is_file() and p.name != 'worker.log'}
    for name in ['.gitattributes', 'worker.py', 'request.json']:
        files['controls/' + name] = c / name
    files['build/CMakeCache.txt'] = build / 'build/CMakeCache.txt'
    files['build/toolchain.json'] = build / 'toolchain.json'
    files['build/terminal.json'] = build / 'terminal.json'
    bundle = out / 'controls.bundle'
    subprocess.run(['git', '-C', str(c), 'bundle', 'create', str(bundle), 'HEAD'], check=True, capture_output=True)
    files['controls.bundle'] = bundle
    packed = create_native_bundle(files, out / 'evidence', dictionary_bytes=8 * 1024 ** 2, deduplicate_content=True)
    cat = dict(kind=result['kind'] + '_evidence', schema_version=1, members=len(packed['members']), objects={n: store(out / 'evidence' / n, nas) for n in ['bundle.json', 'primary.tar.xz']}, analysis=result, controls_commit=subprocess.check_output(['git', '-C', str(c), 'rev-parse', 'HEAD']).decode().strip(), independent_readback_pending=True, scientific_verdict=None)
    p = nas / 'experiments/2026-11-28/Jump12-private-image-native12-fr764.json'
    assert not p.exists()
    raw = (json.dumps(cat, indent=2) + '\n').encode()
    p.write_bytes(raw)
    assert p.read_bytes() == raw
    write(out / 'terminal.json', dict(execution='completed', validity='valid', assertion_status=r['assertion_status'], failed_test_ids=r['inventory']['failed_test_ids'], catalog=dict(path=str(p), size=len(raw), sha256=hashlib.sha256(raw).hexdigest()), tests=12))
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc()))
    raise
