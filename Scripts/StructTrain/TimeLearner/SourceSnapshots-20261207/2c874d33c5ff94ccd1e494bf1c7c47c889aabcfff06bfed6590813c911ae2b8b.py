from pathlib import Path
import datetime, gzip, hashlib, json, math, os, shutil, subprocess, sys, tarfile, traceback, xml.etree.ElementTree as ET
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
q = json.loads((c / 'request.json').read_bytes())
out = Path(q['output'])
out.mkdir()
log = (out / 'worker.log').open('x', buffering=1)
sys.stdout = log
sys.stderr = log
sys.path.insert(0, q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record, loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_pipeline_archive
from Scripts.StructTrain.TimeLearner.external_archive import store

def write(p, v):
    with p.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(v, f, indent=2, allow_nan=False)
        f.write('\n')

def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1024 ** 2), b''):
            h.update(b)
    return h.hexdigest()

def git(p, *a):
    r = subprocess.run(['git', '-C', str(p), '-c', 'gc.auto=0', *a], capture_output=True, timeout=60)
    assert r.returncode == 0, r.stderr.decode(errors='replace')
    return r.stdout
try:
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    import time
    wait_owner = q['wait_for_owner']

    def previous_live():
        try:
            s = Path('/proc', str(wait_owner['pid']), 'stat').read_text().rsplit(')', 1)[1].split()
            return s[19] == str(wait_owner['start_ticks']) and s[0] not in ('Z', 'X') and (Path('/proc/sys/kernel/random/boot_id').read_text().strip() == wait_owner['boot_id'])
        except FileNotFoundError:
            return False
    write(out / 'waiting-for-owner.json', dict(owner=wait_owner, reason='serialize useful independent archive readers; no model jobs are repeated'))
    started = time.monotonic()
    while previous_live():
        assert time.monotonic() - started < 7200, 'previous_reader_wait_budget_exhausted'
        time.sleep(15)
    write(out / 'analysis-started.json', dict(previous_owner_closed=True))
    assert shutil.disk_usage(out).free > q['minimum_free_bytes'] + q['maximum_output_bytes']
    before = _source_snapshot(Path(q['actor']), q['actor_commit'])
    write(out / 'source-before.json', before)
    nas = Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
    assert json.loads((nas / 'archive.root.json').read_bytes())['authoritative_root'] == '/media/user/Data/Nmsdk-StructTrainExpArchive'
    catalog = nas / q['catalog_relative']
    assert digest(catalog) == q['catalog_sha256']
    cat = json.loads(catalog.read_bytes())
    refs = cat['objects']
    bundle = json.loads((nas / refs['bundle.json']['object']).read_bytes())
    archive = nas / refs['primary.tar.xz']['object']
    assert (len(bundle['members']), bundle['expanded_bytes']) == (180, 1683200210)
    from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
    cache_parent = nas / 'cache/timelearner'
    cache_parent.mkdir(parents=True, exist_ok=True)
    cache = cache_parent / 'Win14-native18-reader-fr1028'
    assert not cache.exists() and shutil.disk_usage(cache_parent).free > 32 * 1024 ** 3 + bundle['expanded_bytes']
    write(out / 'temporary-cache-declaration.json', dict(path=str(cache), maximum_bytes=2 * 1024 ** 3, source_archive_unchanged=True, role='derived production restore cache removed after successful readback'))
    staged = out / 'staged-bundle'
    staged.mkdir()
    (staged / 'bundle.json').write_bytes((nas / refs['bundle.json']['object']).read_bytes())
    (staged / 'primary.tar.xz').symlink_to(archive)
    proof = restore_native_bundle(staged / 'bundle.json', cache)
    assert proof['archive_members_verified'] == 180 and proof['retained_regular_files'] == 180 and (proof['compatibility'] is None) and (proof['source_archive_modified'] is False)
    write(out / 'native-bundle-restoration-proof.json', proof)
    wanted = {n for n in bundle['members'] if n.startswith(('controls/', 'control-bundles/')) or (n.startswith(('native18/', 'closed-audit/', 'archive/')) and n.endswith(('.json', '.json.gz', '.xml')))}
    assert all((bundle['members'][n]['bytes'] <= 16 * 1024 ** 2 for n in wanted))
    raw = {}
    for n in wanted:
        b = (cache / n).read_bytes()
        assert (len(b), hashlib.sha256(b).hexdigest()) == (bundle['members'][n]['bytes'], bundle['members'][n]['sha256'])
        raw[n] = b
    documents = {n: json.loads(gzip.decompress(b) if n.endswith('.gz') else b) for n, b in raw.items() if n.endswith(('.json', '.json.gz'))}
    gate = documents['native18/gate-result.json']
    assert gate['validity'] == 'valid' and gate['assertion_status'] == 'passed' and (gate['inventory']['expected'] == 18) and (gate['inventory']['observed'] == 18) and (gate['inventory']['failed_test_ids'] == [])
    junit = ET.fromstring(raw['native18/native-gate/native.xml'])
    cases = list(junit.iter('testcase'))
    ids = {x.attrib['classname'] + '/' + x.attrib['name'] for x in cases}
    assert len(cases) == 18 and ids == set(q['expected_test_ids'])
    assert all((x.find('failure') is None and x.find('error') is None and (x.find('skipped') is None) for x in cases))
    runtime = documents['closed-audit/runtime-files.json.gz']
    assert len(runtime) == 62
    for n, r in runtime.items():
        assert bundle['members']['full-runtime/' + n] == r
    loaded = documents['native18/native-gate/process/loaded-files.json']
    assert len(loaded) == 49
    for r in loaded:
        assert bundle['members']['actual-native-loaded-bytes/' + r['sha256']] == dict(bytes=r['size'], sha256=r['sha256'])
    audit = documents['closed-audit/audit.json']
    assert audit['original_build_accepted'] is True
    assert documents['closed-audit/terminal.json']['audit_passed'] is True
    assert documents['archive/source-before.json'] == documents['archive/source-after.json']
    waves = []
    for f in [2000, 20000]:
        for cycle in range(3):
            name = f'native18/native-gate/native/image-rest-response-{f}-cycle-{cycle}.json'
            w = documents[name]
            assert (w['frequency_hz'], w['cycle']) == (f, cycle)
            for key in ['inputs', 'clock', 'channel_response', 'soma_response']:
                a = w['source_' + key]
                assert a == w['imported_' + key] and len(a) == f // 10 and all((type(v) in (int, float) and math.isfinite(v) for v in a))
            times = w['source_clock']
            assert all((abs(v - i / f) <= 1e-12 for i, v in enumerate(times)))
            assert all((v == (1.0 if 0.005 <= i / f < 0.006 else 0.0) for i, v in enumerate(w['source_inputs'])))
            peak = max(map(abs, w['source_soma_response']))
            assert peak > 0
            waves.append(dict(frequency_hz=f, cycle=cycle, samples=len(times), soma_peak=peak, source_imported_all_four_arrays_equal=True))
    write(out / 'six-independent-response-comparisons.json', waves)
    controls = []
    bundled = out / 'control-bundles'
    bundled.mkdir()
    for name, b in raw.items():
        if not name.startswith('control-bundles/'):
            continue
        role = Path(name).stem
        f = bundled / Path(name).name
        f.write_bytes(b)
        repo = out / ('git-' + role)
        repo.mkdir()
        git(repo, 'init', '--bare')
        git(repo, 'bundle', 'verify', str(f))
        git(repo, 'fetch', str(f), 'HEAD:refs/heads/verified')
        git(repo, 'fsck', '--strict', '--no-reflogs')
        head = git(repo, 'rev-parse', 'refs/heads/verified').decode().strip()
        count = 0
        for fn in git(repo, 'ls-tree', '-r', '--name-only', head).decode().splitlines():
            assert git(repo, 'cat-file', 'blob', head + ':' + fn) == raw['controls/' + role + '/' + fn]
            count += 1
        controls.append(dict(role=role, commit=head, tracked_files_compared=count))
    assert len(controls) == 2
    assert _source_snapshot(Path(q['actor']), q['actor_commit']) == before
    write(out / 'source-after.json', before)
    report = dict(execution='completed', validity='valid', primary_catalog_sha256=q['catalog_sha256'], archive_members_verified=180, expanded_bytes_verified=1683200210, actual_native_cases_verified=18, JUnit_exact_case_set=True, all_cases_passed_without_skips=True, actual_loaded_library_bytes_verified=49, complete_runtime_files_verified=62, six_response_pairs=waves, control_Git_bundles=controls, original_build_outcome_unchanged=True, subsequent_strict_audit_passed=True, source_imported_nonzero_response_arrays_verified=True, three_DATA_fixture_cases_not_included=True, scientific_worker_admitted=False, new_native_execution=False, new_Train=False, scientific_verdict=None)
    assert cache.name == 'Win14-native18-reader-fr1028' and cache.parent.resolve() == cache_parent.resolve() and cache.resolve().is_relative_to((nas / 'cache/timelearner').resolve())
    shutil.rmtree(cache)
    assert not cache.exists()
    report['temporary_restore_cache_removed_after_verified_readback'] = True
    write(out / 'report.json', report)
    files = {n: out / n for n in ['owner.json', 'source-before.json', 'source-after.json', 'native-bundle-restoration-proof.json', 'six-independent-response-comparisons.json', 'report.json']}
    files['worker.py'] = c / 'worker.py'
    files['request.json'] = c / 'request.json'
    cb = out / 'reader-controls.bundle'
    subprocess.run(['git', '-C', str(c), 'bundle', 'create', str(cb), 'HEAD'], capture_output=True, check=True)
    files['reader-controls.bundle'] = cb
    from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
    packed = create_native_bundle(files, out / 'packed', dictionary_bytes=8 * 1024 ** 2, deduplicate_content=True)
    objects = {n: store(out / 'packed' / n, nas) for n in ['bundle.json', 'primary.tar.xz']}
    catalog = dict(kind='independent_Windows14_native18_archive_readback', schema_version=1, source_catalog=cat, source_catalog_sha256=q['catalog_sha256'], report=report, objects=objects, actor_commit=q['actor_commit'], new_native_execution=False, scientific_verdict=None)
    cp = nas / 'experiments/2026-11-28/Elder-Win14-native18-primary-reader-fr1028.json'
    assert not cp.exists()
    write(cp, catalog)
    ref = store(cp, nas)
    write(out / 'terminal.json', dict(execution='completed', validity='valid', catalog_reference=ref, archive_members_verified=180, native_cases=18, six_response_pairs_verified=True, new_native_execution=False, scientific_verdict=None))
except BaseException as error:
    write(out / 'failure.json', dict(error=str(error), traceback=traceback.format_exc(), scientific_verdict=None))
    raise
