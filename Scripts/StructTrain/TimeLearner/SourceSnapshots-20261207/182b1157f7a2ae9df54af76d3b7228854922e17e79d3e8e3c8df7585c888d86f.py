from pathlib import Path
import os, sys, json, subprocess, shutil, time, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
base = Path('D:/Projects/TimeLearnerWorker')
actor = base / 'source-current-actor-fr581'
sdk = base / 'source-structured-types-win8-fr581'
sys.path.insert(0, str(actor))
out = base / 'jobs/classic-cap24-calibration-owner-fr689'
out.mkdir()
log = (out / 'worker.log').open('x', encoding='utf-8', buffering=1)
sys.stdout = log
sys.stderr = log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel, live
from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.linux_physical_recognition_sequence import job_for
from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import propose_physical_same_matrix_threshold
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_threshold, run as edit
from Scripts.StructTrain.TimeLearner.prepared_physical_evaluation import prepare, run

def load(p):
    return json.loads(p.read_bytes())

def write(p, v):
    p.write_bytes((json.dumps(v, indent=2, allow_nan=False) + '\n').encode())

def register(path, label):
    assert not (path / '.git').exists()
    if not (path / '.gitattributes').exists():
        (path / '.gitattributes').write_bytes(b'* -text\n')
    assert (path / '.gitattributes').read_bytes() == b'* -text\n'
    for args in [['init', '-b', 'codex/' + path.name], ['config', 'user.name', 'TimeLearner worker'], ['config', 'user.email', 'timelearner@localhost'], ['config', 'gc.auto', '0'], ['config', 'maintenance.auto', 'false'], ['add', '.'], ['commit', '-m', label]]:
        subprocess.run(['git', '-C', str(path), *args], check=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    return dict(path=str(path), commit=subprocess.check_output(['git', '-C', str(path), 'rev-parse', 'HEAD'], creationflags=subprocess.CREATE_NO_WINDOW).decode().strip())
try:
    api, k = _kernel()
    write(out / 'owner.json', dict(pid=os.getpid(), **api.identity(k.GetCurrentProcess())))
    q = load(c / 'request.json')
    started = time.monotonic()
    parent = base / 'jobs/classic-cap24-stopped-baseline-owner-fr657'
    baseline = base / 'jobs/classic-cap24-stopped-baseline-win8-fr657'
    source_data = base / 'jobs/classic-cap24-recognition-conversion-fr657/native/model.json'
    runtime_path = base / 'jobs/current-runtime-bootstrap-fr581/runtime.json'
    runtime = load(runtime_path)
    scopes = [c, actor, base / 'controls/classic-cap24-threshold-win8-fr689', base / 'controls/classic-cap24-confirmation-win8-fr689', *[sdk if role == 'root' else sdk / role for role in runtime['source_closure']]]
    n = int(os.environ.get('GIT_CONFIG_COUNT', '0'))
    for i, path in enumerate(scopes, n):
        os.environ['GIT_CONFIG_KEY_' + str(i)] = 'safe.directory'
        os.environ['GIT_CONFIG_VALUE_' + str(i)] = path.absolute().as_posix()
    os.environ['GIT_CONFIG_COUNT'] = str(n + len(scopes))
    write(out / 'waiting.json', dict(phase='wait_existing_baseline', owner_identity=q['baseline_owner'], native_identity=q['baseline_native'], maximum_wait_seconds=9000, will_not_rerun_baseline=True))
    while live(api, k, q['baseline_owner']) or live(api, k, q['baseline_native']):
        assert time.monotonic() - started < 9000
        assert shutil.disk_usage(base).free > 32 * 1024 ** 3
        time.sleep(15)
    assert load(parent / 'owner.json') == q['baseline_owner'] and load(baseline / 'process/owned-process.json') == q['baseline_native']
    assert not (parent / 'failure.json').exists()
    t = load(parent / 'terminal.json')
    assert t['validity'] == 'valid' and t['observations'] == 8 and (t['threshold'] == 100)
    baseline_result = load(baseline / 'terminal.json')
    assert baseline_result['validity'] == 'valid' and baseline_result['complete_observations'] == 8 and baseline_result['frozen_model_verified']
    before = _source_snapshot(actor, '4f6d79606288332816d2e7fb50f756e56662f9cd')
    write(out / 'source-before.json', before)
    assert source_closure(sdk) == runtime['source_closure']
    data_record = file_record(source_data)
    model = load(source_data)
    patterns_source = base / 'jobs/classic-count8-control-owner-fr584/restored/controls/producer/request.json'
    pattern_record = file_record(patterns_source)
    patterns = load(patterns_source)['control_patterns']
    job = job_for(dict(q=dict(job_id='classic-cap24-stopped-baseline-win8-fr657', patterns=patterns)), 'baseline', model)
    assert job['sha256'] == load(baseline / 'native/job.json')['sha256']
    proposal = propose_physical_same_matrix_threshold(baseline / 'native', job, model)
    write(out / 'threshold-proposal.json', proposal)
    assert file_record(source_data) == data_record
    if proposal['status'] != 'candidate':
        write(out / 'terminal.json', dict(execution='completed', validity='valid', calibration_outcome=proposal['status'], proposal=proposal, actual_confirmation_performed=False, source_training_outcome='budget_exhausted', completed_boundary=False, new_Train=False, training_certificate_transferred=False, scientific_verdict=None))
    else:
        name = 'classic-cap24-threshold-win8-fr689'
        controls = base / 'controls' / name
        output = base / 'jobs' / name
        plan = dict(kind='timelearner_prepared_physical_threshold_plan', schema_version=2, worker_root=str(base), source_data=data_record, runtime_manifest=file_record(runtime_path), sdk_source=str(sdk), python_source=str(actor), controls=str(controls), inputs=str(base / 'jobs' / (name + '-inputs')), output=str(output), job_id=name, threshold=proposal['threshold'])
        write(out / 'threshold-plan.json', plan)
        prepare_threshold(out / 'threshold-plan.json')
        write(out / 'threshold-controls.json', register(controls, 'Declare sole historical Same-Matrix threshold candidate for actual stopped cap24; no completion certificate'))
        edit(controls)
        edited = load(output / 'terminal.json')
        assert edited['physical_roundtrip_verified'] and (not edited['calibration_confirmed'])
        candidate_path = output / 'native/model.json'
        candidate_record = file_record(candidate_path)
        candidate = load(candidate_path)
        assert candidate['threshold'] == proposal['threshold']
        name = 'classic-cap24-confirmation-win8-fr689'
        job = job_for(dict(q=dict(job_id=name, patterns=patterns)), 'confirmation', candidate)
        bare = {key: value for key, value in job.items() if key not in ['source_model_data', 'sha256']}
        evaluation = dict(kind='timelearner_prepared_physical_evaluation_plan', schema_version=3, worker_root=str(base), job_id=name, source_data=candidate_record, runtime_manifest=file_record(runtime_path), sdk_source=str(sdk), worker_origin=str(actor), job=bare, execution_limits=dict(memory_bytes=8 * 1024 ** 3, maximum_wall_seconds=7200))
        write(out / 'confirmation-plan.json', evaluation)
        controls = prepare(out / 'confirmation-plan.json')
        write(out / 'confirmation-controls.json', register(controls, 'Declare real frozen confirmation of one cap24 Same-Matrix threshold; full original eight windows'))
        run(controls)
        confirmed = load(base / 'jobs' / name / 'terminal.json')
        assert confirmed['validity'] == 'valid' and confirmed['complete_observations'] == 8 and confirmed['frozen_model_verified']
        assert file_record(candidate_path) == candidate_record
        write(out / 'terminal.json', dict(execution='completed', validity='valid', counts=confirmed['counts'], threshold=proposal['threshold'], model_revision=candidate['model_revision'], protocol='historical_same_matrix', actual_confirmation_performed=True, diagnostic_evaluation=True, source_training_outcome='budget_exhausted', completed_boundary=False, new_Train=False, training_certificate_transferred=False, full_primary_archival_pending=True, all_temporal_figures_pending=True, independent_readback_pending=True, scientific_verdict=None))
    assert _source_snapshot(actor, '4f6d79606288332816d2e7fb50f756e56662f9cd') == before and source_closure(sdk) == runtime['source_closure'] and (file_record(source_data) == data_record) and (file_record(patterns_source) == pattern_record)
    write(out / 'source-after.json', before)
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc()))
    raise
