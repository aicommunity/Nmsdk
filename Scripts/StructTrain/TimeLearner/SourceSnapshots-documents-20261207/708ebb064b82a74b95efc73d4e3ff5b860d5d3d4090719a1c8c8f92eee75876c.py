"""Archive closed Git/reader acceptance evidence without executing old scripts.

This collector handles metadata acceptance, not scientific Train/Test results.
It retains object packets needed by the migration CLI, including explicitly
reused packets outside the newest control directory. Publication never removes
the source outputs, repairs their provenance, or attests the whole migration.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import traceback


def run(request):
    request = Path(request).resolve(strict=True)
    control = request.parent
    declaration = json.loads(request.read_bytes())
    for key in ('job_id', 'source_job'):
        if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', declaration[key]) is None:
            raise ValueError('acceptance_archive_job_name')
    base = Path(declaration['base'])
    actor = Path(declaration['actor'])
    source = base/'readbacks'/declaration['source_job']
    source_control = base/'requests'/declaration['source_job']
    output = base/'readbacks'/declaration['job_id']
    data = Path(declaration['data_root'])
    if control != base/'requests'/declaration['job_id'] or output.exists():
        raise ValueError('acceptance_archive_control_or_output')
    output.mkdir()
    log = (output/'worker.log').open('x', encoding='utf8', buffering=1)
    sys.stdout = sys.stderr = log
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(actor))
    from Scripts.StructTrain.TimeLearner.native_evidence import require
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations, coalesce_resource_requests
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
    from Scripts.StructTrain.TimeLearner.external_archive import _data_root, store_data2, resolve
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    pool = volume = lease = volume_lease = None

    def write(name, value):
        return write_json_record(output/name, value, output_root=output)

    def git(directory, *args):
        return subprocess.check_output(['git', '-C', str(directory), *args], stderr=subprocess.PIPE, timeout=120)

    try:
        require(declaration['kind'] == 'timelearner_closed_acceptance_primary_request'
                and type(declaration['schema_version']) is int and declaration['schema_version'] == 1,
                'acceptance_archive_schema')
        for key in ('job_id', 'source_job'):
            require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', declaration[key]) is not None,
                    'acceptance_archive_job_name')
        require(declaration['job_id'] != declaration['source_job'], 'acceptance_archive_source_is_output')
        require(file_record(control/'worker.py')['sha256'] == declaration['worker_sha256'],
                'acceptance_archive_worker_changed')
        local_limit = declaration['maximum_output_bytes']
        floor = declaration['minimum_metadata_free_bytes']
        require(type(local_limit) is int and 0 < local_limit <= 256*1024**2
                and type(floor) is int and floor >= int(1.5*1024**3), 'acceptance_archive_bounds')
        require(shutil.disk_usage(base).free >= floor+local_limit, 'acceptance_archive_local_admission')
        require(shutil.disk_usage(data).free >= 32*1024**3+local_limit, 'acceptance_archive_shared_admission')
        _data_root(data)
        before = _source_snapshot(actor, declaration['actor_commit'])
        terminal = json.loads((source/'terminal.json').read_bytes())
        source_request = json.loads((source_control/'request.json').read_bytes())
        require(terminal['execution'] == 'completed', 'acceptance_archive_source_not_completed')
        parent_state = subprocess.check_output(['systemctl', '--user', 'show', source_request['unit']+'.service',
                                               '-p', 'MainPID', '-p', 'ActiveState'], text=True, timeout=30)
        require('MainPID=0\n' in parent_state and 'ActiveState=active\n' not in parent_state,
                'acceptance_archive_source_parent_live')
        kind = declaration['source_kind']
        groups = []
        reused = []
        if kind == 'migration_cli':
            require(terminal['source_records_verified'] == declaration['expected_source_records']
                    and terminal['git_metadata_unchanged']
                    and not terminal['archived_scripts_materialized_or_executed'],
                    'acceptance_archive_migration_scope')
            groups.append(inspect(source/'process/contained'))
            require(groups[0]['all_processes_closed'], 'acceptance_archive_source_child_live')
            controls = json.loads((source_control/'declaration.json').read_bytes())
            # A later corpus may reuse packets from several accepted control
            # sets. Pin every allowed parent explicitly; never infer permission
            # from an arbitrary absolute path in the packet declaration.
            declared_controls = declaration.get('reused_control_directories',
                                                 [source_request['reused400_controls']])
            require(type(declared_controls) is list and declared_controls and
                    all(type(path) is str for path in declared_controls),
                    'acceptance_archive_reused_control_declaration')
            old_controls = [Path(path) for path in declared_controls]
            require(len(set(old_controls)) == len(old_controls) and all(
                    path.parent == base/'requests' and not path.is_symlink() and
                    path.resolve(strict=True) == path and (path/'.git').is_dir()
                    for path in old_controls), 'acceptance_archive_reused_control_alias')
            used_controls = set()
            for spec in controls['packets'].values():
                for packet in spec['packets']:
                    path = Path(packet['path'])
                    if path.is_absolute():
                        require(path.parent in old_controls, 'acceptance_archive_reused_packet_path')
                        used_controls.add(path.parent)
                        reused.append((path, packet))
            require(used_controls == set(old_controls), 'acceptance_archive_unused_reused_control')
        elif kind == 'active_readers':
            checks = json.loads((source/'checks/result.json').read_bytes())
            require(checks['execution'] == 'completed' and checks['testsRun'] == declaration['expected_tests']
                    and checks['skipped'] == checks['errors'] == checks['failures'] == 0
                    and len(checks['CLI_checks']) == declaration['expected_CLI_checks']
                    and not checks['archived_scripts_executed'] and checks['new_Native_calls'] == 0,
                    'acceptance_archive_reader_scope')
        else:
            raise ValueError('acceptance_archive_source_kind')
        resources = [dict(path=str(path), access=access) for path, access in
                     [(control, 'read'), (actor, 'read'), (source, 'read'), (source_control, 'read'), (output, 'write')]]
        resources.extend(dict(path=str(path.parent), access='read') for path, _ in reused)
        pool = Reservations.open_existing(base/'resource-reservations.sqlite3')
        volume = Reservations.open_existing(Path(declaration['data_registry']))
        lease = pool.reserve(declaration['job_id'], coalesce_resource_requests(resources), ttl_seconds=1800,
                             demands=dict(slots=1, memory_bytes=1024**3, disk_bytes=local_limit))
        volume_lease = volume.reserve(declaration['job_id'], [dict(path=str(data/'archive'), access='write')],
                                      ttl_seconds=1800, demands=dict(disk_bytes=local_limit))
        write('reservations.json', dict(main=lease, shared=volume_lease))
        write('owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(') ', 1)[1].split()[19],
                                boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), unit=declaration['unit']))
        files = {}
        originals = {}
        reused_members = {}

        def add(label, path):
            require(path.is_file() and not path.is_symlink() and label not in files,
                    'acceptance_archive_source_file_or_alias')
            files[label] = path
            originals[str(path)] = file_record(path)

        control_names = {}
        for directory in (source_control, control):
            names = set()
            for path in directory.iterdir():
                if path.name != '.git':
                    require(path.is_file() and not path.is_symlink(), 'acceptance_archive_control_namespace')
                    names.add(path.name)
            control_names[directory] = names
        for path in source_control.iterdir():
            if path.is_file():
                add('controls/'+path.name, path)
        for path in control.iterdir():
            if path.is_file():
                add('producer/'+path.name, path)
        require(git(source_control, 'rev-parse', 'HEAD').decode().strip() == declaration['source_control_commit'],
                'acceptance_archive_source_control_commit')
        for label, directory in [('source', source_control), ('producer', control)]:
            bundle = output/(label+'-controls.bundle')
            subprocess.run(['git', '-C', str(directory), 'bundle', 'create', str(bundle), 'HEAD'],
                           check=True, capture_output=True, timeout=120)
            subprocess.run(['git', '-C', str(directory), 'bundle', 'verify', str(bundle)],
                           check=True, capture_output=True, timeout=120)
            add('control-git/'+bundle.name, bundle)
        source_names = set()
        for folder, directories, names in os.walk(source):
            directories[:] = [name for name in directories if name != 'fixtures']
            for name in names:
                path = Path(folder)/name
                source_names.add(path.relative_to(source).as_posix())
                add('readbacks/'+path.relative_to(source).as_posix(), path)
        for path, packet in reused:
            record = file_record(path)
            require(record['size'] == packet['bytes'] and record['sha256'] == packet['sha256'],
                    'acceptance_archive_reused_packet_changed')
            member = 'reused-source-packets/'+path.name
            add(member, path)
            reused_members[str(path)] = member
        require(sum(value['size'] for value in originals.values()) <= min(96*1024**2, local_limit//2),
                'acceptance_archive_source_byte_bound')
        bundle = create_native_bundle(files, output/'primary', dictionary_bytes=8*1024**2, deduplicate_content=True)
        require(all(file_record(Path(path)) == record for path, record in originals.items()),
                'acceptance_archive_source_changed')
        after_names = set()
        for folder, directories, names in os.walk(source):
            directories[:] = [name for name in directories if name != 'fixtures']
            after_names.update((Path(folder)/name).relative_to(source).as_posix() for name in names)
        require(after_names == source_names and all(
            {path.name for path in directory.iterdir() if path.name != '.git'} == names
            for directory, names in control_names.items()), 'acceptance_archive_source_namespace_changed')
        require(_allocated_output_bytes(output) <= local_limit and shutil.disk_usage(base).free >= floor,
                'acceptance_archive_output_bound')
        pool.heartbeat(lease['token'], ttl_seconds=1800)
        volume.heartbeat(volume_lease['token'], ttl_seconds=1800)
        objects = {name: store_data2(output/'primary'/name, data) for name in ('bundle.json', 'primary.tar.xz')}
        for reference in objects.values():
            resolve(reference, data_root=data)
        require(_source_snapshot(actor, declaration['actor_commit']) == before, 'acceptance_archive_actor_changed')
        require(git(source_control, 'rev-parse', 'HEAD').decode().strip() == declaration['source_control_commit'],
                'acceptance_archive_source_control_changed')
        catalogue = dict(kind='timelearner_closed_acceptance_primary', schema_version=1, source_kind=kind,
                         source_control_commit=declaration['source_control_commit'], source_terminal=terminal,
                         objects=objects, members=len(bundle['members']), expanded_bytes=bundle['expanded_bytes'],
                         source_parent_state=parent_state, source_child_closure=groups,
                         source_child_closure_scope=('observed_bound_child_group' if groups else
                             'completed_blocking_reader_CLI_calls; individual_kernel_bindings_not_captured'),
                         reused_source_packet_members=reused_members,
                         regenerable_fixture_repositories_excluded=True, source_files_deleted=False,
                         archived_scripts_materialized_or_executed=False, new_Native_calls=0,
                         whole_migration_attested=False, independent_restoration_complete=False,
                         auxiliary_git_loaded_map='unknown', scientific_verdict=None)
        write('catalogue.json', catalogue)
        reference = store_data2(output/'catalogue.json', data)
        write('terminal.json', dict(execution='completed', validity='published_acceptance_objects_byte_verified',
                                    catalogue=reference, members=len(bundle['members']), expanded_bytes=bundle['expanded_bytes'],
                                    source_kind=kind, source_records_verified=terminal.get('source_records_verified'),
                                    whole_migration_attested=False, new_Native_calls=0, scientific_verdict=None))
    except BaseException as error:
        write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(), no_automatic_retry=True))
        raise
    finally:
        if volume_lease:
            volume.release(volume_lease['token'], note='Closed acceptance primary publication ended')
        if lease:
            pool.release(lease['token'], note='Metadata-only archive ended; no old script or Native executed')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', type=Path)
    args = parser.parse_args(argv)
    run(args.request)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
