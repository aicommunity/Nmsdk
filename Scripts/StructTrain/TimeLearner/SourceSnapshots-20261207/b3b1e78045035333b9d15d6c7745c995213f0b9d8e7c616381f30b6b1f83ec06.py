from pathlib import Path
import sys, os, json, time, hashlib, subprocess, shutil, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
source = Path('/media/user/Data/TimeLearnerRefactor/operators/linux-recognition-owner-fr487')
sys.path.insert(0, str(source))
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.runtime import file_record, loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.external_archive import resolve, store
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle, restore_native_bundle, ALIAS_ADAPTER
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
out = Path('/media/user/Data/TimeLearnerRefactor/readbacks/Classic-cap24-original16-gallery-fr723')
out.mkdir()
log = (out / 'worker.log').open('x', buffering=1)
sys.stdout = log
sys.stderr = log

def load(p):
    return json.loads(p.read_bytes())

def write(p, v):
    p.write_bytes((json.dumps(v, indent=2, allow_nan=False) + '\n').encode())
try:
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    previous = Path('/media/user/Data/TimeLearnerRefactor/readbacks/Classic-cap24-original16-gallery-fr713')
    shutil.copyfile(previous / 'cancelled-before-readback.json', out / 'predecessor-cancelled-before-readback.json')
    subprocess.run(['git', '-C', '/media/user/Data/TimeLearnerRefactor/requests/Classic-cap24-original16-gallery-fr713', 'bundle', 'create', str(out / 'predecessor-controls.bundle'), 'HEAD'], check=True, capture_output=True)
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    nas = Path('/media/user/Data/Nmsdk-StructTrainExpArchive')
    assert load(nas / 'archive.root.json')['authoritative_root'] == str(nas)
    cp = nas / 'experiments/2026-11-28/Windows8-Classic-cap24-baseline-confirmation-primary-fr705.json'
    begun = time.monotonic()
    write(out / 'waiting.json', dict(catalog=str(cp), maximum_wait_seconds=10800, no_Train_or_Test_restart=True))
    while True:
        assert time.monotonic() - begun < 10800 and shutil.disk_usage(nas).free > 24 * 1024 ** 3
        try:
            raw = cp.read_bytes()
            catalog = json.loads(raw)
            assert catalog['kind'] == 'actual_Classic_cap24_stopped_model_original_matrix_real_threshold_confirmation_complete_primary'
            break
        except (FileNotFoundError, json.JSONDecodeError):
            time.sleep(15)
    ref = dict(relative_path=str(cp.relative_to(nas)), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    before = _source_snapshot(source, 'feb18fe2f17bc4616938a0187b848607ed58a7dc')
    write(out / 'source-before.json', before)
    assert shutil.disk_usage(nas).free > 24 * 1024 ** 3 + catalog['expanded_bytes'] * 2
    package = out / 'package'
    package.mkdir()
    for name in ['bundle.json', 'primary.tar.xz']:
        shutil.copyfile(resolve(catalog['objects'][name], nas), package / name)
    restoration = restore_native_bundle(package / 'bundle.json', out / 'restored', compatibility=ALIAS_ADAPTER)
    assert restoration['archive_members_verified'] == catalog['members']
    write(out / 'restoration.json', restoration)
    root = out / 'restored'
    assert load(root / 'publisher/source-before.json') == load(root / 'publisher/source-after.json')
    phases = []
    for role in ['conversion', 'baseline', 'threshold', 'confirmation']:
        rows = load(root / role / 'process/loaded-files.json')
        assert rows
        for r in rows:
            data = (root / 'actual-native-loaded-bytes' / r['sha256']).read_bytes()
            assert (len(data), hashlib.sha256(data).hexdigest()) == (r['size'], r['sha256'])
        phases.append(dict(role=role, files=len(rows), actual_bytes_verified=True))
    control_rows = []
    for row in catalog['analysis']['controls']:
        role = row['role']
        scratch = out / (role + '-controls.git')
        subprocess.run(['git', 'init', '--bare', str(scratch)], check=True, capture_output=True)
        subprocess.run(['git', '-C', str(scratch), 'fetch', str(root / 'control-bundles' / (role + '.bundle')), 'HEAD:refs/heads/verified'], check=True, capture_output=True)
        assert subprocess.check_output(['git', '-C', str(scratch), 'rev-parse', 'verified']).decode().strip() == row['commit']
        names = subprocess.check_output(['git', '-C', str(scratch), 'ls-tree', '-r', '--name-only', 'verified']).decode().splitlines()
        for name in names:
            assert (root / 'controls' / role / name).read_bytes() == subprocess.check_output(['git', '-C', str(scratch), 'show', 'verified:' + name])
        control_rows.append(dict(role=role, commit=row['commit'], files=len(names), bytes_verified=True))
    cases = []
    events = []
    audits = []
    for role in ['baseline', 'confirmation']:
        native = root / role / 'native'
        job = load(native / 'job.json')
        model = job['source_model_data']
        audit = audit_execution('physical-model-evaluate', native, job, (model,))
        assert audit['frozen_model_verified'] and len(audit['metrics']['trials']) == 8
        write(out / (role + '-native-audit.json'), audit)
        audits.append(dict(role=role, counts=audit['metrics']['pooled_counts'], threshold=audit_physical_model_data(model, frozen=True)['effective_threshold'], model_revision=model['model_revision']))
        cases.append(dict(id=role, scale_group='cap24-' + role, title_mode='pattern', native_directory=str(native), bundle=file_record(package / 'bundle.json'), primary=catalog['objects']['primary.tar.xz'], primary_member_prefix=role + '/native', source_catalog=ref))
        for row in audit['metrics']['trials']:
            obs = load(native / ('trial-' + str(row['presentation_index']) + '.json'))
            assert len(obs['relative_stimulus_times']) == 4
            events.append(dict(role=role, index=row['presentation_index'], sample_id=row['sample_id'], label=obs['label'], classification=row['classification'], stimulus_times=obs['relative_stimulus_times'], spike_times=obs['relative_spike_times'], early_output=any((t < obs['relative_stimulus_times'][3] for t in obs['relative_spike_times']))))
    write(out / 'gallery-plan.json', dict(kind='timelearner_closed_physical_gallery_plan', schema_version=1, cases=cases))
    prepared = prepare(out / 'gallery-plan.json', out / 'figure-sources')
    assert prepared['observations'] == 16
    figures = render(out / 'figure-sources/sources.json', out / 'report')
    assert len(figures['figures']) == 16
    write(out / 'actual-events.json', events)
    write(out / 'analysis.json', dict(source_primary=ref, all_original_members_verified=catalog['members'], observations=16, rows=audits, events=events, loaded_file_sets=phases, controls=control_rows, full_native_audits_passed=True, frozen_models_verified=True, training_outcome='budget_exhausted', completed_boundary=False, certificate_transferred=False, same_matrix_calibration=True, new_Train=False, new_calibration=False, new_native_calculation=False, original_closed_ownership_not_reattested=True, PNG=32, SVG=32, visual_review_pending=True, scientific_verdict=None))
    assert _source_snapshot(source, 'feb18fe2f17bc4616938a0187b848607ed58a7dc') == before
    write(out / 'source-after.json', before)
    maps = loaded_process_files(os.getpid(), Path(sys.executable))
    write(out / 'reader-loaded-files.json', maps)
    folder = out / 'reader-loaded-bytes'
    folder.mkdir()
    for r in maps:
        assert file_record(Path(r['path'])) == r
        dest = folder / r['sha256']
        if not dest.exists():
            shutil.copyfile(r['path'], dest)
        assert (dest.stat().st_size, hashlib.sha256(dest.read_bytes()).hexdigest()) == (r['size'], r['sha256'])
    files = {p.relative_to(out).as_posix(): p for p in out.rglob('*') if p.is_file() and p.name != 'worker.log' and (not any((a in ['package', 'restored'] or a.endswith('.git') for a in p.relative_to(out).parts)))}
    for name in ['.gitattributes', 'worker.py']:
        files['controls/' + name] = c / name
    bundle = out / 'controls.bundle'
    subprocess.run(['git', '-C', str(c), 'bundle', 'create', str(bundle), 'HEAD'], check=True, capture_output=True)
    files['controls.bundle'] = bundle
    packed = create_native_bundle(files, out / 'evidence', dictionary_bytes=8 * 1024 ** 2, deduplicate_content=True)
    gallery = dict(kind='Classic_cap24_original16_complete_audited_gallery', schema_version=1, objects={n: store(out / 'evidence' / n, nas) for n in ['bundle.json', 'primary.tar.xz']}, members=len(packed['members']), source_primary=ref, rows=audits, events=events, PNG=32, SVG=32, visual_review_pending=True, independent_gallery_readback_pending=True, scientific_verdict=None)
    target = nas / 'experiments/2026-11-28/Classic-cap24-original16-gallery-fr723.json'
    assert not target.exists()
    raw = (json.dumps(gallery, indent=2) + '\n').encode()
    target.write_bytes(raw)
    assert target.read_bytes() == raw
    write(out / 'terminal.json', dict(execution='completed', validity='valid', catalog=dict(path=str(target), size=len(raw), sha256=hashlib.sha256(raw).hexdigest()), primary_members=catalog['members'], gallery_members=len(packed['members']), observations=16, PNG=32, SVG=32, rows=audits))
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc()))
    raise
