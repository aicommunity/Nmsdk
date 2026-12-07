"""Archive immutable built runtimes for reuse and analysis on another worker.

The archived compiler is build provenance. A deployment must read its own
loader dependencies and validate the resulting native process; this export
does not attest a relocated runtime or libraries loaded later by a process.
"""
from pathlib import Path
import os
import re
import subprocess

from .external_archive import store, materialize
from .native_evidence import load, require
from .process_runner import verify_runtime
from .runtime import file_record, source_closure, resolved_libraries, applied_loader_environment, runtime_content_identity, digest_json


SYSTEM_SONAMES = frozenset(('ld-linux-x86-64.so.2', 'libc.so.6', 'libm.so.6',
    'libpthread.so.0', 'libdl.so.2', 'librt.so.1', 'libresolv.so.2', 'libutil.so.1'))


def soname(path):
    result = subprocess.run(['readelf','-d',str(path)],capture_output=True,text=True,timeout=30)
    require(result.returncode == 0, 'runtime_archive_readelf_failed')
    names = re.findall(r'\(SONAME\).*?\[([^\]]+)\]',result.stdout)
    require(len(names) == 1 and Path(names[0]).name == names[0] and
            re.fullmatch(r'[A-Za-z0-9_.+-]+',names[0]), 'runtime_archive_library_soname')
    return names[0]


def resource_source(root):
    """Pin the actual resource tree separately from the compiled SDK sources."""
    root = Path(root).resolve(strict=True)
    env = {**os.environ, 'GIT_OPTIONAL_LOCKS':'0', 'GIT_NO_LAZY_FETCH':'1'}
    def git(*args):
        return subprocess.check_output(['git', '-C', str(root), *args], env=env).decode().strip()
    require(Path(git('rev-parse', '--show-toplevel')).resolve(strict=True) == root and
            not git('status', '--porcelain', '--untracked-files=all', '--ignore-submodules=all'),
            'runtime_archive_resource_source_not_clean_repository')
    files = {}
    for folder, directories, names in os.walk(root):
        directories[:] = [n for n in directories if n != '.git']
        for name in names:
            if name == '.git':
                continue
            path = Path(folder)/name
            require(not path.is_symlink() and path.resolve(strict=True).is_relative_to(root),
                    'runtime_archive_resource_alias')
            row = file_record(path)
            files[path.relative_to(root).as_posix()] = dict(bytes=row['size'], sha256=row['sha256'])
    result = dict(git_commit=git('rev-parse', 'HEAD'), files=files)
    return dict(**result, sha256=digest_json(result))


def effective_resource_root(runtime):
    return runtime.get('deployment', {}).get('actual_resource_root',
                                            runtime['build_flags']['NMSDK_RESOURCE_ROOT'])


