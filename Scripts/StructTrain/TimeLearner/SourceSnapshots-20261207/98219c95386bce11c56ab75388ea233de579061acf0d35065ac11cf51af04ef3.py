from pathlib import Path
import os, sys, json, subprocess, time, hashlib, shutil, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
base = Path('D:/Projects/TimeLearnerWorker')
actor = base / 'source-background-git-fr719'
sys.path.insert(0, str(actor))
from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel, live
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
q = json.loads((c / 'request.json').read_bytes())
out = base / 'jobs/classic-cap24-recognition-primary-fr719'
out.mkdir()
log = (out / 'worker.log').open('x', encoding='utf-8', buffering=1)
sys.stdout = log
sys.stderr = log

def load(p):
    return json.loads(p.read_bytes())

def write(p, v):
    p.write_bytes((json.dumps(v, indent=2, allow_nan=False) + '\n').encode())

def git(p, *args):
    return subprocess.check_output(['git', '-C', str(p), *args], creationflags=subprocess.CREATE_NO_WINDOW)
try:
    api, k = _kernel()
    write(out / 'owner.json', dict(pid=os.getpid(), **api.identity(k.GetCurrentProcess())))
    parent = base / 'jobs/classic-cap24-calibration-owner-fr689'
    started = time.monotonic()
    write(out / 'waiting.json', dict(owner_identity=q['owner_identity'], native_identity=q['native_identity'], no_restarts=True))
    while live(api, k, q['owner_identity']) or live(api, k, q['native_identity']):
        assert time.monotonic() - started < 9000 and shutil.disk_usage(base).free > 16 * 1024 ** 3
        time.sleep(15)
    assert load(parent / 'owner.json') == q['owner_identity'] and (not (parent / 'failure.json').exists())
    result = load(parent / 'terminal.json')
    assert result['execution'] == 'completed' and result['validity'] == 'valid' and result['actual_confirmation_performed'] and (not result['completed_boundary']) and (result['source_training_outcome'] == 'budget_exhausted')
    runtime = load(base / 'jobs/current-runtime-bootstrap-fr581/runtime.json')
    sdk = Path(runtime['windows_source_root'])
    names = dict(conversion='classic-cap24-recognition-conversion-fr657', baseline_owner='classic-cap24-stopped-baseline-owner-fr657', baseline='classic-cap24-stopped-baseline-win8-fr657', calibration_owner='classic-cap24-calibration-owner-fr689', threshold='classic-cap24-threshold-win8-fr689', confirmation='classic-cap24-confirmation-win8-fr689', previous_failed_publisher='classic-cap24-recognition-primary-fr705')
    controls = {role: base / 'controls' / name for role, name in names.items()}
    controls['publisher'] = c
    scopes = [actor, *controls.values(), *[sdk if r == 'root' else sdk / r for r in runtime['source_closure']]]
    start = int(os.environ.get('GIT_CONFIG_COUNT', '0'))
    for i, p in enumerate(scopes, start):
        os.environ['GIT_CONFIG_KEY_' + str(i)] = 'safe.directory'
        os.environ['GIT_CONFIG_VALUE_' + str(i)] = p.absolute().as_posix()
    os.environ['GIT_CONFIG_COUNT'] = str(start + len(scopes))
    import unittest, io
    unit_stream = io.StringIO()
    unit_suite = unittest.TestSuite((unittest.defaultTestLoader.loadTestsFromName(name) for name in ['Scripts.StructTrain.TimeLearner.tests.test_owned_python_job.OwnedPythonJobTest.test_source_projection_is_verified_against_exact_git_blob_bytes', 'Scripts.StructTrain.TimeLearner.tests.test_owned_python_job.OwnedPythonJobTest.test_changed_source_or_wrong_epoch_cannot_keep_projection_identity']))
    unit_result = unittest.TextTestRunner(stream=unit_stream, verbosity=2).run(unit_suite)
    (out / 'Git-source-tests.log').write_text(unit_stream.getvalue(), encoding='utf-8')
    write(out / 'Git-source-tests.json', dict(tests=unit_result.testsRun, failures=len(unit_result.failures), errors=len(unit_result.errors), skipped=len(unit_result.skipped)))
    assert unit_result.testsRun == 2 and unit_result.wasSuccessful() and (not unit_result.skipped)
    assert not live(api, k, load(base / 'jobs/classic-cap24-recognition-primary-fr705/owner.json'))
    assert (base / 'jobs/classic-cap24-recognition-primary-fr705/failure.json').is_file()
    before = _source_snapshot(actor, 'd8415831ee80e8ef557bd3de8c4c77121fc6db0e')
    write(out / 'source-before.json', before)
    assert source_closure(sdk) == runtime['source_closure']
    files = {}
    audits = []
    loaded_sets = []
    for role, name in names.items():
        root = base / 'jobs' / name
        for p in root.rglob('*'):
            rel = p.relative_to(root)
            if any((a in ['restored', 'package', '.git'] for a in rel.parts)):
                continue
            assert not p.is_symlink() and (not p.is_junction())
            if p.is_file():
                files[role + '/' + rel.as_posix()] = p
        if role in ['conversion', 'baseline', 'threshold', 'confirmation']:
            process = load(root / 'process-result.json')
            assert process['all_processes_closed'] and process['returncode'] == 0 and (process['runtime_provenance'] == 'loaded_files_captured')
            assert not live(api, k, load(root / 'process/owned-process.json'))
            loaded = load(root / 'process/loaded-files.json')
            assert loaded
            for r in loaded:
                p = Path(r['path'])
                assert file_record(p) == r
                files['actual-native-loaded-bytes/' + r['sha256']] = p
            loaded_sets.append(dict(role=role, records=len(loaded), all_actual_bytes_preserved=True))
        if role in ['baseline', 'confirmation']:
            spec = load(controls[role] / 'specification.json')
            inputs = Path(spec['inputs'])
            model = load(inputs / 'model.json')
            envelope = load(inputs / 'native-job-source.json')
            job = dict(envelope['job'], source_model_data=model)
            audit = audit_execution('physical-model-evaluate', root / 'native', job, (model,))
            assert audit['frozen_model_verified'] and len(audit['metrics']['trials']) == 8
            write(out / (role + '-native-audit.json'), audit)
            audits.append(dict(role=role, counts=audit['metrics']['pooled_counts'], threshold=model['threshold'], model_revision=model['model_revision'], model_document_sha256=model['sha256'], complete_observations=8))
            for p in inputs.rglob('*'):
                if p.is_file():
                    files[role + '-inputs/' + p.relative_to(inputs).as_posix()] = p
    assert audits[0]['role'] == 'baseline' and audits[0]['threshold'] == 100 and (audits[1]['counts'] == result['counts'])
    assert load(base / 'jobs/classic-cap24-threshold-win8-fr689/terminal.json')['calibration_confirmed'] is False
    control_rows = []
    for role, directory in controls.items():
        commit = git(directory, 'rev-parse', 'HEAD').decode().strip()
        bundle = out / (role + '-controls.bundle')
        subprocess.run(['git', '-C', str(directory), 'bundle', 'create', str(bundle), 'HEAD'], check=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        files['control-bundles/' + role + '.bundle'] = bundle
        for raw in git(directory, 'ls-files', '-z').split(b'\x00'):
            if raw:
                name = raw.decode()
                assert (directory / name).read_bytes() == git(directory, 'show', 'HEAD:' + name)
                files['controls/' + role + '/' + name] = directory / name
        control_rows.append(dict(role=role, commit=commit))
    for p in (actor / 'Scripts/StructTrain/TimeLearner').glob('*.py'):
        files['reader-code/' + p.name] = p
    files['runtime/runtime.json'] = base / 'jobs/current-runtime-bootstrap-fr581/runtime.json'
    files['runtime/deployed.ini'] = Path(runtime['app_ini']['path'])
    assert file_record(files['runtime/deployed.ini']) == runtime['app_ini']
    assert _source_snapshot(actor, 'd8415831ee80e8ef557bd3de8c4c77121fc6db0e') == before and source_closure(sdk) == runtime['source_closure']
    write(out / 'source-after.json', before)
    handle = k.OpenProcess(1053712, False, os.getpid())
    assert handle
    try:
        loaded = [file_record(p) for p in api.modules(handle)]
    finally:
        k.CloseHandle(handle)
    write(out / 'publisher-loaded-files.json', loaded)
    for r in loaded:
        files['actual-publisher-loaded-bytes/' + r['sha256']] = Path(r['path'])
    analysis = dict(kind='actual_Classic_cap24_stopped_model_original_matrix_real_threshold_confirmation', schema_version=1, source_primary=q['source_primary'], controls=control_rows, source_training_outcome='budget_exhausted', completed_boundary=False, certificate_transferred=False, actual_native_threshold_confirmation=True, protocol='historical_same_matrix', rows=audits, loaded_sets=loaded_sets, model_revision=result['model_revision'], same_threshold_eight_complete_frozen_trials=True, new_Train=False, new_threshold_search=False, independent_readback_pending=True, all_temporal_figures_pending=True, scientific_verdict=None, publication_retry_after_fr705_Git_process_interruption=True, scientific_observations_not_recomputed=True)
    write(out / 'analysis.json', analysis)
    for p in out.iterdir():
        if p.is_file() and p.name != 'worker.log':
            files['publisher/' + p.name] = p
    assert sum((p.stat().st_size for p in files.values())) < 4 * 1024 ** 3
    packed = create_native_bundle(files, out / 'packed', dictionary_bytes=8 * 1024 ** 2, deduplicate_content=True)
    nas = Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive')
    assert load(nas / 'archive.root.json')['authoritative_root'] == '/media/user/Data/Nmsdk-StructTrainExpArchive'
    catalog = dict(kind=analysis['kind'] + '_complete_primary', schema_version=1, members=len(packed['members']), expanded_bytes=packed['expanded_bytes'], objects={n: store(out / 'packed' / n, nas) for n in ['bundle.json', 'primary.tar.xz']}, analysis=analysis, main_native_loaded_maps_and_actual_bytes_preserved=True, auxiliary_publisher_loaded_map_captured=True, independent_readback_pending=True, scientific_verdict=None)
    target = nas / 'experiments/2026-11-28/Windows8-Classic-cap24-baseline-confirmation-primary-fr705.json'
    assert not target.exists()
    raw = (json.dumps(catalog, indent=2, allow_nan=False) + '\n').encode()
    target.write_bytes(raw)
    assert target.read_bytes() == raw
    write(out / 'terminal.json', dict(execution='completed', validity='valid', catalog=dict(path=str(target), size=len(raw), sha256=hashlib.sha256(raw).hexdigest()), members=len(packed['members']), rows=audits))
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc()))
    raise
