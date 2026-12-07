from pathlib import Path
import gzip, hashlib, json, os, shutil, subprocess, sys, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
q = json.loads((c / 'request.json').read_bytes())
out = Path(q['output'])
out.mkdir()
log = (out / 'worker.log').open('x', buffering=1)
sys.stdout = log
sys.stderr = log
actor = Path(q['actor'])
sys.path.insert(0, str(actor))
from Scripts.StructTrain.TimeLearner.runtime import file_record, loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
registry = lease = None

def write(p, z):
    with p.open('x', encoding='utf-8') as f:
        json.dump(z, f, indent=2, allow_nan=False)
        f.write('\n')
try:
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    before = _source_snapshot(actor, q['actor_commit'])
    write(out / 'source-before.json', before)
    assert shutil.disk_usage(out).free > 4 * 1024 ** 3 + 256 * 1024 ** 2
    registry = Reservations.open_existing(Path('/home/user/timelearner-refactor/resource-reservations.sqlite3'))
    lease = registry.reserve('Elder-measured-tolerance-render-fr980', [dict(path=str(p), access=a) for p, a in [(actor, 'read'), (c, 'read'), (out, 'write')]], ttl_seconds=1800, demands=dict(slots=1, memory_bytes=512 * 1024 ** 2, disk_bytes=256 * 1024 ** 2))
    write(out / 'reservation.json', lease)
    nas = Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
    assert json.loads((nas / 'archive.root.json').read_bytes())['authoritative_root'] == '/media/user/Data/Nmsdk-StructTrainExpArchive'
    source = nas / 'operations/timelearner/tolerance-figure-fixtures-fr976'
    raw = (source / 'manifest.json').read_bytes()
    assert (len(raw), hashlib.sha256(raw).hexdigest()) == (2696, '0466432cf72993cc06dacadc7e28e60331b18e242e6d0d11e0b68552e0124ef8')
    manifest = json.loads(raw)
    primary = out / 'original-primary'
    primary.mkdir()
    write(out / 'source-input-manifest.json', manifest)
    for name, r in manifest.items():
        assert Path(name).name == name
        packed = (source / r['stored_name']).read_bytes()
        assert (len(packed), hashlib.sha256(packed).hexdigest()) == (r['compressed_bytes'], r['compressed_sha256'])
        data = gzip.decompress(packed)
        assert (len(data), hashlib.sha256(data).hexdigest()) == (r['bytes'], r['sha256'])
        (primary / name).write_bytes(data)
    results = out / 'rendered-cases'
    results.mkdir()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', MPLBACKEND='Agg', MPLCONFIGDIR=str(out / 'matplotlib-cache'), TIMELEARNER_MEASURED_TOLERANCE_PRIMARY=str(primary), TIMELEARNER_MEASURED_TOLERANCE_OUTPUT=str(results))
    command = [sys.executable, '-B', '-m', 'unittest', '-v', 'Scripts.StructTrain.TimeLearner.tests.test_measured_figure_tolerance_primary']
    with (out / 'tests.log').open('xb') as stream:
        r = subprocess.run(command, cwd=actor, env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=1200)
    write(out / 'test-result.json', dict(command=command, returncode=r.returncode, expected_cases=13, fixture_mutations_are_not_scientific_results=True, new_Train=False))
    assert _source_snapshot(actor, q['actor_commit']) == before
    write(out / 'source-after.json', before)
    for name, r0 in manifest.items():
        r1 = file_record(primary / name)
        assert (r1['size'], r1['sha256']) == (r0['bytes'], r0['sha256'])
    files = {p.relative_to(out).as_posix(): p for p in out.rglob('*') if p.is_file() and p.name != 'worker.log' and ('matplotlib-cache' not in p.parts)}
    loaded = loaded_process_files(os.getpid(), Path(sys.executable))
    write(out / 'reader-loaded-files.json', loaded)
    files['reader-loaded-files.json'] = out / 'reader-loaded-files.json'
    for row in loaded:
        p = Path(row['path'])
        assert file_record(p) == row
        files['actual-reader-loaded-bytes/' + row['sha256']] = p
    for name in subprocess.check_output(['git', '-C', str(c), 'ls-tree', '-r', '--name-only', 'HEAD']).decode().splitlines():
        assert (c / name).read_bytes() == subprocess.check_output(['git', '-C', str(c), 'show', 'HEAD:' + name])
        files['controls/' + name] = c / name
    bundle = out / 'controls.bundle'
    subprocess.run(['git', '-C', str(c), 'bundle', 'create', str(bundle), 'HEAD'], check=True, capture_output=True)
    files['controls.bundle'] = bundle
    create_native_bundle(files, out / 'packed', dictionary_bytes=8 * 1024 ** 2, deduplicate_content=True)
    catalog = dict(kind='actual_primary_measured_tolerance_renderer_regression', schema_version=1, objects={n: store(out / 'packed' / n, nas) for n in ['bundle.json', 'primary.tar.xz']}, source_commit=q['actor_commit'], test_returncode=r.returncode, expected_cases=13, fixture_mutations_are_not_scientific_results=True, visual_acceptance_complete=False, new_Train=False, scientific_verdict=None)
    local = out / 'catalog.json'
    write(local, catalog)
    ref = store(local, nas)
    target = nas / 'experiments/2026-11-28/Elder-measured-tolerance-render-fr980.json'
    assert not target.exists()
    target.write_bytes(local.read_bytes())
    write(out / 'terminal.json', dict(execution='completed', validity='valid', tests_passed=r.returncode == 0, catalog_reference=ref, expected_cases=13, visual_acceptance_complete=False, new_Train=False, scientific_verdict=None))
except BaseException as error:
    write(out / 'failure.json', dict(error=str(error), traceback=traceback.format_exc(), scientific_verdict=None))
    raise
finally:
    if lease is not None:
        registry.release(lease['token'], note='Actual primary renderer tests and synthetic rejection mutations complete; no model run')
