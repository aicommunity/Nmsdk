from pathlib import Path
import os, sys, json, subprocess, hashlib, traceback, shutil, time, signal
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
    p.write_bytes((json.dumps(v, indent=2, allow_nan=False) + '\n').encode())

def git(p, *args, input=None):
    r = subprocess.run(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(p), *args], input=input, capture_output=True, timeout=600)
    assert r.returncode == 0, (args, r.stderr.decode(errors='replace'))
    return r.stdout

def rec(p):
    b = Path(p).read_bytes()
    return dict(path=str(p), size=len(b), sha256=hashlib.sha256(b).hexdigest())

def run(label, args):
    write(out / (label + '-command.json'), dict(argv=args, cwd=str(out), UTC=time.time()))
    stream = (out / (label + '.log')).open('xb')
    p = subprocess.Popen(args, cwd=out, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
    started = time.monotonic()
    ticks = Path('/proc', str(p.pid), 'stat').read_text().rsplit(')', 1)[1].split()[19]
    write(out / (label + '-owner.json'), dict(pid=p.pid, start_ticks=ticks, boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    try:
        while p.poll() is None:
            if shutil.disk_usage(out).free < 36 * 1024 ** 3 or time.monotonic() - started > 14400:
                raise RuntimeError('owned_build_disk_or_wall_budget')
            time.sleep(5)
        assert p.returncode == 0, (label, p.returncode)
    except BaseException:
        if p.poll() is None:
            assert Path('/proc', str(p.pid), 'stat').read_text().rsplit(')', 1)[1].split()[19] == ticks
            os.killpg(p.pid, signal.SIGTERM)
            try:
                p.wait(timeout=20)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait(timeout=10)
        raise
    finally:
        stream.close()
    write(out / (label + '-result.json'), dict(returncode=p.returncode, wall_seconds=time.monotonic() - started, whole_systemd_unit_ownership='parent unit retains all descendants'))
try:
    write(out / 'owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    parent = Path('/home/user/Nmsdk')
    source = Path(q['source'])
    build = out / 'build'
    runtime = out / 'runtime'
    assert not source.exists() and shutil.disk_usage(out).free > 64 * 1024 ** 3
    parent_head = git(parent, 'rev-parse', 'HEAD').decode().strip()
    parent_status = git(parent, 'status', '--porcelain', '--untracked-files=no')
    assert not parent_status.strip()
    cache = Path('/home/user/Nmsdk-builds/native-image-rest-diagnostic-fr220/build/CMakeCache.txt')
    values = {}
    for l in cache.read_text().splitlines():
        if l and (not l.startswith(('#', '//'))) and ('=' in l) and (':' in l.split('=', 1)[0]):
            values[l.split(':', 1)[0]] = l.split('=', 1)[1]
    for n in ['CMAKE_COMMAND', 'CMAKE_MAKE_PROGRAM', 'CMAKE_CXX_COMPILER', 'NMSDK_REAL_MAKE_PROGRAM', 'Qt6_DIR']:
        assert Path(values[n]).exists(), (n, values.get(n))
    write(out / 'toolchain.json', dict(cache=rec(cache), selected_values={k: values[k] for k in ['CMAKE_COMMAND', 'CMAKE_MAKE_PROGRAM', 'CMAKE_CXX_COMPILER', 'NMSDK_REAL_MAKE_PROGRAM', 'Qt6_DIR']}, tools={k: rec(values[k]) for k in ['CMAKE_COMMAND', 'CMAKE_MAKE_PROGRAM', 'CMAKE_CXX_COMPILER', 'NMSDK_REAL_MAKE_PROGRAM']}))
    git(parent, 'fetch', '--no-tags', 'origin', q['source_commit'])
    git(parent, 'worktree', 'add', '--detach', '--no-checkout', str(source), q['source_commit'])
    git(source, 'sparse-checkout', 'init', '--no-cone')
    names = git(parent, 'ls-tree', '-r', '--name-only', q['source_commit']).decode().splitlines()
    selected = [n for n in names if '/' not in n or n.startswith(('App/', 'cmake/', 'Scripts/', 'Tests/', 'Libraries/'))]
    git(source, 'sparse-checkout', 'set', '--no-cone', '--stdin', input=('\n'.join(('/' + n for n in selected)) + '\n').encode())
    git(source, 'checkout', '--detach', q['source_commit'])
    links = []
    originals = []
    for l in git(parent, 'ls-tree', '-r', q['source_commit']).decode().splitlines():
        meta, name = l.split('\t', 1)
        mode, typ, sha = meta.split()
        if mode != '160000':
            continue
        origin = parent / name
        dest = source / name
        original_head=git(origin,'rev-parse','HEAD').decode().strip()
        originals.append((origin,original_head,git(origin,'status','--porcelain','--untracked-files=no')))
        if original_head!=sha:git(origin,'fetch','--no-tags','origin',sha)
        assert not git(origin, 'status', '--porcelain', '--untracked-files=no').strip()
        if dest.exists():
            assert dest.is_dir() and (not list(dest.iterdir()))
            dest.rmdir()
        git(origin, 'worktree', 'add', '--detach', '--no-checkout', str(dest), sha)
        if name == 'Bin':
            assert git(origin, 'config', '--bool', 'extensions.worktreeConfig').strip() == b'true'
            git(dest, 'config', '--worktree', 'core.worktree', str(dest))
            assert git(dest, 'rev-parse', '--show-toplevel').decode().strip() == str(dest)
            git(dest, 'sparse-checkout', 'init', '--no-cone')
            git(dest, 'sparse-checkout', 'set', '--no-cone', '/ClDesc/', '/RTlibs/', '/*.ini')
        git(dest, 'checkout', '--detach', sha)
        assert git(dest,'rev-parse','--show-toplevel').decode().strip()==str(dest)
        links.append(dict(path=name,sha=sha,original_head=original_head,existing_source=str(origin),new_worktree=str(dest)))
    for original,head,status in originals:
        assert git(original,'rev-parse','HEAD').decode().strip()==head
        assert git(original,'status','--porcelain','--untracked-files=no')==status
    assert git(parent, 'rev-parse', 'HEAD').decode().strip() == parent_head and git(parent, 'status', '--porcelain', '--untracked-files=no') == parent_status
    for n in ['Tests/Integration/Support/RecordedClassicModelFixture.h', 'Tests/Integration/Libraries/Test_PulseLib_NativeLoadHistory.cpp', 'Tests/Integration/Libraries/Test_PulseLib_Observations.cpp']:
        assert (source / n).read_bytes() == git(source, 'show', q['source_commit'] + ':' + n)
    sys.path.insert(0, str(source))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record, resolved_libraries
    closure = source_closure(source)
    write(out / 'source-before.json', closure)
    write(out / 'source-prepared.json', dict(source=str(source), root_commit=q['source_commit'], submodule_worktrees=links, parent_head_unchanged=parent_head, no_full_clone=True, old_sources_and_runtime_unchanged=True, new_binary_inputs_in_source=False))
    jobs = max(1, min(2, (os.cpu_count() or 2) - 2))
    args = [values['CMAKE_COMMAND'], '-S', str(source), '-B', str(build), '-G', 'Unix Makefiles', '-DCMAKE_BUILD_TYPE=Release', '-DBUILD_TESTING=ON', '-DNMSDK_BUILD_PARALLEL_JOBS=' + str(jobs), '-DNMSDK_BUILD_RECORDED_MODEL_INPUT_TESTS=ON', '-DCMAKE_CXX_COMPILER=' + values['CMAKE_CXX_COMPILER'], '-DCMAKE_MAKE_PROGRAM=' + values['CMAKE_MAKE_PROGRAM'], '-DNMSDK_REAL_MAKE_PROGRAM=' + values['NMSDK_REAL_MAKE_PROGRAM'], '-DQT_MAJOR=6', '-DQt6_DIR=' + values['Qt6_DIR'], '-DNMSDK_DEPLOY_ROOT=' + str(runtime)]
    features={}
    for line in cache.read_text().splitlines():
        if ':BOOL=' in line:
            key,value=line.split(':BOOL=',1)
            if key.startswith('RDK_')or key=='NO_MOTION_CONTROL':features[key]=value
    assert features['RDK_LLM_BUILD_EMBEDDED']=='OFF'
    args += ['-D'+key+'='+value for key,value in sorted(features.items())]
    google=cache.parent/'_deps/googletest-src'
    if (google/'CMakeLists.txt').is_file():args.append('-DFETCHCONTENT_SOURCE_DIR_GOOGLETEST='+str(google))
    write(out/'explicit-feature-flags.json',features)
    run('configure', args)
    run('build', [values['CMAKE_COMMAND'], '--build', str(build), '--target', 'Test_PulseLib_StorageComponents', '--parallel', str(jobs)])
    assert source_closure(source) == closure
    write(out / 'source-after.json', closure)
    for original,head,status in originals:
        assert git(original,'rev-parse','HEAD').decode().strip()==head
        assert git(original,'status','--porcelain','--untracked-files=no')==status
    exe = runtime / 'Test_PulseLib_StorageComponents'
    assert exe.is_file()
    os.environ['LD_LIBRARY_PATH']=str(runtime/'Lib.CMake')
    write(out / 'built-executable.json', dict(executable=file_record(exe), resolved_libraries=resolved_libraries(exe)))
    write(out / 'terminal.json', dict(execution='completed', validity='valid', source=str(source), root_commit=q['source_commit'], target='Test_PulseLib_StorageComponents', compile_jobs=jobs, new_isolated_runtime=str(runtime), numerical_or_Cpp_tests_run=False, recorded_inputs_still_require_separate_owned_gate=True, whole_stage_accepted=False, scientific_verdict=None))
except BaseException as e:
    write(out / 'failure.json', dict(error=str(e), traceback=traceback.format_exc()))
    raise
