from pathlib import Path
import sys, os, json, subprocess, shutil, hashlib, traceback, time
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
from Scripts.StructTrain.TimeLearner.runtime import file_record, loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution, audit_run_manifest
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle, restore_native_bundle, RETAIN_ALIASES, ALIAS_ADAPTER
from Scripts.StructTrain.TimeLearner.external_archive import store, resolve
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render

def load(p):
    return json.loads(p.read_bytes())

def write(p, v):
    p.write_bytes((json.dumps(v, indent=2, allow_nan=False) + '\n').encode())

def rec(p, raw):
    return dict(path=str(p), size=len(raw), sha256=hashlib.sha256(raw).hexdigest())

def capture(label):
    rows = loaded_process_files(os.getpid(), Path(sys.executable))
    folder = out / 'actual-reader-loaded-bytes'
    folder.mkdir(exist_ok=True)
    for r in rows:
        assert file_record(Path(r['path'])) == r
        p = folder / r['sha256']
        if not p.exists():
            shutil.copyfile(r['path'], p)
        a = file_record(p)
        assert (a['size'], a['sha256']) == (r['size'], r['sha256'])
    write(out / (label + '-loaded-files.json'), rows)
from Scripts.StructTrain.TimeLearner.job_source_transport import verify_envelope
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import physical_trial_title
try:
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    before = _source_snapshot(source, q['source_commit'])
    write(out / 'source-before.json', before)
    capture('before')
    nas = Path('/media/user/Data/Nmsdk-StructTrainExpArchive')
    ref = q['primary_catalog']
    cp = nas / ref['relative_path']
    raw = cp.read_bytes()
    assert len(raw) == ref['bytes'] and hashlib.sha256(raw).hexdigest() == ref['sha256']
    catalog = json.loads(raw)
    folder = out / 'package'
    folder.mkdir()
    for name in ['bundle.json', 'primary.tar.xz']:
        shutil.copyfile(resolve(catalog['objects'][name], nas), folder / name)
    restoration = restore_native_bundle(folder / 'bundle.json', out / 'restored', compatibility=ALIAS_ADAPTER)
    assert restoration['archive_members_verified'] == catalog['members'] == 187
    write(out / 'restoration.json', restoration)
    root = out / 'restored'
    model = load(root / 'source-physical-model.json')
    assert model['model_revision'] == '8d66abe56a9ce8468e3888834b32017f23fc724d70cd2cd7a33ffe678797d226'
    assert load(root / 'source-before.json') == load(root / 'source-after.json') and load(root / 'sdk-before.json') == load(root / 'sdk-after.json')
    bundle = load(folder / 'bundle.json')
    observations = out / 'observations'
    observations.mkdir()
    records = []
    events = []
    audits = []
    for case, expected in [('control', dict(TP=1, FP=1, FN=0, TN=6)), ('third-pulse', dict(TP=1, FP=0, FN=0, TN=7))]:
        run = root / case / 'run'
        native = run / 'native'
        job = load(root / case / 'job.json')
        assert audit_run_manifest(run / 'run-manifest.json')['run_evidence_consistent']
        audit = audit_execution('physical-model-evaluate', native, job, (model,))
        assert audit['frozen_model_verified'] and len(audit['metrics']['trials']) == 8 and all((audit['metrics']['pooled_counts'][key] == value for key, value in expected.items()))
        write(out / (case + '-native-audit.json'), audit)
        audits.append(dict(case=case, counts=audit['metrics']['pooled_counts']))
        for row in audit['metrics']['trials']:
            i = row['presentation_index']
            obs_path = native / ('trial-' + str(i) + '.json')
            obs = load(obs_path)
            actual = file_record(obs_path)
            member = case + '/run/native/' + obs_path.name
            assert bundle['members'][member] == dict(bytes=actual['size'], sha256=actual['sha256'])
            assert obs['complete'] and obs['valid'] and (not obs['censored'])
            target = observations / (case + '-' + obs_path.name)
            shutil.copyfile(obs_path, target)
            records.append(dict(id=case + '-' + str(i), case_id='classic-count8-' + case, title=physical_trial_title(obs), response=row['classification'], trial_id=row['trial_id'], sample_id=row['sample_id'], model_revision=model['model_revision'], primary=catalog['objects']['primary.tar.xz'], primary_member=member, observation=dict(path='observations/' + target.name, bytes=actual['size'], sha256=actual['sha256'])))
            events.append(dict(case=case, index=i, label=obs['label'], sample_id=obs['sample_id'], classification=row['classification'], actual_stimuli=obs['relative_stimulus_times'], actual_spikes=obs['relative_spike_times'], early_spike_before_fourth=any((t < obs['relative_stimulus_times'][3] for t in obs['relative_spike_times']))))
    assert len(records) == 16
    write(out / 'actual-events.json', events)
    write(out / 'sources.json', dict(kind='timelearner_scientific_trial_figure_sources', schema_version=1, trials=records))
    figures = render(out / 'sources.json', out / 'report')
    assert len(figures['figures']) == 16
    assert _source_snapshot(source, q['source_commit']) == before
    write(out / 'source-after.json', before)
    capture('after')
    files = {path.relative_to(out).as_posix(): path for path in out.rglob('*') if path.is_file() and path != out / 'worker.log' and (not any((part in ['restored', 'package'] for part in path.relative_to(out).parts)))}
    for name in ['.gitattributes', 'worker.py', 'request.json']:
        files['controls/' + name] = c / name
    git_bundle = out / 'controls.bundle'
    subprocess.run(['git', '-C', str(c), 'bundle', 'create', str(git_bundle), 'HEAD'], check=True, capture_output=True)
    files['controls.bundle'] = git_bundle
    packed = create_native_bundle(files, out / 'evidence', dictionary_bytes=8 * 1024 ** 2, deduplicate_content=True)
    gallery = dict(kind='Worker4_Classic_Count8_third_pulse16_complete_gallery', schema_version=1, objects={name: store(out / 'evidence' / name, nas) for name in ['bundle.json', 'primary.tar.xz']}, members=len(packed['members']), source_primary=ref, rows=audits, events=events, PNG=32, SVG=32, visual_review_complete=False, independent_primary_readback_pending=True, new_Train=False, new_calibration=False, scientific_verdict=None)
    target = nas / 'experiments/2026-11-28/Worker4-Classic-Count8-third-pulse16-gallery-fr671.json'
    target.parent.mkdir(exist_ok=True)
    assert not target.exists()
    raw = (json.dumps(gallery, indent=2) + '\n').encode()
    target.write_bytes(raw)
    assert target.read_bytes() == raw
    write(out / 'terminal.json', dict(execution='completed', validity='valid', catalog=rec(target, raw), PNG=32, SVG=32, rows=audits))
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc()))
    raise