def export_runtimes(runtime_paths, archive_root, *, maximum_unique_bytes, source_roots=None):
    require(type(runtime_paths) is dict and runtime_paths and type(maximum_unique_bytes) is int and
            maximum_unique_bytes > 0, 'runtime_archive_request')
    runtimes = {key:load(Path(path)) for key,path in runtime_paths.items()}
    files = {}
    sources = {}
    resources = {}
    require(source_roots is None or set(source_roots) == set(runtime_paths),
            'runtime_archive_explicit_source_roles')
    for key,runtime in runtimes.items():
        verify_runtime(runtime)
        sdk = (Path(source_roots[key]) if source_roots is not None else
               Path(runtime['build_flags']['NMSDK_RESOURCE_ROOT']).parent)
        require(source_closure(sdk) == runtime['source_closure'], 'runtime_archive_source_closure_changed')
        sources[key] = sdk
        resources[key] = resource_source(effective_resource_root(runtime))
        for role,records in [('executable',[runtime['executable']]),('app_ini',[runtime['app_ini']]),
                ('compiler',[runtime['compiler']]),('resolved_library',runtime['resolved_libraries'])]:
            for record in records:
                path = Path(record['path']).resolve(strict=True)
                before = file_record(path)
                require((before['size'],before['sha256']) == (record['size'],record['sha256']),
                        'runtime_archive_input_changed')
                row = files.setdefault(before['sha256'],dict(size=before['size'],source_paths=[],roles=[]))
                require(row['size'] == before['size'], 'runtime_archive_inconsistent_digest')
                if str(path) not in row['source_paths']:
                    row['source_paths'].append(str(path))
                if role not in row['roles']:
                    row['roles'].append(role)
                if role == 'resolved_library':
                    name = soname(path)
                    require(row.get('soname',name) == name, 'runtime_archive_soname_collision')
                    row['soname'] = name
                    row['deploy_private'] = name not in SYSTEM_SONAMES
    require(sum(row['size'] for row in files.values()) <= maximum_unique_bytes,
            'runtime_archive_byte_budget')
    for digest,row in files.items():
        row['object'] = store(Path(row['source_paths'][0]), archive_root)
        require((row['object']['bytes'],row['object']['sha256']) == (row['size'],digest),
                'runtime_archive_stored_input_changed')
    manifests = {}
    for key,path in runtime_paths.items():
        verify_runtime(runtimes[key])
        require(source_closure(sources[key]) == runtimes[key]['source_closure'],
                'runtime_archive_source_closure_changed_after_copy')
        require(load(Path(path)) == runtimes[key], 'runtime_archive_manifest_changed')
        require(resource_source(effective_resource_root(runtimes[key])) == resources[key],
                'runtime_archive_resources_changed_after_copy')
        manifests[key] = dict(original=runtimes[key], object=store(Path(path),archive_root),
                             compiled_source_root=str(sources[key]), resource_source=resources[key])
    return dict(kind='timelearner_built_native_runtime_archive',schema_version=1,
        manifests=manifests,files=files,unique_bytes=sum(r['size']for r in files.values()),
        original_compiler_bytes_retained=True,deploy_system_loader_and_libc=False,
        full_process_loaded_library_closure_attested=False,relocated_runtime_admitted=False,
        new_native_model_execution=False,scientific_verdict=None)


