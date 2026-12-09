"""Build a declared test TU against immutable, previously accepted libraries.

This is a composite build, not a new complete SDK. Original build directories
are inputs only; all compiler/linker outputs and corpus files belong to out.
No test body, training, calibration or model Calculate is executed here.
"""
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import time


def record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size,
                    sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def read(path, maximum=1024**2):
    path = Path(path)
    assert 0 < path.stat().st_size <= maximum
    return json.loads(path.read_bytes())


def save(path, value, maximum=8*1024**2):
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False)+'\n').encode()
    assert type(maximum) is int and 0<maximum<=32*1024**2 and len(raw) <= maximum
    with Path(path).open('xb') as stream:
        stream.write(raw)
    return record(path)


def argv(command):
    shell = ctypes.WinDLL('shell32', use_last_error=True)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    parse = shell.CommandLineToArgvW
    parse.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_int)]
    parse.restype = ctypes.POINTER(wintypes.LPWSTR)
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    count = ctypes.c_int()
    pointer = parse(command, ctypes.byref(count))
    assert pointer
    try:
        return [pointer[i] for i in range(count.value)]
    finally:
        kernel.LocalFree(ctypes.cast(pointer, ctypes.c_void_p))


def git(executable, repository, *arguments):
    return subprocess.check_output(
        [str(executable), '--no-optional-locks', '-c', 'gc.auto=0',
         '-c', 'maintenance.auto=false', '-C', str(repository),
         '--work-tree='+str(repository), *arguments], creationflags=0x08000000)


def files(executable, repository, commit, scope=''):
    raw = git(executable, repository, 'ls-tree', '-rz', '--full-tree', commit,
              '--', scope) if scope else git(executable, repository, 'ls-tree', '-rz', '--full-tree', commit)
    result = {}
    for row in raw.split(b'\0'):
        if not row:
            continue
        metadata, name = row.split(b'\t', 1)
        mode, kind, oid = metadata.decode().split()
        result[name.decode()] = dict(mode=mode, kind=kind, oid=oid)
    return result


def materialize(executable, repository, commit, scope, destination):
    expected = files(executable, repository, commit, scope)
    assert expected and all(row['kind'] == 'blob' and row['mode'] in ('100644', '100755')
                            for row in expected.values())
    process = subprocess.Popen([str(executable), '-C', str(repository),
                                'archive', '--format=tar', commit, '--', scope],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               creationflags=0x08000000)
    observed = {}
    try:
        with tarfile.open(fileobj=process.stdout, mode='r|') as archive:
            for member in archive:
                if member.isdir():
                    continue
                assert member.isfile() and member.name in expected and 0 <= member.size <= 1024**2
                path = destination / member.name
                assert path.is_relative_to(destination) and '..' not in path.parts
                path.parent.mkdir(parents=True, exist_ok=True)
                raw = archive.extractfile(member).read()
                oid = hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
                assert oid == expected[member.name]['oid'] and member.name not in observed
                with path.open('xb') as stream:
                    stream.write(raw)
                observed[member.name] = record(path)
        assert process.wait() == 0, process.stderr.read().decode(errors='replace')
    finally:
        process.stdout.close()
        process.stderr.close()
    assert set(observed) == set(expected)
    return observed


