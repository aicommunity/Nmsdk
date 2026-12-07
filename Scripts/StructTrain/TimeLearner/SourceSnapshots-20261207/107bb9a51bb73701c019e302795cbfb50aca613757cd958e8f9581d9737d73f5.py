from pathlib import Path
import datetime, hashlib, json, os, shutil, subprocess, sys, time, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
q = json.loads((c / 'request.json').read_bytes())
out = Path(q['output'])
out.mkdir()
log = (out / 'worker.log').open('x', buffering=1)
sys.stdout = log
sys.stderr = log

def load(p):
    return json.loads(p.read_bytes())

def write(p, v):
    with p.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(v, f, indent=2, allow_nan=False)
        f.write('\n')

def phase(name):
    p = out / 'phase.pending'
    p.write_text(json.dumps(dict(stage=name, UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())) + '\n')
    os.replace(p, out / 'phase.json')

def alive(z):
    try:
        s = Path('/proc', str(z['pid']), 'stat').read_text().rsplit(')', 1)[1].split()
        return s[19] == str(z['start_ticks']) and s[0] not in ('Z', 'X') and (Path('/proc/sys/kernel/random/boot_id').read_text().strip() == z['boot_id'])
    except FileNotFoundError:
        return False
registry = lease = None

def git(*a):
    r = subprocess.run(['git', '-C', str(c), '-c', 'gc.auto=0', *a], capture_output=True, timeout=180)
    assert not r.returncode, r.stderr.decode(errors='replace')
    return r.stdout

def run(stage, args, seconds, required=True, python=None):
    phase(stage)
    write(out / (stage + '-started.json'), dict(arguments=[python or sys.executable, '-B', *args], maximum_wall_seconds=seconds))
    with (out / (stage + '-stdout.log')).open('xb') as stdout, (out / (stage + '-stderr.log')).open('xb') as stderr:
        r = subprocess.run([python or sys.executable, '-B', *args], cwd=q['actor'], stdout=stdout, stderr=stderr, timeout=seconds)
    write(out / (stage + '-closed.json'), dict(returncode=r.returncode))
    if required:
        assert not r.returncode, stage + '_failed'
    return r.returncode

def reserve(label):
    global lease
    assert lease is None and shutil.disk_usage(out).free > 12 * 1024 ** 3
    lease = registry.reserve('Branch-Rs-cap24-' + label + '-fr1097', [dict(path=str(p), access=a) for p, a in [(Path(q['actor']), 'read'), (c, 'read'), (out, 'write'), (Path(q['source_train']), 'read')]], ttl_seconds=7800, demands=dict(slots=1, memory_bytes=12 * 1024 ** 3, disk_bytes=6 * 1024 ** 3))
    write(out / (label + '-reservation.json'), lease)

def release(label):
    global lease
    registry.release(lease['token'], note=label + ' Python phase closed; no convergence inferred')
    lease = None