def deploy_variant(archive, variant, sdk, runtime_directory, archive_root, *, executables=None, resource_root=None):
    """Keep original executable/compiler bytes and pin actual target dependencies.

    System libc and its loader stay together. The exported non-libc libraries
    are private to this runtime, including their exact SONAME filenames.
    """
    import copy
    require(archive.get('kind') == 'timelearner_built_native_runtime_archive' and
            archive.get('schema_version') in (1, 2), 'runtime_deployment_archive_schema')
    console_only = archive['schema_version'] == 2
    require(not console_only or archive.get('console_only') is True, 'runtime_deployment_console_catalogue_scope')
    sdk, directory = Path(sdk).resolve(strict=True), Path(runtime_directory)
    require(directory.is_absolute() and directory.resolve() == directory and not directory.exists(),
            'runtime_deployment_fresh_directory')
    closure = source_closure(sdk)
    require(variant in ('baseline','candidate'), 'runtime_deployment_variant')
    originals = {name.split('/',1)[1]:row['original'] for name,row in archive['manifests'].items()
                 if name.startswith(variant+'/')}
    expected = {'NeuroModelerConsole'} if console_only else {'NeuroModelerConsole','Test_PulseLib_StorageComponents'}
    require(set(originals) == expected and
            all(r['source_closure'] == closure for r in originals.values()),
            'runtime_deployment_source_profile_changed')
    # Console-only scientific workers do not need a second large test binary.
    # Available original manifests remain archived and source-bound; the
    # schema1 default still contains the original two executables.
    names = tuple(originals) if executables is None else executables
    require(type(names) is tuple and names and len(set(names)) == len(names) and
            set(names) <= set(originals) and 'NeuroModelerConsole' in names,
            'runtime_deployment_executable_selection')
    resources = Path(resource_root).resolve(strict=True) if resource_root is not None else sdk/'Bin'
    for name in names:
        archived = archive['manifests'][variant+'/'+name].get('resource_source')
        if archived is not None:
            require(resource_source(resources) == archived, 'runtime_deployment_resource_source_changed')
    directory.mkdir()
    library_directory = directory/'lib'
    library_directory.mkdir()
    compiler_directory = directory/'compiler'
    compiler_directory.mkdir()
    for row in archive['files'].values():
        if row.get('deploy_private'):
            materialize(row['object'], library_directory/row['soname'], archive_root)
    console = originals['NeuroModelerConsole']
    original_ini = archive['files'][console['app_ini']['sha256']]
    materialize(original_ini['object'], directory/'original-app.ini', archive_root)
    text = (directory/'original-app.ini').read_text(encoding='utf8')
    original_resources = console['build_flags']['NMSDK_RESOURCE_ROOT']
    require(text.count(original_resources) == 4, 'runtime_deployment_unknown_resource_ini')
    ini = directory/'NeuroModelerConsole.ini'
    with ini.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text.replace(original_resources,str(resources)))
    compiler = compiler_directory/'original-build-compiler.bin'
    materialize(archive['files'][console['compiler']['sha256']]['object'],compiler,archive_root)
    environment = {'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':str(library_directory)}
    deployed = {}
    for name, original in originals.items():
        if name not in names:
            continue
        require(original['app_ini']['sha256'] == console['app_ini']['sha256'] and
                original['compiler']['sha256'] == console['compiler']['sha256'],
                'runtime_deployment_mixed_build_inputs')
        executable = directory/name
        materialize(archive['files'][original['executable']['sha256']]['object'],executable,archive_root)
        executable.chmod(0o755)
        with applied_loader_environment({'loader_environment':environment}):
            dependencies = resolved_libraries(executable)
        expected_private = {archive['files'][r['sha256']]['soname']:r['sha256']
                            for r in original['resolved_libraries']
                            if archive['files'][r['sha256']].get('deploy_private')}
        actual_private = {Path(r['path']).name:r['sha256'] for r in dependencies
                          if Path(r['path']).parent == library_directory}
        require(actual_private == expected_private, 'runtime_deployment_private_libraries_changed')
        runtime = copy.deepcopy(original)
        runtime.update(executable=file_record(executable),app_ini=file_record(ini),
            compiler={**file_record(compiler),'version':original['compiler']['version']},
            resolved_libraries=dependencies,loaded_process_files=None,loader_environment=environment,
            deployment=dict(original_runtime_fingerprint=original['runtime_fingerprint'],
                original_executable_sha256=original['executable']['sha256'],
                original_compiler_is_archived_build_provenance=True,
                resources_relocated_through_app_ini=True,system_loader_and_libc_not_replaced=True,
                native_process_admission_pending=True,
                actual_resource_root=str(resources),
                archived_resource_source=archive['manifests'][variant+'/'+name].get('resource_source')))
        runtime['runtime_identity'] = runtime_content_identity(runtime)
        runtime['runtime_fingerprint'] = digest_json(runtime['runtime_identity'])
        verify_runtime(runtime)
        deployed[name] = runtime
    return deployed