def source_bridge(executable, sdks, output):
    # Compare committed source blobs, never infer numerical equivalence from
    # an archive identity or from the serial/parallel control301 alone.
    base = sdks['main']
    newer = sdks['new']
    root_before = files(executable, base, 'HEAD')
    root_after = files(executable, newer, 'HEAD')
    root_changes = sorted(p for p in set(root_before) | set(root_after)
                          if root_before.get(p) != root_after.get(p))
    assert all(p.startswith(('Docs/', 'Scripts/', 'Tests/')) or p in
               ('.gitattributes', 'AGENTS.md', 'Bin', 'Libraries/Nmsdk-PulseLib', 'Rdk')
               for p in root_changes), 'unexpected_root_physics_change'
    rdk_trees = {name: git(executable, sdk/'Rdk', 'rev-parse', 'HEAD^{tree}').decode().strip()
                 for name, sdk in sdks.items()}
    assert len(set(rdk_trees.values())) == 1, 'Rdk_source_tree_changed'
    local = files(executable, sdks['local']/'Libraries/Nmsdk-PulseLib', 'HEAD')
    main = files(executable, base/'Libraries/Nmsdk-PulseLib', 'HEAD')
    changed_local = sorted(p for p in set(local) | set(main) if local.get(p) != main.get(p))
    assert changed_local == ['Core/TimeLearner/AxoneArchiveLineage.h']
    new = files(executable, newer/'Libraries/Nmsdk-PulseLib', 'HEAD')
    changed = sorted(p for p in set(main) | set(new) if main.get(p) != new.get(p))
    allowed = {'Core/NNeuronAxoneTimeLearner.cpp', 'Core/NNeuronAxoneTimeLearner.h',
               'Core/TimeLearner/AxoneLocalTraining.cpp', 'Core/TimeLearner/AxoneLocalTraining.h',
               'Core/TimeLearner/AxoneManagedTraining.cpp', 'Core/TimeLearner/AxoneManagedTraining.h',
               'Core/TimeLearner/AxonePeerContinuation.h', 'Core/TimeLearner/AxonePrivateMutation.h'}
    allowed.update('Core/TimeLearner/'+name+suffix for name in
                   ('AxoneArborInterleavedTraining', 'AxoneArborLocalSequence',
                    'AxoneArborManagedSequence', 'AxoneArborRecognitionCapture',
                    'AxoneArborSharedTraining', 'AxoneArborTrainingBinding') for suffix in ('.h', '.cpp'))
    allowed.add('Core/TimeLearner/AxoneArborFeedbackCohort.inc')
    assert all(p in allowed or p.startswith('Docs/') for p in changed), 'unexpected_inference_source_change'
    result = dict(kind='axone_inference_source_bridge', root_changes=root_changes,
                  main_to_new_changes=[dict(path=p, before=main.get(p), after=new.get(p)) for p in changed],
                  local_to_main_changes=changed_local, rdk_trees=rdk_trees,
                  inference_source_blobs_unchanged=True, training_source_unchanged=False,
                  numerical_cross_runtime_comparison_executed=False,
                  scientific_P7_admitted=False)
    save(output, result)
    return result


def resource_admission(output):
    class Memory(ctypes.Structure):
        _fields_ = [('length', wintypes.DWORD), ('load', wintypes.DWORD)] + [
            (name, ctypes.c_ulonglong) for name in ('total', 'available', 'page_total',
            'page_available', 'virtual_total', 'virtual_available', 'extended')]
    memory = Memory(); memory.length = ctypes.sizeof(memory)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(Memory)]
    assert kernel.GlobalMemoryStatusEx(ctypes.byref(memory))
    free = shutil.disk_usage(output.parent).free
    assert memory.available >= 8*1024**3, 'native_extension_memory_admission'
    assert free >= 33*1024**3, 'native_extension_disk_admission'
    return dict(available_physical_bytes=memory.available, disk_free_bytes=free,
                required_memory_with_reserve_bytes=8*1024**3,
                required_disk_with_reserve_bytes=33*1024**3)


def ninja_tokens(text):
    tokens = []; current = []; i = 0
    while i < len(text):
        ch = text[i]
        if ch == '$':
            i += 1
            assert i < len(text) and text[i] in (' ', ':', '$'), 'unexpanded_ninja_variable'
            current.append(text[i])
        elif ch.isspace():
            if current:
                tokens.append(''.join(current)); current = []
        else:
            current.append(ch)
        i += 1
    if current:
        tokens.append(''.join(current))
    return tokens


def ninja_value(text):
    output = []; i = 0
    while i < len(text):
        if text[i] == '$':
            i += 1
            assert i < len(text) and text[i] in (' ', ':', '$'), 'unexpanded_ninja_link_variable'
        output.append(text[i]); i += 1
    return ''.join(output)


