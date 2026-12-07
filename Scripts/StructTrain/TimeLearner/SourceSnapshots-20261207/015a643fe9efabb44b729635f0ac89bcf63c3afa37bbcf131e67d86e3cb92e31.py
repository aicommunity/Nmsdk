from pathlib import Path
import ctypes, datetime, hashlib, json, os, shutil, subprocess, sys, time, traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent
q = json.loads((c / 'request.json').read_bytes())
base = Path(q['base'])
out = Path(q['preparation_output'])
out.mkdir()
log = (out / 'worker.log').open('x', encoding='utf-8', buffering=1)
sys.stdout = log
sys.stderr = log

def write(p, v):
    p.write_bytes((json.dumps(v, indent=2, allow_nan=False) + '\n').encode())

def digest(p):
    with p.open('rb') as s:
        return hashlib.file_digest(s, 'sha256').hexdigest()

def git(p, *args, raw=None, required=True):
    r = subprocess.run(['git', '-c', 'maintenance.auto=false', '-c', 'gc.auto=0', '-c', 'core.autocrlf=false', '-c', 'core.longpaths=true', '-C', str(p), *args], input=raw, capture_output=True, timeout=1500, creationflags=subprocess.CREATE_NO_WINDOW)
    with (out / 'git-commands.jsonl').open('a', encoding='utf-8') as f:
        f.write(json.dumps(dict(directory=str(p), arguments=args, returncode=r.returncode, stderr=r.stderr.decode(errors='replace')[-1200:])) + '\n')
    if required:
        assert r.returncode == 0, (args, r.stderr.decode(errors='replace')[-1200:])
    return r

def progress(stage, **v):
    p = out / 'progress.pending'
    p.write_bytes((json.dumps(dict(stage=stage, UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(), **v), indent=2) + '\n').encode())
    os.replace(p, out / 'progress.json')