def retain_transferred_console(manifest_path, namespace_path, source_before_path, build_terminal_path,
                               staged_files, sdk, archive_root, *, maximum_unique_bytes):
    """Retain verified transferred bytes from a closed Console-only build.

    Original paths and compiler provenance are unchanged. The receiving worker
    verifies a complete matching source namespace, every transferred file and
    resource byte. It does not claim to have rebuilt or freshly observed the
    producing worker's former kernel process.
    """
    manifest_path, namespace_path, sdk = Path(manifest_path), Path(namespace_path), Path(sdk).resolve(strict=True)
    original = load(manifest_path); namespace = load(namespace_path)
    terminal = load(Path(build_terminal_path)); before = load(Path(source_before_path))
    require(terminal['execution'] == 'completed' and terminal['validity'] == 'valid' and terminal['source_unchanged'] and
            terminal['built_targets'] == ['NeuroModelerConsole'] and
            before == original['source_closure'] == source_closure(sdk), 'runtime_transfer_closed_build_source')
    require(original['runtime_identity'] == runtime_content_identity(original) and
            original['runtime_fingerprint'] == digest_json(original['runtime_identity']), 'runtime_transfer_original_fingerprint')
    actual = {}
    for folder, directories, names in os.walk(sdk):
        directories[:] = [n for n in directories if n != '.git']
        for name in names:
            if name == '.git':continue
            path = Path(folder)/name
            require(not path.is_symlink(), 'runtime_transfer_source_alias')
            record = file_record(path)
            actual[path.relative_to(sdk).as_posix()] = dict(bytes=record['size'], sha256=record['sha256'])
    require(actual == namespace, 'runtime_transfer_complete_source_namespace_changed')
    resources = resource_source(sdk/'Bin')
    require(resources['files'] == {name[4:]:row for name,row in namespace.items() if name.startswith('Bin/')},
            'runtime_transfer_resource_namespace_changed')
    staged = Path(staged_files).resolve(strict=True); files = {}
    for role, records in [('executable',[original['executable']]), ('app_ini',[original['app_ini']]),
                          ('compiler',[original['compiler']]), ('resolved_library',original['resolved_libraries'])]:
        for record in records:
            digest = record['sha256']; require(re.fullmatch('[0-9a-f]{64}', digest) is not None, 'runtime_transfer_digest')
            path = staged/digest
            require(not path.is_symlink() and path.resolve(strict=True).parent == staged, 'runtime_transfer_file_alias')
            observed = file_record(path)
            require((observed['size'],observed['sha256']) == (record['size'],digest), 'runtime_transfer_file_changed')
            row = files.setdefault(digest, dict(size=record['size'], source_paths=[], roles=[]))
            if record['path'] not in row['source_paths']:row['source_paths'].append(record['path'])
            if role not in row['roles']:row['roles'].append(role)
            if role == 'resolved_library':
                name = soname(path)
                require(row.get('soname',name) == name, 'runtime_transfer_soname_collision')
                row.update(soname=name, deploy_private=name not in SYSTEM_SONAMES)
    require(type(maximum_unique_bytes) is int and 0 < sum(v['size'] for v in files.values()) <= maximum_unique_bytes,
            'runtime_transfer_byte_budget')
    for digest, row in files.items():
        row['object'] = store(staged/digest, archive_root)
        require((row['object']['bytes'],row['object']['sha256']) == (row['size'],digest), 'runtime_transfer_stored_bytes')
    proof = {name:store(Path(path),archive_root) for name,path in dict(
        original_runtime=manifest_path, closed_build_namespace=namespace_path,
        closed_build_source=source_before_path, closed_build_terminal=build_terminal_path).items()}
    require(source_closure(sdk) == before, 'runtime_transfer_source_changed_after_copy')
    return dict(kind='timelearner_built_native_runtime_archive', schema_version=2, console_only=True,
        manifests={'baseline/NeuroModelerConsole':dict(original=original, object=proof['original_runtime'],
            compiled_source_root=str(Path(original['build_flags']['NMSDK_RESOURCE_ROOT']).parent),
            verified_source_copy=str(sdk), resource_source=resources)}, files=files,
        unique_bytes=sum(v['size'] for v in files.values()), retained_closed_build=proof,
        original_compiler_bytes_retained=True, deploy_system_loader_and_libc=False,
        full_process_loaded_library_closure_attested=False, relocated_runtime_admitted=False,
        new_native_model_execution=False, scientific_verdict=None)