def link_inputs(build, target, environment):
    path = build/'build.ninja'
    assert path.stat().st_size <= 16*1024**2
    lines = path.read_text().replace('$\n', '').splitlines()
    selected = []
    target_text = str(target).replace('\\', '/')
    encoded_target = target_text.replace('$', '$$').replace(':', '$:').replace(' ', '$ ')
    for index, line in enumerate(lines):
        if not line.startswith('build ') or ': ' not in line:
            continue
        # CMake also emits unrelated ${cmake_ninja_workdir} phony edges.
        # Only the literal, declared executable edge is our input grammar.
        normalized_line = line.replace('\\', '/').lower()
        if not (normalized_line.startswith('build '+encoded_target.lower()+': ') or
                normalized_line.startswith('build '+encoded_target.lower()+' ')):
            continue
        outputs, edge = line[6:].split(': ', 1)
        if str(target).replace('\\', '/').lower() not in [p.replace('\\', '/').lower() for p in ninja_tokens(outputs)]:
            continue
        tokens = ninja_tokens(edge)
        assert tokens[0].startswith('CXX_EXECUTABLE_LINKER__Test_PulseLib_StorageComponents_')
        dependencies = []
        for token in tokens[1:]:
            if token in ('|', '||'):
                break
            dependencies.append(token)
        values = {}
        for row in lines[index+1:]:
            if not row.startswith('  '):
                break
            key, separator, value = row.strip().partition(' =')
            assert separator
            values[key] = value.lstrip()
        selected.append((dependencies, values))
    assert len(selected) == 1, 'single_declared_link_edge_required'
    inputs, values = selected[0]
    assert inputs and all(p.lower().endswith('.obj') for p in inputs)
    libraries = argv(ninja_value(values.get('LINK_PATH', '')+' '+values['LINK_LIBRARIES']).strip())
    if environment is None:
        return inputs, libraries, {}
    paths = [build/Path(p) for p in inputs]
    search = [build] + [Path(v[len('/libpath:'):]) for v in libraries if v.lower().startswith('/libpath:')]
    search += [Path(v) for v in environment['LIB'].split(';') if v]
    resolved = []
    for value in libraries:
        if value.lower().endswith('.lib'):
            path = Path(value)
            if not path.is_absolute():
                matches = [directory/path for directory in search if (directory/path).is_file()]
                assert matches, 'missing_system_link_library:'+value
                path = matches[0]
            paths.append(path)
            resolved.append(str(path))
        else:
            assert value.lower().startswith('/libpath:'), 'unexpected_link_response_flag'
            resolved.append(value)
    assert all(path.is_file() for path in paths)
    return inputs, resolved, {str(p): record(p) for p in paths}


def compiler_environment(vcvars, output):
    # Capture environment in memory only: never publish a complete env dump.
    environment = dict(os.environ, VSCMD_SKIP_SENDTELEMETRY='1')
    for variable in ('CL', '_CL_', 'LINK'):
        environment.pop(variable, None)
    assert not any(c in str(vcvars) for c in ('%', '!', '&', '\n', '\r', '"'))
    wrapper = output/'compiler-environment.cmd'
    wrapper.write_bytes(('@echo off\r\ncall "'+str(vcvars)+'" -vcvars_ver=14.40 >nul\r\n'
                         'if errorlevel 1 exit /b %errorlevel%\r\nset\r\n').encode('ascii'))
    with (output/'compiler-environment.stderr.log').open('xb') as stderr:
        done = subprocess.run([os.environ['COMSPEC'], '/d', '/c', str(wrapper)],
                              env=environment, stdout=subprocess.PIPE, stderr=stderr,
                              creationflags=0x08000000)
    assert done.returncode == 0, 'compiler_environment_failed'
    raw = done.stdout
    result = {}
    for line in raw.decode('mbcs').splitlines():
        if '=' in line and not line.startswith('='):
            key, value = line.split('=', 1)
            result[key.upper()] = value
    assert result['VCTOOLSVERSION'].startswith('14.40.33807') and result['VSCMD_ARG_TGT_ARCH'] == 'x64'
    assert 'LIB' in result and 'PATH' in result and not any(v in result for v in ('CL', '_CL_', 'LINK'))
    whitelist = ('PATH', 'INCLUDE', 'LIB', 'LIBPATH', 'VCINSTALLDIR', 'VSINSTALLDIR',
                 'VCTOOLSINSTALLDIR', 'VCTOOLSVERSION', 'WINDOWSSDKDIR', 'WINDOWSSDKVERSION',
                 'UNIVERSALCRTSDKDIR', 'UCRTVERSION', 'VSCMD_ARG_TGT_ARCH')
    save(output/'compiler-environment.json', dict(kind='axone_compiler_environment_paths',
         vcvars=dict(path=str(vcvars), **record(vcvars)),
         variables={key: result[key] for key in whitelist if key in result},
         complete_environment_dump=False))
    return result


