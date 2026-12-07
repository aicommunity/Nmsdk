from pathlib import Path
import argparse, ctypes, gzip, hashlib, importlib.util, json, os, subprocess, sys, traceback
sys.dont_write_bytecode = True
p = argparse.ArgumentParser()
p.add_argument('--controls', required=True)
seed = Path(p.parse_args().controls).resolve(strict=True)
q = json.loads((seed / 'request.json').read_bytes())
base = Path(q['worker_root'])
out = Path(q['output'])
out.mkdir()
log = (out / 'worker.log').open('x', encoding='utf8', buffering=1)
sys.stdout = log
sys.stderr = log

def write(path, value):
    with path.open('x', encoding='utf8', newline='\n') as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write('\n')

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def git(directory, *a):
    r = subprocess.run(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(directory), *a], capture_output=True, timeout=180, creationflags=subprocess.CREATE_NO_WINDOW)
    with (out / 'git-commands.jsonl').open('a', encoding='utf8') as f:
        f.write(json.dumps({'directory': str(directory), 'arguments': a, 'returncode': r.returncode, 'stderr': r.stderr.decode(errors='replace')[-1000:]}) + '\n')
    assert r.returncode == 0, (a, r.stderr.decode(errors='replace')[-1000:])
    return r.stdout

def progress(stage, **fields):
    tmp = out / 'progress.pending'
    write(tmp, {'stage': stage, **fields})
    os.replace(tmp, out / 'progress.json')

def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def run(stage, args, seconds):
    with (out / (stage + '-stdout.log')).open('xb') as stdout, (out / (stage + '-stderr.log')).open('xb') as stderr:
        r = subprocess.run([sys.executable.replace('pythonw.exe', 'python.exe'), '-B', '-X', 'utf8', *args], stdout=stdout, stderr=stderr, timeout=seconds, creationflags=subprocess.CREATE_NO_WINDOW)
    write(out / (stage + '-closed.json'), {'returncode': r.returncode})
    assert r.returncode == 0, stage + '_failed'