try:
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    phase('wait_for_original_Train_and_complete_production_audit')
    prior = Path(q['source_train'])
    started = time.monotonic()
    owner = load(prior / 'owner.json')
    assert owner == q['source_owner']
    while alive(owner):
        assert time.monotonic() - started < 14400, 'original_Train_audit_still_live'
        time.sleep(15)
    assert not (prior / 'failure.json').exists()
    terminal = load(prior / 'terminal.json')
    write(out / 'original-train-terminal.json', terminal)
    phase('wait_for_declared_isolated_renderer')
    renderer = Path(q['renderer_output'])
    started = time.monotonic()
    while not (renderer / 'terminal.json').is_file():
        assert not (renderer / 'failure.json').exists(), 'isolated_renderer_preparation_failed'
        assert time.monotonic() - started < 2400
        time.sleep(10)
    assert load(renderer / 'terminal.json')['validity'] == 'valid' and load(renderer / 'terminal.json')['python'] == q['report_python']
    cache = out / 'cache'
    cache.mkdir()
    os.environ['MPLCONFIGDIR'] = str(cache / 'matplotlib')
    os.environ['XDG_CACHE_HOME'] = str(cache / 'xdg')
    exec(compile((c / 'prepare.py').read_bytes(), 'prepare.py', 'exec'))
    prepared = dict(path=q['actor'],commit=subprocess.check_output(['git','-C',q['actor'],'rev-parse','HEAD']).decode().strip(),existing_frozen_actor_reused=True)
    assert prepared['commit'] == q['actor_commit']
    write(out / 'prepared-actor.json', prepared)
    sys.path.insert(0, q['actor'])
    from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    before = _source_snapshot(Path(q['actor']), q['actor_commit'])
    write(out / 'source-before.json', before)
    runtime = load(Path(q['runtime']))
    assert runtime['runtime_fingerprint'] == q['runtime_fingerprint'] and source_closure(Path(q['sdk'])) == runtime['source_closure']
    assert inspect(prior / 'train/process/contained')['all_processes_closed']
    manifest = load(prior / 'train/run-manifest.json')
    analysis = manifest['analysis']
    assert manifest['execution'] == 'completed' and manifest['validity'] == 'valid' and (analysis['completed_boundary'] is False) and (analysis['training_outcome'] == 'budget_exhausted') and (analysis['training_audit']['model_revision'] == q['model_revision'])
    write(c / 'source-audit.json', analysis['training_audit'])
    registry = Reservations.open_existing(Path('/home/user/Nmsdk-experiments/resource-reservations.sqlite3'))
    reports = {}
    audits = {}
    baseline = c / 'baseline'
    baseline.mkdir()
    declaration = dict(kind='timelearner_stopped_baseline_preparation', schema_version=2, source_native=str(prior / 'train/native'), source_proof=str(prior / 'train/run-manifest.json'), source_audit=str(c / 'source-audit.json'), template_envelope=str(c / 'matrix-template.json'), native_runtime=q['runtime'], sdk_source=q['sdk'], destination=str(baseline), inputs=q['baseline_inputs'], output=q['baseline_output'], run_id='Branch-Rs-cap24/fr1097/baseline', python_source=q['actor'])
    write(c / 'declaration.json', declaration)
    donor = Path(q['prepared_baseline'])
    failure_output = Path(q['failed_baseline_output'])
    assert load(failure_output/'exception.json')['reason']=='reservation_capacity_exhausted'
    assert {p.name for p in failure_output.iterdir()}=={'exception.json','cli.json'}
    for p in donor.iterdir():
        assert p.is_file() and not p.is_symlink()
        if p.name=='original-preparation-specification.json':
            shutil.copyfile(p,baseline/'donor-original-preparation-specification.json')
        else:
            shutil.copyfile(p,baseline/p.name)
    donor_spec = load(baseline/'specification.json')
    write(baseline/'donor-specification.json',donor_spec)
    donor_spec.update(output=q['baseline_output'],job_id=Path(q['baseline_output']).name)
    (baseline/'specification.json').write_text(json.dumps(donor_spec,indent=2,allow_nan=False)+'\n')
    phase('wait_for_actual_search_reader_closure_before_native_admission')
    search=Path(q['search_output']);search_owner=load(search/'owner.json');started=time.monotonic()
    while alive(search_owner):
        assert time.monotonic()-started<14400
        time.sleep(15)
    write(out/'preceding-search-result.json',{n:load(search/n)for n in ['terminal.json','failure.json']if(search/n).is_file()})
    def freeze(where, label):
        p = where / 'specification.json'
        spec = load(p)
        write(where / 'original-preparation-specification.json', spec)
        spec.update(memory_bytes=8 * 1024 ** 3, maximum_wall_seconds=7200, disk=dict(minimum_free_bytes=4 * 1024 ** 3, maximum_output_bytes=4 * 1024 ** 3))
        p.write_text(json.dumps(spec, indent=2, allow_nan=False) + '\n')
        git('add', '.')
        git('commit', '-qm', label)
        write(out / (where.name + '-controls.json'), dict(commit=git('rev-parse', 'HEAD').decode().strip(), specification=file_record(p)))
    freeze(baseline, 'Freeze actual complete Branch cap24 stopped model and eight baseline trials before native execution')
    run('baseline-native', [str(baseline / 'worker.py'), '--controls', str(baseline)], 7800)
    reserve('baseline-audit')
    run('baseline-audit', ['-m', 'Scripts.StructTrain.TimeLearner.audit_prepared_diagnostic', '--controls', str(baseline), '--output', str(out / 'baseline-audit.json')], 7200)
    release('baseline-audit')
    audits['baseline'] = load(out / 'baseline-audit.json')
    candidate = c / 'candidate'
    candidate.mkdir()
    reserve('candidate-preparation')
    rc = run('candidate-preparation', ['-m', 'Scripts.StructTrain.TimeLearner.prepared_threshold', '--controls', str(baseline), '--destination', str(candidate), '--inputs', q['candidate_inputs'], '--output', q['candidate_output'], '--run-id', 'Branch-Rs-cap24/fr1097/Same-Matrix'], 7200, required=False)
    release('candidate-preparation')
    candidate_status = 'native_confirmation_required'
    if rc:
        text = (out / 'candidate-preparation-stderr.log').read_text()
        assert 'threshold_no_target_preserving_gap' in text or 'threshold_midpoint_unresolvable' in text, 'unexpected_threshold_preparation_failure'
        candidate_status = 'no_declared_target_preserving_gap' if 'threshold_no_target_preserving_gap' in text else 'midpoint_unresolvable'
        write(out / 'calibration-unresolved.json', dict(status=candidate_status, original_baseline_preserved=True, nonlinear_actual_threshold_not_inferred=True, scientific_verdict=None))
    else:
        freeze(candidate, 'Freeze one declared Same-Matrix threshold candidate before actual Branch cap24 confirmation')
        run('candidate-native', [str(candidate / 'worker.py'), '--controls', str(candidate)], 7800)
        reserve('candidate-audit')
        run('candidate-audit', ['-m', 'Scripts.StructTrain.TimeLearner.audit_prepared_diagnostic', '--controls', str(candidate), '--output', str(out / 'candidate-audit.json')], 7200)
        release('candidate-audit')
        audits['candidate'] = load(out / 'candidate-audit.json')
        candidate_status = 'actual_native_confirmation_audited'
    run('matplotlib-preflight', ['-c', "import matplotlib;matplotlib.use('Agg');from matplotlib import pyplot;print(matplotlib.__version__)"], 120, python=q['report_python'])
    write(out / 'bound-audit-records.json', {n: file_record(out / (n + '-audit.json')) for n in audits})
    for name, audit in audits.items():
        assert audit['complete_source_history_audited'] and audit['all_input_bytes_unchanged'] and audit['native_evidence']['frozen_model_verified']
        reserve(name + '-figures')
        run(name + '-figures', ['-m', 'Scripts.StructTrain.TimeLearner.prepared_diagnostic_report', '--audit', str(out / (name + '-audit.json')), '--output', str(out / (name + '-figures')), '--python-source', q['actor']], 3600, python=q['report_python'])
        release(name + '-figures')
        report = load(out / (name + '-figures/report.json'))
        assert report['trial_count'] == 8 and report['all_patterns_and_somas_rendered'] and report['native_input_overlay'] and (report['downsampling'] is False)
        reports[name] = dict(counts=report['counts'], threshold=report['threshold'], report=file_record(out / (name + '-figures/report.json')), timing=file_record(out / (name + '-figures/timing-summary.json')))
    assert _source_snapshot(Path(q['actor']), q['actor_commit']) == before and source_closure(Path(q['sdk'])) == runtime['source_closure']
    write(out / 'source-after.json', before)
    phase('completed_native_diagnostic_not_completed_Train')
    write(out / 'terminal.json', dict(execution='completed', validity='valid', calibration_status=candidate_status, reports=reports, source_outcome='budget_exhausted', training_completed=False, independent_evaluation=False, manual_visual_review_pending=True, full_primary_archive_and_independent_readback_pending=True, models_retrained=False, scientific_verdict=None))
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc(), scientific_verdict=None))
    raise
finally:
    if lease is not None:
        release('failed Python phase')
