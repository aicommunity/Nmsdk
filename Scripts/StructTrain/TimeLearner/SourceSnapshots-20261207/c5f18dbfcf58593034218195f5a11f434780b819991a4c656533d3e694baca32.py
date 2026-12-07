from pathlib import Path
import ctypes, gzip, hashlib, json, os, shutil, subprocess, sys, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
q = json.loads((c / 'request.json').read_bytes())
out = Path(q['output'])
out.mkdir()
log = (out / 'worker.log').open('x', encoding='utf-8', buffering=1)
sys.stdout = log
sys.stderr = log
sys.path.insert(0, q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
import importlib.util

def write(p, v):
    with p.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(v, f, indent=2, allow_nan=False)
        f.write('\n')
try:
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.GetProcessTimes.argtypes = [ctypes.c_void_p] + [ctypes.POINTER(ctypes.c_ulonglong)] * 4
    times = [ctypes.c_ulonglong() for _ in range(4)]
    assert k.GetProcessTimes(k.GetCurrentProcess(), *[ctypes.byref(v) for v in times])
    write(out / 'owner.json', dict(pid=os.getpid(), creation_filetime=str(times[0].value), executable=sys.executable))
    seed = c
    c = out / 'frozen-controls'
    c.mkdir()
    for n in ['.gitattributes', 'worker.py', 'request.json', 'dispatch-command.txt']:
        (c / n).write_bytes((seed / n).read_bytes())
    for args in [['init', '-b', 'codex/windows27-primary-archive'], ['config', 'user.name', 'TimeLearner worker'], ['config', 'user.email', 'timelearner@localhost'], ['config', 'gc.auto', '0'], ['config', 'maintenance.auto', 'false'], ['add', '.'], ['commit', '-qm', 'Freeze archive controls under actual background user before verifying original Windows14 results']]:
        subprocess.run(['git', '-C', str(c), *args], check=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    write(out / 'owned-controls.json', dict(seed=str(seed), path=str(c), commit=subprocess.check_output(['git', '-C', str(c), 'rev-parse', 'HEAD'], creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()))
    before = _source_snapshot(Path(q['actor']), q['actor_commit'])
    write(out / 'source-before.json', before)
    assert shutil.disk_usage(out).free > 16 * 1024 ** 3
    native = Path(q['native'])
    audit = Path(q['audit'])
    runtime = Path(q['runtime'])
    sdk = Path(q['sdk'])
    terminal = json.loads((native / 'terminal.json').read_bytes())
    gate = json.loads((native / 'gate-result.json').read_bytes())
    assert terminal['native_checks_passed'] is True and gate['validity'] == 'valid' and (gate['assertion_status'] == 'passed') and (gate['inventory']['observed'] == 27) and (gate['inventory']['expected'] == 27) and (gate['inventory']['failed_test_ids'] == [])
    spec = importlib.util.spec_from_file_location('production_closed_audit', Path(q['actor']) / 'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    helper.BASE = Path(q['worker_root'])
    kernel = helper.verify_original_kernel(json.loads((native / 'native-gate/process/owned-process.json').read_bytes()))
    write(out / 'native-kernel-closure.json', kernel)
    proof = json.loads((audit / 'audit.json').read_bytes())
    assert source_closure(sdk) == proof['source_closure']
    build_spec = importlib.util.spec_from_file_location('production_sdk_inventory', sdk / 'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/sdk-build.py')
    sdk_helper = importlib.util.module_from_spec(build_spec)
    build_spec.loader.exec_module(sdk_helper)
    with gzip.open(audit / 'runtime-files.json.gz', 'rb') as f:
        inventory = json.load(f)
    assert sdk_helper.inventory(runtime) == inventory
    files = {}
    for role, root in [('native27', native), ('closed-audit', audit), ('full-runtime', runtime)]:
        for p in root.rglob('*'):
            assert not p.is_symlink() and (not p.is_junction())
            if p.is_file():
                files[role + '/' + p.relative_to(root).as_posix()] = p
    for p in Path(q['parent_output']).iterdir():
        if p.is_file():
            files['coordinator/' + p.name] = p
    loaded = json.loads((native / 'native-gate/process/loaded-files.json').read_bytes())
    for row in loaded:
        p = Path(row['path'])
        assert file_record(p) == row
        files['actual-native-loaded-bytes/' + row['sha256']] = p
    for role, path in [('postbuild27', Path(q['prior_controls'])), ('archive27', c)]:
        for name in subprocess.check_output(['git', '-C', str(path), 'ls-tree', '-r', '--name-only', 'HEAD'], creationflags=subprocess.CREATE_NO_WINDOW).decode().splitlines():
            assert (path / name).read_bytes() == subprocess.check_output(['git', '-C', str(path), 'cat-file', 'blob', 'HEAD:' + name], creationflags=subprocess.CREATE_NO_WINDOW)
            files['controls/' + role + '/' + name] = path / name
        p = out / (role + '.bundle')
        subprocess.run(['git', '-C', str(path), 'bundle', 'create', str(p), 'HEAD'], check=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        subprocess.run(['git', '-C', str(path), 'bundle', 'verify', str(p)], check=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        files['control-bundles/' + role + '.bundle'] = p
    write(out / 'source-after.json', _source_snapshot(Path(q['actor']), q['actor_commit']))
    assert json.loads((out / 'source-after.json').read_bytes()) == before
    assert source_closure(sdk) == proof['source_closure'] and sdk_helper.inventory(runtime) == inventory
    for name in ['owner.json', 'source-before.json', 'source-after.json', 'native-kernel-closure.json']:
        files['archive/' + name] = out / name
    size = sum((p.stat().st_size for p in files.values()))
    assert size < q['maximum_expanded_bytes']
    write(out / 'archive-preflight.json', dict(members=len(files), expanded_bytes=size, maximum_expanded_bytes=q['maximum_expanded_bytes']))
    packed = create_native_bundle(files, out / 'packed', dictionary_bytes=8 * 1024 ** 2, deduplicate_content=True)
    write(out / 'terminal.json', dict(execution='completed', validity='valid', members=len(packed['members']), expanded_bytes=size, objects={name: file_record(out / 'packed' / name) for name in ['bundle.json', 'primary.tar.xz']}, actual_native_loaded_files=len(loaded), complete_runtime_files=len(inventory), native_cases=27, original_build_accepted=True, original_build_outcome_unchanged=True, scientific_worker_admitted=False, new_Train=False, scientific_verdict=None))
    storage = {}
    for label, path in [('Y', 'Y:/'), ('UNC', '//10.245.1.15/E/Nmsdk-StructTrainExpData')]:
        p = Path(path)
        storage[label] = dict(path=path, accessible=p.exists())
        if label == 'UNC' and p.exists():
            m = json.loads((p / 'data.root.json').read_bytes())
            assert m['storage_id'] == '53aa6baa-14da-4688-b16c-7bbd52b8dae3'
            trial = p / 'probes' / ('windows-' + q['host'] + '-' + q['attempt'] + '.json')
            write(trial, dict(storage_id=m['storage_id'], host=q['host'], attempt=q['attempt'], access='actual TaskUser write/read'))
            assert json.loads(trial.read_bytes())['attempt'] == q['attempt']
            storage[label].update(storage_id=m['storage_id'], write_read_verified=True, free_bytes=shutil.disk_usage(p).free)
    write(out / 'disk2tb-background-access.json', storage)
    from Scripts.StructTrain.TimeLearner.external_archive import store
    nas = Path(q['archive_root'])
    marker = json.loads((nas / 'archive.root.json').read_bytes())
    assert marker['authoritative_root'] == '/media/user/Data/Nmsdk-StructTrainExpArchive'
    assert shutil.disk_usage(nas).free > 16 * 1024 ** 3 + sum(((out / 'packed' / name).stat().st_size for name in ['bundle.json', 'primary.tar.xz']))
    catalog = dict(kind='timelearner_windows_native27_full_primary_catalog', schema_version=1, host=q['host'], source_commit=q['actor_commit'], source_closure=proof['source_closure'], objects={name: store(out / 'packed' / name, nas) for name in ['bundle.json', 'primary.tar.xz']}, members=len(packed['members']), expanded_bytes=size, actual_native_loaded_files=len(loaded), complete_runtime_files=len(inventory), native_cases=27, portable_saved_model_cycles=3, original_build_accepted=True, original_build_outcome_unchanged=True, independent_reader_pending=True, scientific_worker_admitted=False, new_Train=False, scientific_verdict=None)
    write(out / 'catalog.json', catalog)
    path = nas / q['catalog']
    assert not path.exists()
    write(path, catalog)
    write(out / 'publication.json', dict(execution='completed', validity='valid', catalog=store(path, nas), catalog_path=str(path), independent_reader_pending=True, scientific_verdict=None))
except BaseException as error:
    write(out / 'failure.json', dict(error=str(error), traceback=traceback.format_exc(), scientific_verdict=None))
    raise