def saved_compiler_environment(reference,compiler,output):
    """Reuse a byte-bound path-only profile; never bootstrap a new shell."""
    path=Path(reference['path'])
    assert set(reference)=={'path','bytes','sha256'} and record(path)=={k:reference[k] for k in ('bytes','sha256')},'saved_compiler_profile_bytes'
    profile=read(path);assert profile['kind']=='axone_compiler_environment_paths'
    variables=profile['variables']
    allowed={'PATH','INCLUDE','LIB','LIBPATH','VCINSTALLDIR','VSINSTALLDIR','VCTOOLSINSTALLDIR','VCTOOLSVERSION',
        'WINDOWSSDKDIR','WINDOWSSDKVERSION','UNIVERSALCRTSDKDIR','UCRTVERSION','VSCMD_ARG_TGT_ARCH'}
    required={'PATH','INCLUDE','LIB','VCTOOLSINSTALLDIR','VCTOOLSVERSION','VSCMD_ARG_TGT_ARCH'}
    assert type(variables) is dict and required<=set(variables)<=allowed,'saved_compiler_profile_variables'
    assert all(type(v) is str and v and '\0' not in v and '\n' not in v and '\r' not in v for v in variables.values()),'saved_compiler_profile_values'
    assert variables['VCTOOLSVERSION'].startswith('14.40.33807') and variables['VSCMD_ARG_TGT_ARCH']=='x64','saved_compiler_architecture'
    assert os.path.samefile(Path(variables['VCTOOLSINSTALLDIR'])/'bin/Hostx64/x64/cl.exe',compiler),'saved_compiler_identity'
    environment=dict(os.environ,**variables,VSCMD_SKIP_SENDTELEMETRY='1')
    for key in ('CL','_CL_','LINK'):environment.pop(key,None)
    save(Path(output)/'compiler-environment.json',dict(kind='axone_compiler_environment_paths',variables=variables,
        reused_profile=reference,complete_environment_dump=False,environment_bootstrap_executed=False))
    return environment


def retained_preparation(own, policy, output, executable, cache, before):
    retained = policy['retained_preparation']
    directory = Path(retained['directory'])
    for name, reference in retained['records'].items():
        assert record(directory/name) == reference, 'retained_preparation_changed'
    assert read(directory/'base-source-before.json') == before, 'retained_base_source_changed'
    assert read(directory/'source-bridge.json')['inference_source_blobs_unchanged'] is True
    previous = read(retained['owner']['path'])
    assert record(retained['owner']['path']) == retained['owner']['record']
    job = previous['owned_job']
    assert previous['finished'] is True and previous['complete'] is False
    assert job['execution'] == 'process_error' and job['returncode'] == 1
    assert job['all_processes_closed'] and not job['descendants_terminated']
    failure = read(directory/'verification.json')
    assert failure['complete'] is False and 'compiler_environment' in failure['error']
    assert not (directory/'build-inputs.json').exists() and not (directory/'compile-result.json').exists()
    for repository, old, new, prefixes in (
            (cache, retained['root_commit'], own['root_commit'], ['Tests/Integration']),
            (cache/'Bin', retained['bin_commit'], own['bin_commit'], policy['corpus_scopes'])):
        for prefix in prefixes:
            assert git(executable, repository, 'rev-parse', old+':'+prefix) == git(
                executable, repository, 'rev-parse', new+':'+prefix), 'retained_scope_tree_changed'
    scope = directory/'source'
    observed = read(directory/'extension-source-files.json')
    for family, repository, commit, prefixes in (
            ('root', cache, own['root_commit'], ['Tests/Integration']),
            ('Bin', cache/'Bin', own['bin_commit'], policy['corpus_scopes'])):
        expected = {}
        for prefix in prefixes:
            expected.update(files(executable, repository, commit, prefix))
        assert set(expected) == set(observed[family])
        for name, ref in observed[family].items():
            path = scope/name if family == 'root' else scope/'Bin'/name
            assert record(path) == ref
            raw = path.read_bytes()
            assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == expected[name]['oid']
    save(output/'retained-preparation.json', dict(kind='axone_closed_precompiler_scope_reuse',
         original_failed_attempt_preserved=True, source_copied_again=False,
         compiler_previously_started=False, original_root=retained['root_commit'],
         original_bin=retained['bin_commit'], source_files=record(directory/'extension-source-files.json')))
    return scope, observed['root'], observed['Bin']