try:
    assert base == Path('D:/Projects/TimeLearnerWorker') and base.resolve(strict=True) == base and (shutil.disk_usage(base).free > 68 * 1024 ** 3)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    kernel.GetProcessTimes.argtypes = [ctypes.c_void_p] + [ctypes.POINTER(ctypes.c_ulonglong)] * 4
    times = [ctypes.c_ulonglong() for _ in range(4)]
    assert kernel.GetProcessTimes(kernel.GetCurrentProcess(), *[ctypes.byref(v) for v in times])
    write(out / 'owner.json', dict(pid=os.getpid(), executable=sys.executable, creation_filetime=str(times[0].value)))
    os.environ['GIT_TERMINAL_PROMPT'] = '0'
    os.environ['GCM_INTERACTIVE'] = 'Never'
    old = Path(q['old_sdk'])
    sdk = Path(q['sdk'])
    assert not sdk.exists()
    inventory = json.loads((c / 'origin-inventory.json').read_bytes())
    rows = inventory['repositories']
    assert len(rows) == 8
    scopes = [c, sdk, *[old if row['relative'] == 'root' else old / row['relative'] for row in rows], *[sdk / row['relative'] for row in rows if row['relative'] != 'root']]
    count = int(os.environ.get('GIT_CONFIG_COUNT', '0'))
    for i, p in enumerate(scopes, count):
        os.environ['GIT_CONFIG_KEY_' + str(i)] = 'safe.directory'
        os.environ['GIT_CONFIG_VALUE_' + str(i)] = p.absolute().as_posix()
    os.environ['GIT_CONFIG_COUNT'] = str(count + len(scopes))
    write(out / 'Git-reader-scope.json', dict(paths=[str(p) for p in scopes], per_process_only=True, no_wildcard=True))
    metadata_scopes = []
    for row in rows:
        original = old if row['relative'] == 'root' else old / row['relative']
        for flag in ['--git-dir', '--git-common-dir']:
            p = Path(git(original, 'rev-parse', '--path-format=absolute', flag).stdout.decode().strip()).resolve(strict=True)
            assert p.is_relative_to(base) and p.is_dir() and (not p.is_junction()) and (not p.is_symlink())
            if p not in metadata_scopes:
                metadata_scopes.append(p)
    count = int(os.environ['GIT_CONFIG_COUNT'])
    for index, p in enumerate(metadata_scopes, count):
        os.environ['GIT_CONFIG_KEY_' + str(index)] = 'safe.directory'
        os.environ['GIT_CONFIG_VALUE_' + str(index)] = p.as_posix()
    os.environ['GIT_CONFIG_COUNT'] = str(count + len(metadata_scopes))
    write(out / 'Git-metadata-reader-scope.json', dict(paths=[str(p) for p in metadata_scopes], per_process_only=True, no_wildcard=True, global_config_unchanged=True, filesystem_ownership_unchanged=True))
    before = {row['relative']: dict(head=git(old if row['relative'] == 'root' else old / row['relative'], 'rev-parse', 'HEAD').stdout.decode().strip(), tracked=git(old if row['relative'] == 'root' else old / row['relative'], 'status', '--porcelain', '--untracked-files=no').stdout.decode()) for row in rows}
    assert all((not v['tracked'] for v in before.values()))
    write(out / 'old-SDK-before.json', before)
    deps = Path(q['dependencies'])
    assert digest(deps / 'vcpkg/status') == q['installed_status_sha256']
    for row in sorted(rows, key=lambda r: (r['relative'] != 'root', r['relative'])):
        role = row['relative']
        source = old if role == 'root' else old / role
        destination = sdk if role == 'root' else sdk / role
        head = q['heads'][role]
        progress('prepare_source_repository', role=role, head=head)
        destination.parent.mkdir(parents=True, exist_ok=True)
        assert not destination.exists() or not any(destination.iterdir())
        destination.mkdir(parents=True, exist_ok=True)
        git(destination, 'init', '-b', 'codex/private-source-fr1067')
        metadata = q['metadata_packs'][role]
        assert (c / metadata['pack']).stat().st_size == metadata['bytes'] and digest(c / metadata['pack']) == metadata['sha256']
        git(destination, 'index-pack', '--stdin', raw=(c / metadata['pack']).read_bytes())
        (destination / '.git/shallow').write_bytes((head + '\n').encode())
        git(destination, 'config', 'remote.origin.promisor', 'true')
        git(destination, 'config', 'extensions.partialClone', 'origin')
        git(destination, 'config', 'core.repositoryformatversion', '1')
        git(destination, 'config', 'core.autocrlf', 'false')
        git(destination, 'config', 'core.longpaths', 'true')
        git(destination, 'config', 'gc.auto', '0')
        git(destination, 'config', 'maintenance.auto', 'false')
        pack_name = q['source_packs'][role]['pack']
        if pack_name:
            assert (c / pack_name).stat().st_size == q['source_packs'][role]['bytes'] and digest(c / pack_name) == q['source_packs'][role]['sha256']
            git(destination, 'index-pack', '--stdin', raw=(c / pack_name).read_bytes())
        os.environ['GIT_NO_LAZY_FETCH'] = '1'
        if role == 'root':
            row = dict(row, sparse_paths=[*row['sparse_paths'], '/Tests/Integration/Support/', '/Scripts/StructTrain/TimeLearner/', '/AGENTS.md'])
        git(destination, 'sparse-checkout', 'set', '--no-cone', '--stdin', raw=('\n'.join(row['sparse_paths']) + '\n').encode())
        git(destination, 'checkout', '--detach', head)
        assert git(destination, 'rev-parse', '--show-toplevel').stdout.decode().strip().replace('\\', '/') == destination.as_posix()
        assert not (destination / '.git/objects/info/alternates').exists()
        deleted = git(destination, 'ls-files', '--deleted', '-z').stdout.split(b'\x00')
        deleted = [x.decode() for x in deleted if x]
        if deleted:
            git(destination, 'restore', '--source=HEAD', '--worktree', '--', *deleted)
        write(out / ('materialization-' + role.replace('/', '-') + '.json'), dict(repository=role, deleted_after_checkout=deleted, restored_from_exact_HEAD=True))
        assert not git(destination, 'status', '--porcelain', '--untracked-files=no', '--ignore-submodules=all').stdout
    progress('verify_exact_source_namespace')
    sys.path.insert(0, str(sdk))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record
    closure = source_closure(sdk)
    write(out / 'source-closure.json', closure)
    for name in ['Tests/Integration/Support/RecordedClassicModelFixture.h', 'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelArchive.h', 'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/worker-workspace.py']:
        assert (sdk / name).is_file(), name
    namespace = {}
    for directory, children, files in os.walk(sdk):
        children[:] = [n for n in children if n != '.git']
        for n in files:
            if n == '.git':
                continue
            p = Path(directory) / n
            assert not p.is_symlink() and (not p.is_junction())
            namespace[p.relative_to(sdk).as_posix()] = dict(bytes=p.stat().st_size, sha256=digest(p))
    assert namespace == json.loads((c / 'expected-namespace.json').read_bytes()), 'expected_source_namespace_differs_from_Windows8'
    raw = (json.dumps(namespace, indent=2) + '\n').encode()
    (c / 'namespace.json').write_bytes(raw)
    namespace_blob = git(sdk, 'hash-object', '-w', '--stdin', raw=raw).stdout.decode().strip()
    profile = sdk / 'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
    producer = profile / 'sdk-build.py'
    assert producer.is_file()
    spec = dict(kind='timelearner_private_windows_build', schema_version=2, worker_root=str(base), source_root=str(sdk), source_commit=q['heads']['root'], installed_dependencies=str(deps), build_root=q['build'], runtime_root=q['runtime'], output_root=q['build_output'], worker_sha256=digest(producer), namespace_git_blob=namespace_blob, expected_source_files=len(namespace), profile_sha256={p.relative_to(profile).as_posix(): digest(p) for p in profile.rglob('*') if p.is_file()}, installed_status_sha256=q['installed_status_sha256'], visual_studio_root=q['visual_studio_root'], compiler=q['compiler'], vsdevcmd_sha256=digest(Path(q['visual_studio_root']) / 'Common7/Tools/VsDevCmd.bat'), vcpkg_commit=q['vcpkg_commit'], dependency_layout='short_readonly_D')
    write(c / 'specification.json', spec)
    git(c, 'add', 'namespace.json', 'specification.json')
    git(c, 'commit', '-m', 'Freeze fresh Windows8 eight-repository SDK namespace and build with completed private D dependencies')
    for n in git(c, 'ls-tree', '-r', '--name-only', 'HEAD').stdout.decode().splitlines():
        assert (c / n).read_bytes() == git(c, 'show', 'HEAD:' + n).stdout
    write(out / 'prepared-controls.json', dict(commit=git(c, 'rev-parse', 'HEAD').stdout.decode().strip(), source_files=len(namespace), namespace_blob=namespace_blob, source_closure=closure, new_scientific_calculation=False))
    progress('production_sdk_build')
    with (out / 'build-stdout.log').open('xb') as stdout, (out / 'build-stderr.log').open('xb') as stderr:
        r = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(producer), '--specification', str(c / 'specification.json'), '--worker-root', str(base)], stdout=stdout, stderr=stderr, timeout=9000, creationflags=subprocess.CREATE_NO_WINDOW)
    write(out / 'build-closed.json', dict(returncode=r.returncode))
    assert r.returncode == 0, 'production_sdk_build_failed'
    assert source_closure(sdk) == closure
    after = {row['relative']: dict(head=git(old if row['relative'] == 'root' else old / row['relative'], 'rev-parse', 'HEAD').stdout.decode().strip(), tracked=git(old if row['relative'] == 'root' else old / row['relative'], 'status', '--porcelain', '--untracked-files=no').stdout.decode()) for row in rows}
    assert after == before
    write(out / 'old-SDK-after.json', after)
    write(out / 'terminal.json', dict(execution='completed', validity='valid', build_accepted=True, scientific_worker_admitted=False, new_scientific_model_calculation=False, old_SDK_unchanged=True, scientific_verdict=None))
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc(), scientific_verdict=None))
    raise
