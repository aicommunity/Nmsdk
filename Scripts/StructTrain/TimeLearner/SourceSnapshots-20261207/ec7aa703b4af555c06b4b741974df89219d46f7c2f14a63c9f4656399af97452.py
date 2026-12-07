from pathlib import Path
import datetime, hashlib, json, os, shutil, subprocess, sys, traceback, xml.etree.ElementTree as ET
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
q = json.loads((c / 'request.json').read_bytes())
source = Path(q['source'])
sys.path.insert(0, str(source))
from Scripts.StructTrain.TimeLearner.external_archive import resolve, store
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle, create_native_bundle, ALIAS_ADAPTER
from Scripts.StructTrain.TimeLearner.runtime import file_record, loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.training_search_report import analyze_search_history
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
out = Path('/home/user/Nmsdk-experiments/Branch-Rs-native12-independent-fr811')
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

def loaded_bytes(root, path, folder):
    rows = load(root / path)
    assert rows
    for record in rows:
        f = root / folder / record['sha256']
        assert f.is_file() and f.stat().st_size == record['size']
        assert hashlib.sha256(f.read_bytes()).hexdigest() == record['sha256']
    return len(rows)
try:
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    nas = Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
    assert load(nas / 'archive.root.json')['authoritative_root'] == '/media/user/Data/Nmsdk-StructTrainExpArchive'
    assert shutil.disk_usage(out).free > 40 * 1024 ** 3
    before = _source_snapshot(source, q['source_commit'])
    write(out / 'source-before.json', before)
    registry = Reservations.open_existing(Path('/home/user/timelearner-refactor/resource-reservations.sqlite3'))
    lease = registry.reserve('Branch-Rs-native12-independent-fr811', [dict(path=str(p), access=a) for p, a in [(source, 'read'), (c, 'read'), (out, 'write')]], ttl_seconds=7200, demands=dict(slots=1, memory_bytes=8 * 1024 ** 3, disk_bytes=4 * 1024 ** 3))
    write(out / 'reservation.json', lease)
    catalogs = {}
    restored = {}
    proofs = {}
    for role, ref in q['catalogs'].items():
        b = (nas / ref['relative_path']).read_bytes()
        assert (len(b), hashlib.sha256(b).hexdigest()) == (ref['bytes'], ref['sha256'])
        cat = json.loads(b)
        catalogs[role] = cat
        package = out / (role + '-package')
        package.mkdir()
        for name in ['bundle.json', 'primary.tar.xz']:
            shutil.copyfile(resolve(cat['objects'][name], nas), package / name)
        proof = restore_native_bundle(package / 'bundle.json', out / role, compatibility=ALIAS_ADAPTER)
        assert proof['archive_members_verified'] == cat['members']
        write(out / (role + '-restoration.json'), proof)
        restored[role] = out / role
        proofs[role] = proof
        write(out / 'progress.json', dict(restored=list(restored), members=sum((catalogs[x]['members'] for x in restored))))
    branch = restored['Branch']
    cat = catalogs['Branch']
    assert cat['members'] == 1691 and len(proofs['Branch']['omitted_redundant_aliases']) == 3
    old = load(branch / 'analysis23/search-history.json')
    current = analyze_search_history(branch / 'training/train/run-manifest.json')
    locations = {}
    for name in ['source_manifest', 'source_summary']:
        assert (current[name]['bytes'], current[name]['sha256']) == (old[name]['bytes'], old[name]['sha256'])
        locations[name] = dict(original=old[name]['source_path'], restored=current[name]['source_path'])
        current[name]['source_path'] = old[name]['source_path']
    assert current == old and current['native_execution_attested'] is False
    tests = load(branch / 'analysis23/tests.json')
    assert (tests['tests'], tests['failures'], tests['errors'], tests['skipped']) == (23, 0, 0, 0)
    assert load(branch / 'analysis23/analysis-summary.json') == cat['analysis_summary']
    assert current['outcome'] == 'budget_exhausted' and current['reason'] == 'maximum_sweeps_exhausted' and (not current['producer_reported_fresh_all_input_verification'])
    native_sets = {phase: loaded_bytes(branch, 'training/' + phase + '/process/loaded-files.json', 'training/actual-native-loaded-bytes') for phase in ['preflight', 'factor-preflight', 'train']}
    for role in ['before', 'after']:
        loaded_bytes(branch, 'training/' + role + '-loaded-files.json', 'training/actual-reader-loaded-bytes')
    for row in cat['controls']:
        role = row['role']
        bare = out / (role + '-controls.git')
        subprocess.run(['git', 'init', '--bare', str(bare)], capture_output=True, check=True)
        subprocess.run(['git', '-C', str(bare), 'fetch', str(branch / 'control-bundles' / (role + '.bundle')), 'HEAD:refs/heads/verified'], capture_output=True, check=True)
        assert git(bare, 'rev-parse', 'verified').decode().strip() == row['commit']
        for name in git(bare, 'ls-tree', '-r', '--name-only', 'verified').decode().splitlines():
            assert (branch / 'controls' / role / name).read_bytes() == git(bare, 'show', 'verified:' + name)
    native = restored['native12']
    analysis = load(native / 'analysis.json')
    gate = analysis['gate_result']
    assert gate['assertion_status'] == 'passed' and gate['inventory']['observed'] == 12 and (not gate['inventory']['failed_test_ids'])
    xml = ET.parse(native / 'native-gate/native.xml').getroot()
    cases = list(xml.iter('testcase'))
    assert len(cases) == 12
    assert sorted((x.attrib['classname'] + '.' + x.attrib['name'] for x in cases)) == sorted(analysis['expected_test_ids']) and (not any((list(x.iter('failure')) or list(x.iter('error')) or list(x.iter('skipped')) for x in cases)))
    import math

    def scalars(value):
        if type(value) is list:
            for item in value:
                yield from scalars(item)
        else:
            assert type(value) in (int, float) and math.isfinite(value)
            yield value
    roundtrips = []
    for hz in [2000, 20000]:
        for cycle in range(3):
            matches = list(native.rglob('image-rest-response-' + str(hz) + '-cycle-' + str(cycle) + '.json'))
            assert len(matches) == 1
            raw = matches[0].read_bytes()
            data = json.loads(raw)
            assert data['frequency_hz'] == hz and data['cycle'] == cycle
            for field in ['inputs', 'clock', 'channel_response', 'soma_response']:
                left = data['source_' + field]
                right = data['imported_' + field]
                assert type(left) is list and left and (left == right)
                list(scalars(left))
            assert max((abs(x) for x in scalars(data['source_soma_response']))) > 0
            roundtrips.append(dict(frequency_hz=hz, cycle=cycle, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), all_saved_input_clock_channel_soma_arrays_equal=True, source_soma_nonzero=True, full_archive_equality_asserted_in_bound_native_JUnit=True, raw_full_archive_pairs_not_emitted_on_PASS=True))
    native_loaded = loaded_bytes(native, 'native-gate/process/loaded-files.json', 'actual-native-loaded-bytes')
    result = dict(kind='independent_Branch_Rs_search_and_private_image_native12_acceptance', schema_version=1, UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(), source_catalogs=q['catalogs'], members={role: cat['members'] for role, cat in catalogs.items()}, all_members_verified=sum((cat['members'] for cat in catalogs.values())), Branch=dict(production_full_primary_audit_and_search_report_repeated=True, exact_report_equal_except_two_declared_source_locations=True, source_locations=locations, training_outcome=current['outcome'], reason=current['reason'], observed_candidates=cat['analysis_summary']['observed_candidates'], passed_server_tests=23, controls_verified=len(cat['controls']), native_loaded_sets=native_sets, archived_alias_bytes_verified_and_only3_redundant_derived_copies_omitted=True, fresh_training_completion_not_inferred=True, classification_performed=False), native12=dict(observed=12, passed=12, JUnit_independently_parsed=True, roundtrips=roundtrips, native_loaded_files=native_loaded, Windows_CSV_handle_behavior_NOT_proved=True), new_Train=False, new_native_calculation=False, whole_stage_accepted=False, scientific_verdict=None)
    write(out / 'analysis.json', result)
    assert _source_snapshot(source, q['source_commit']) == before
    write(out / 'source-after.json', before)
    loaded = loaded_process_files(os.getpid(), Path(sys.executable))
    write(out / 'acceptor-loaded-files.json', loaded)
    folder = out / 'acceptor-loaded-bytes'
    folder.mkdir()
    for record in loaded:
        f = Path(record['path'])
        assert file_record(f) == record
        target = folder / record['sha256']
        shutil.copyfile(f, target)
        assert file_record(target)['sha256'] == record['sha256']
    files = {f.relative_to(out).as_posix(): f for f in out.rglob('*') if f.is_file() and f.name != 'worker.log' and (not any((a in restored or a.endswith(('-package', '.git')) for a in f.relative_to(out).parts)))}
    for name in ['.gitattributes', 'worker.py', 'request.json']:
        files['controls/' + name] = c / name
    bundle = out / 'controls.bundle'
    subprocess.run(['git', '-C', str(c), 'bundle', 'create', str(bundle), 'HEAD'], capture_output=True, check=True)
    files['controls.bundle'] = bundle
    packed = create_native_bundle(files, out / 'evidence', dictionary_bytes=8 * 1024 ** 2, deduplicate_content=True)
    catalog = dict(kind=result['kind'] + '_evidence', schema_version=1, analysis=result, members=len(packed['members']), objects={name: store(out / 'evidence' / name, nas) for name in ['bundle.json', 'primary.tar.xz']}, controls_commit=git(c, 'rev-parse', 'HEAD').decode().strip())
    target = nas / 'experiments/2026-11-28/Branch-Rs-and-private-image-native12-independent-fr811.json'
    assert not target.exists()
    write(target, catalog)
    write(out / 'terminal.json', dict(execution='completed', validity='valid', catalog=file_record(target), catalog_reference=store(target, nas), all_primary_members_verified=result['all_members_verified'], Branch_search_report_repeated=True, native_tests_passed=12, new_Train=False))
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc()))
    raise
finally:
    if lease is not None:
        registry.release(lease['token'], note='Independent immutable Branch/native12 archive readback finishing')