def run_command(arguments, output, stem, environment, cwd):
    # subprocess owns argv quoting; compiler alone consumes a response file.
    assert all('\n' not in str(a) and '\r' not in str(a) for a in arguments)
    invoked = arguments
    response = None
    if Path(arguments[0]).name.lower() == 'cl.exe':
        rsp = output/(stem+'.rsp')
        rsp.write_text(subprocess.list2cmdline(arguments[1:])+'\n', encoding='utf-8')
        invoked = [arguments[0], '@'+str(rsp)]
        response = record(rsp)
    with (output/(stem+'.stdout.log')).open('xb') as stdout, (output/(stem+'.stderr.log')).open('xb') as stderr:
        done = subprocess.run(invoked,
                              cwd=cwd, env=environment, stdout=stdout, stderr=stderr,
                              creationflags=0x08000000)
    return dict(returncode=done.returncode, response=response)


def deploy_runtime_assets(base_runtime, runtime):
    """Copy the actual DLL roster and startup files; no guessed DLL count."""
    base_runtime, runtime = Path(base_runtime), Path(runtime)
    sources = sorted(p for p in base_runtime.rglob('*')
                     if p.is_file() and p.suffix.lower() == '.dll')
    assert sources and any(p.name.lower() == 'qt5core.dll' for p in sources)
    sources += [base_runtime/name for name in ('NeuroModelerConsole.ini', 'qt.conf')]
    assert all(p.is_file() for p in sources)
    deployed = {}
    for path in sources:
        destination = runtime/path.relative_to(base_runtime)
        assert not destination.exists(), 'fresh_runtime_asset_required'
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
        assert record(path) == record(destination)
        deployed[str(path)] = record(path)
    return deployed


def extension_sources(own,policy,executable,cache):
    from native_extension_sources import select
    def bound(ref):
        assert record(ref['path'])=={key:ref[key] for key in ('bytes','sha256')}
        return read(ref['path'],8*1024**2)
    return select(own,policy,bound=bound,
        tree=lambda commit,scope:git(executable,cache,'rev-parse',commit+':'+scope).decode().strip(),
        gitlink=lambda commit,name:git(executable,cache,'rev-parse',commit+':'+name).decode().strip())