try:
    assert base == Path('D:/Projects/TimeLearnerWorker') and out.parent == base / 'jobs'
    sdk = Path(q['sdk'])
    runtime = Path(q['runtime'])
    original = Path(q['build_output'])
    sys.path.insert(0, str(sdk))
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
    api, k = _kernel()
    write(out / 'owner.json', {'pid': os.getpid(), **api.identity(k.GetCurrentProcess())})
    c = out / 'frozen-controls'
    c.mkdir()
    for name in ['.gitattributes', 'request.json', 'worker.py', 'dispatch-command.txt']:
        (c / name).write_bytes((seed / name).read_bytes())
    for relative, record in q['python_helpers'].items():
        source = seed / relative
        assert digest(source) == record['sha256'] and source.stat().st_size == record['bytes']
        target = c / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
    for a in [('init', '-b', 'codex/' + out.name), ('config', 'user.name', 'TimeLearner worker'), ('config', 'user.email', 'timelearner@localhost'), ('config', 'gc.auto', '0'), ('config', 'maintenance.auto', 'false'), ('add', '.'), ('commit', '-qm', 'Freeze Windows declared-window build recovery and exact native inventories under scheduled user')]:
        git(c, *a)
    write(out / 'controls.json', {'path': str(c), 'commit': git(c, 'rev-parse', 'HEAD').decode().strip()})
    profile = sdk / 'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
    audit_worker = c / 'python-gate/workers/windows-vs2026/audit-closed-build.py'
    checks = module(audit_worker, 'closed_build_audit_helpers')
    import unittest
    os.environ['TIMELEARNER_WINDOWS_SHORT_DEPENDENCIES'] = q['installed_dependencies']
    os.environ['TIMELEARNER_WINDOWS_SHORT_DEPENDENCIES_STATUS_SHA256'] = q['installed_status_sha256']
    test_module = module(c / 'python-gate/tests/test_windows_sdk_dependencies.py', 'actual_version3_dependency_checks')
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_module)
    test_result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    write(out / 'dependency-python-tests.json', {'testsRun': test_result.testsRun, 'errors': len(test_result.errors), 'failures': len(test_result.failures), 'skipped': len(test_result.skipped), 'actual_Windows_worker': True})
    assert test_result.testsRun == 9 and test_result.wasSuccessful() and (not test_result.skipped)
    original_spec = json.loads((original / 'specification.json').read_bytes())
    assert original_spec['source_commit'] == q['source_commit'] and original_spec['expected_source_files'] == q['source_files'] == 5278
    assert git(sdk, 'rev-parse', 'HEAD').decode().strip() == q['source_commit']
    for name, row in q['test_sources'].items():
        assert (sdk / name).stat().st_size == row['bytes'] and digest(sdk / name) == row['sha256'], name
    before_kernel = checks.verify_original_kernel(json.loads((original / 'build-process/owned-process.json').read_bytes()))
    write(out / 'original-build-kernel-closed.json', before_kernel)
    result = json.loads((original / 'build-result.json').read_bytes())
    terminal = json.loads((original / 'terminal.json').read_bytes())
    assert result['returncode'] == 0 and result['all_processes_closed'] and (result['execution'] == 'descendants_remaining') and (terminal['build_accepted'] is False)
    for name, row in q['expected_targets'].items():
        assert digest(runtime / name) == row['sha256'] and (runtime / name).stat().st_size == row['bytes']
    cache = {}
    for line in Path(q['cmake_cache']).read_text().splitlines():
        if line and (not line.startswith(('#', '//'))) and ('=' in line) and (':' in line.split('=', 1)[0]):
            key, value = line.split('=', 1)
            cache[key.split(':', 1)[0]] = value
    assert all((cache[name] == value for name, value in original_spec['additional_cache_definitions'].items()))
    assert Path(cache['NMSDK_DEPLOY_ROOT']) == runtime and Path(cache['NMSDK_RESOURCE_ROOT']) == sdk / 'Bin'
    write(out / 'cache-profile-verified.json', {'definitions': original_spec['additional_cache_definitions'], 'deploy_root': str(runtime), 'resource_root': str(sdk / 'Bin')})
    audit = out / 'audit'
    spec = {'kind': 'timelearner_closed_windows_build_audit', 'schema_version': 2, 'worker_root': str(base), 'worker_sha256': digest(audit_worker), 'source_root': str(sdk), 'original_build_output': str(original), 'runtime_root': str(runtime), 'installed_dependencies': original_spec['installed_dependencies'], 'dependency_layout': original_spec['dependency_layout'], 'output_root': str(audit), 'source_commit': q['source_commit'], 'namespace_git_blob': original_spec['namespace_git_blob'], 'expected_source_files': q['source_files'], 'original_records': {f.relative_to(original).as_posix(): digest(f) for f in original.rglob('*') if f.is_file()}, 'expected_targets': {n: v['sha256'] for n, v in q['expected_targets'].items()}}
    write(c / 'audit-specification.json', spec)
    git(c, 'add', 'audit-specification.json')
    git(c, 'commit', '-qm', 'Bind immutable completed compiler output and three native targets before independent closed-build audit')
    progress('closed-build-audit')
    run('audit', [str(audit_worker), '--specification', str(c / 'audit-specification.json'), '--worker-root', str(base)], 2100)
    proof = json.loads((audit / 'audit.json').read_bytes())
    assert json.loads((audit / 'terminal.json').read_bytes())['audit_passed'] is True
    assert proof['original_build_accepted'] is False and proof['compiled_tests_executed'] is False
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record, build_flags, runtime_content_identity, digest_json
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
    import Scripts.StructTrain.TimeLearner.windows_process as backend
    helper = module(profile / 'sdk-build.py', 'original_build_inventory')
    with gzip.open(audit / 'runtime-files.json.gz', 'rb') as f:
        inventory = json.load(f)
    source_before = _source_snapshot(sdk, q['source_commit'])
    write(out / 'native-source-before.json', source_before)
    stages = []
    for row in q['stages']:
        assert helper.inventory(runtime) == inventory and source_closure(sdk) == proof['source_closure']
        name = row['name']
        d = out / name
        d.mkdir()
        executable = runtime / row['executable']
        assert file_record(executable) == proof['targets'][row['executable']]
        flags = build_flags(Path(q['cmake_cache']))
        backend_record = file_record(Path(backend.__file__))
        flags.update(role='actual_declared_window_native_checks', windows_backend_sha256=backend_record['sha256'])
        manifest = {'schema_version': 2, 'windows_source_root': str(sdk), 'source_closure': proof['source_closure'], 'executable': file_record(executable), 'app_ini': file_record(runtime / 'NeuroModelerConsole.ini'), 'compiler': file_record(Path(flags['CMAKE_CXX_COMPILER'])), 'build_flags': flags, 'resolved_libraries': [file_record(runtime / f) for f in sorted(inventory) if f.lower().endswith('.dll')], 'loaded_process_files': None, 'windows_backend': backend_record, 'loader_environment': {key: os.environ.get(key) for key in ['PATH', 'QT_PLUGIN_PATH', 'QT_QPA_PLATFORM']}}
        manifest['runtime_identity'] = runtime_content_identity(manifest)
        manifest['runtime_fingerprint'] = digest_json(manifest['runtime_identity'])
        write(d / 'runtime.json', manifest)
        gate = {'kind': 'timelearner_native_test_gate', 'schema_version': 7, 'runtime_manifest': str(d / 'runtime.json'), 'source_root': str(sdk), 'expected_test_ids': row['expected_test_ids'], 'maximum_wall_seconds': row['maximum_wall_seconds'], 'asan_options': '', 'cooperative_runtime_capture': True, 'process_limits': {'memory_bytes': 8 * 1024 ** 3, 'maximum_processes': 64}, 'worker_lock': str(base / 'locks/worker.lock'), 'artifact_directories': {}}
        write(c / (name + '-gate.json'), gate)
        git(c, 'add', name + '-gate.json')
        git(c, 'commit', '-qm', 'Bind exact ' + name + ' actual C++ inventory before running its unchanged target')
        write(d / 'gate.json', gate)
        progress('native-gate', name=name, expected=len(row['expected_test_ids']))
        z = run_native_gate(d / 'gate.json', d / 'native-gate')
        write(d / 'gate-result.json', z)
        assert z['validity'] == 'valid' and z['assertion_status'] == 'passed' and (z['inventory']['observed'] == len(row['expected_test_ids'])), name
        assert helper.inventory(runtime) == inventory and source_closure(sdk) == proof['source_closure']
        stages.append({'name': name, 'observed': z['inventory']['observed'], 'result': file_record(d / 'gate-result.json')})
    assert _source_snapshot(sdk, q['source_commit']) == source_before
    assert all((digest(original / name) == sha for name, sha in spec['original_records'].items()))
    write(out / 'native-source-after.json', source_before)
    for name in git(c, 'ls-tree', '-r', '--name-only', 'HEAD').decode().splitlines():
        assert (c / name).read_bytes() == git(c, 'cat-file', 'blob', 'HEAD:' + name)
    write(out / 'terminal.json', {'execution': 'completed', 'validity': 'valid', 'source_files': q['source_files'], 'stages': stages, 'original_build_accepted': False, 'original_build_outcome_unchanged': True, 'closed_build_audit_passed': True, 'native_checks_passed': True, 'scientific_worker_admitted': False, 'new_Train': False, 'scientific_verdict': None})
except BaseException as error:
    write(out / 'failure.json', {'error': str(error), 'traceback': traceback.format_exc(), 'new_Train': False, 'scientific_verdict': None})
    raise