def build(own, policy, output, executable, cache, source_closure):
    split_mode='frozen_test_source' in policy or 'bound_p7_listing' in policy
    selected=extension_sources(own,policy,executable,cache) if split_mode else None
    if split_mode:
        assert policy.get('full_bound_build_allowed') is True, 'bound_build_not_admitted'
        assert 'retained_preparation' not in policy, 'bound_scope_requires_fresh_preparation'
    location=dict(directory=output/'source',external_to_build_output=False,contract=None)
    if split_mode or policy.get('common_corpus') is not None:
        from p7_common_corpus import plan as corpus_plan, preflight as corpus_preflight
        location=corpus_plan(own,policy,selected,output)
        corpus_preflight(location)
    admitted = resource_admission(output)
    output.mkdir(exist_ok=False)
    base = Path(policy['sdk']); build_dir = Path(policy['build'])
    before = source_closure(base)
    closure_record = save(output/'base-source-before.json', before)
    assert before['root']['head'] == policy['compiled_base_root']
    for name, sdk in policy['source_sdks'].items():
        for module, expected in policy['source_versions'][name].items():
            assert git(executable, Path(sdk)/module, 'rev-parse', 'HEAD').decode().strip() == expected
    if 'retained_preparation' in policy:
        scope, root_scope, bin_scope = retained_preparation(own, policy, output, executable, cache, before)
    else:
        scope = location['directory']; scope.mkdir()
        source_bridge(executable, {k: Path(v) for k, v in policy['source_sdks'].items()}, output/'source-bridge.json')
        cpp_root=selected['cpp_root_commit'] if selected else own['root_commit']
        root_scope = materialize(executable, cache, cpp_root, 'Tests/Integration', scope)
        bin_scope = {}
        for subtree in policy['corpus_scopes']:
            bin_scope.update(materialize(executable, cache/'Bin', own['bin_commit'], subtree, scope/'Bin'))
    if selected:
        from native_extension_sources import materialized
        source_origin=materialized(selected,root_scope)
        save(output/'extension-source-origin.json',source_origin)
    else:source_origin=None
    save(output/'extension-source-files.json', dict(root=root_scope, Bin=bin_scope),
         maximum=32*1024**2 if selected else 8*1024**2)
    common_inventory=None
    if location['external_to_build_output']:
        from p7_common_corpus import inventory as common_corpus_inventory
        common_inventory=common_corpus_inventory(location,root_scope,bin_scope)
        save(output/'common-corpus-binding.json',common_inventory)
    listing=None
    if selected:
        from p7_build_listing import plan
        def source_bytes(name):
            path=scope/name
            assert 0<path.stat().st_size<=1024**2, 'bounded_listing_input'
            return path.read_bytes()
        listing=plan(policy['bound_p7_listing'],source_bytes)
        raw=json.dumps(listing['source_records'],sort_keys=True,separators=(',',':')).encode()
        save(output/'listing-source-plan.json',dict(index_record=listing['index_record'],
            control_plan_record=listing['control_plan_record'],scientific_cases=16740,control_cases=11,
            source_records=len(listing['source_records']),source_records_sha256=hashlib.sha256(raw).hexdigest(),
            native_admission_performed=False))
    profile = read(Path(policy['compile_profile']['path']))
    assert record(policy['compile_profile']['path']) == policy['compile_profile']['record']
    link_profile = read(Path(policy['link_profile']['path']))
    assert record(policy['link_profile']['path']) == policy['link_profile']['record']
    assert record(build_dir/'CMakeCache.txt') == profile['cache_record']
    original = argv(profile['command'])
    compiler = Path(original[0]); vcvars = Path(policy['vcvars'])
    source_name = 'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp'
    assert Path(original[-1]) == base/source_name
    assert compiler.resolve() == Path(policy['compiler']).resolve()
    arguments = [str(compiler)]; corpus_macros = 0; source_arguments = 0
    for value in original[1:]:
        low = value.lower()
        assert not value.startswith('@') and not low.startswith(('/yc', '/yu', '/fa', '/fr'))
        if low.startswith(('/fo', '/fd')) or low in ('/showincludes', '/fs'):
            continue
        assert low not in ('/link', '/ld', '/e', '/ep', '/p', '/zs')
        if value.startswith('-DNMSDK_AXONE_CORPUS_ROOT='):
            corpus_macros += 1
            value = '-DNMSDK_AXONE_CORPUS_ROOT="'+scope.as_posix()+'"'
        if Path(value) == base/source_name:
            source_arguments += 1
            value = str(scope/source_name)
        arguments.append(value)
    assert corpus_macros == source_arguments == 1
    obj = output/'canonical-extension.obj'
    arguments += ['/Fo'+str(obj), '/Fd'+str(output/'compiler.pdb'),
                  '/I'+str(base/'Tests/Integration/Libraries'), '/I'+str(base/'Tests/Integration/Support')]
    old_target = Path(policy['base_runtime'])/'Test_PulseLib_StorageComponents.exe'
    inputs, libraries, _ = link_inputs(build_dir, old_target, None)
    replaced = 0; objects = []
    for value in inputs:
        if value.replace('\\', '/').endswith('/Test_PulseLib_AxoneCanonicalStudy.cpp.obj'):
            objects.append(str(obj)); replaced += 1
        else:
            objects.append(str(build_dir/Path(value)))
    assert replaced == 1
    runtime = output/'runtime'; runtime.mkdir()
    exe = runtime/old_target.name
    command = link_profile['commands']; assert len(command) == 1
    pieces = command[0].split(' && ', 2)
    assert len(pieces) == 3 and pieces[0].lower().endswith(' /c "cd .')
    link = argv(pieces[1]); assert link[1:3] == ['-E', 'vs_link_exe'] and '--' in link
    output_switches = set(); responses = 0; directories = 0
    for index, value in enumerate(link):
        low = value.lower()
        if value.startswith('--intdir='):
            link[index] = '--intdir='+str(output/'link'); directories += 1
        elif value.startswith('@'):
            assert value == '@CMakeFiles\\Test_PulseLib_StorageComponents.rsp'
            link[index] = '@'+str(output/'link-inputs.rsp'); responses += 1
        else:
            for prefix, destination in (('/out:', exe), ('/pdb:', output/'extension.pdb'),
                                        ('/implib:', output/'extension.lib')):
                if low.startswith(prefix):
                    link[index] = prefix+str(destination); output_switches.add(prefix)
    assert output_switches == {'/out:', '/pdb:', '/implib:'} and responses == directories == 1
    (output/'link').mkdir()
    save(output/'build-plan.json', dict(compile_arguments=arguments, link_arguments=link,
         object_inputs=objects, library_arguments=libraries,
         compiler_executed=False, linker_executed=False))
    started = time.monotonic()
    from owned_compiler_auxiliaries import compiler_auxiliary_scope
    with compiler_auxiliary_scope(output,timeout_seconds=policy['compiler_auxiliary_wait_seconds']) as auxiliary:
        environment = (saved_compiler_environment(policy['compiler_environment_record'],compiler,output)
            if 'compiler_environment_record' in policy else compiler_environment(vcvars,output))
        resolved_inputs, libraries, dependencies = link_inputs(build_dir, old_target, environment)
        assert resolved_inputs == inputs
        (output/'link-inputs.rsp').write_text(subprocess.list2cmdline(objects+libraries)+'\n', encoding='utf-8')
        save(output/'build-inputs.json', dict(compiler=dict(path=str(compiler), **record(compiler)),
             vcvars=dict(path=str(vcvars), **record(vcvars)), dependencies=dependencies,
             compile_arguments=arguments, link_arguments=link, base_source=closure_record))
        compiled = run_command(arguments, output, 'compile', environment, output)
        save(output/'compile-result.json', compiled)
        assert compiled['returncode'] == 0 and obj.is_file(), 'native_TU_compile_failed'
        linked = run_command(link, output, 'link', environment, output)
        save(output/'link-result.json', linked)
        assert linked['returncode'] == 0 and exe.is_file(), 'native_extension_link_failed'
        deployed = deploy_runtime_assets(policy['base_runtime'], runtime)
        with (output/'linked-tests.stdout.log').open('xb') as stdout, (output/'linked-tests.stderr.log').open('xb') as stderr:
            listed = subprocess.run([str(exe), '--gtest_list_tests', listing['filter'] if listing else '--gtest_filter=P7PostcalCold/*'],
                                    cwd=runtime, env=environment, stdout=stdout, stderr=stderr,
                                    creationflags=0x08000000)
        assert listed.returncode == 0, 'linked_inventory_failed'
        text = (output/'linked-tests.stdout.log').read_text(encoding='utf-8', errors='strict')
        if listing:
            from p7_build_listing import audit
            inventory=audit(text,listing)
            save(output/'linked-inventory.json',dict(inventory,listing_record=record(output/'linked-tests.stdout.log')))
            observed=[]
        else:
            assert 'P7PostcalCold/AxoneRetainedPostCalColdImport.' in text
            observed = [line.strip().split('  #', 1)[0] for line in text.splitlines()
                        if line.startswith('  RestoresExactPersistentGraphIntoResetDynamics/')]
            assert sorted(observed) == sorted('RestoresExactPersistentGraphIntoResetDynamics/'+case for case in policy['case_ids'])
    assert all(record(path) == ref for path, ref in dependencies.items())
    assert all(record(path) == ref for path, ref in deployed.items())
    assert all(record(scope/name) == ref for name, ref in root_scope.items())
    assert all(record(scope/'Bin'/name) == ref for name, ref in bin_scope.items())
    assert record(build_dir/'CMakeCache.txt') == profile['cache_record']
    assert source_closure(base) == before
    if common_inventory is not None:
        assert common_corpus_inventory(location,root_scope,bin_scope)==common_inventory
        from p7_common_corpus import total_output_bytes
        combined_output_bytes=total_output_bytes(output,common_inventory)
    else:combined_output_bytes=sum(p.stat().st_size for p in output.rglob('*') if p.is_file())
    assert combined_output_bytes <= policy['maximum_output_bytes']
    return dict(kind='axone_composite_native_test_extension_build', complete=True,
                root_commit=own['root_commit'], bin_commit=own['bin_commit'],
                compiled_base_root=policy['compiled_base_root'], base_sdk_unchanged=True,
                base_build_inputs_unchanged=True, new_native_TU_compiled=True, new_executable_linked=True,
                actual_cold_import_executed=False, model_calculate_calls=0,
                test_bodies_executed=False, training_performed=False, calibration_performed=False,
                full_P7_accepted=False, global_accounted_catalog_supplied=False,
                linked_cold_import_cases=len(observed), potential_units='arbitrary_model_units',
                compiled_test_source_origin=source_origin,
                materialized_source_directory=str(scope),common_corpus=common_inventory,
                linked_bound_p7_inventory=inventory if listing else None,
                initial_resource_admission=admitted,
                executable=dict(path=str(exe), **record(exe)), compile_result=compiled,
                link_result=linked, auxiliary=auxiliary, wall_seconds=time.monotonic()-started)
