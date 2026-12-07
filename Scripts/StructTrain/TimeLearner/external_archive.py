"""Immutable experiment objects on M40; Git contains small checked references.

This module never deletes sources, rewrites Git, starts SSH or uploads results.
Run the store operation on the mounted archive, then publish its JSON reference.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from .native_evidence import load, require

ARCHIVE_KIND = 'nmsdk_structtrain_external_experiment_archive'
REFERENCE_KIND = 'nmsdk_structtrain_external_object'
DEFAULT_ROOT = '/media/user/Data/Nmsdk-StructTrainExpArchive'
ROOT_ENV = 'NMSDK_STRUCTTRAIN_ARCHIVE_ROOT'
SMB_WINDOWS_ROOT = '//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive'
SMB_LINUX_ROOT = '/mnt/disk4tb/Nmsdk-StructTrainExpArchive'
DATA_KIND = 'nmsdk_structtrain_shared_working_data'
DATA_STORAGE_ID = '53aa6baa-14da-4688-b16c-7bbd52b8dae3'
DATA_ENV = 'NMSDK_STRUCTTRAIN_DATA_ROOT'
DATA_LINUX_ROOT = '/mnt/disk2tb/Nmsdk-StructTrainExpData'
DATA_WINDOWS_ROOT = '//10.245.1.15/E/Nmsdk-StructTrainExpData'


def _configured_root(root):
    if root is not None:
        return root
    if os.environ.get(ROOT_ENV):
        return os.environ[ROOT_ENV]
    if os.name == 'nt':
        return SMB_WINDOWS_ROOT
    return DEFAULT_ROOT if Path(DEFAULT_ROOT).is_dir() else SMB_LINUX_ROOT


def _native_path(value, *, long_descendants=False):
    """Use extended Windows paths for long files or a tree with long members.

    An archive destination can be short while a member exceeds MAX_PATH.
    Qualify that root before appending members so containment comparisons and
    filesystem operations use one consistent namespace throughout the tree.
    """
    path = Path(value)
    if os.name == 'nt':
        absolute = str(path.absolute())
        slash = chr(92)
        prefix = slash*2+'?'+slash
        if (long_descendants or len(absolute) >= 240) and not absolute.startswith(prefix):
            return Path(prefix+'UNC'+slash+absolute[2:] if absolute.startswith(slash*2)
                        else prefix+absolute)
    return path


def _sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024**2), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _root(root):
    root = Path(root).absolute()
    require(not any(p.is_symlink() for p in (root, *root.parents)), 'archive_root_symlink')
    root = root.resolve(strict=True)
    marker = load(root/'archive.root.json')
    require(marker.get('kind') == ARCHIVE_KIND and marker.get('schema_version') == 1,
            'archive_root_identity_mismatch')
    require(marker.get('authoritative_root') == DEFAULT_ROOT, 'archive_root_identity_mismatch')
    return root


def validate_reference(record):
    if type(record) is dict and type(record.get('schema_version')) is int and record['schema_version'] == 3:
        from .study_archive import validate_reference as validate_study_reference
        return validate_study_reference(record)
    require(type(record) is dict and record.get('kind') == REFERENCE_KIND
            and type(record.get('schema_version')) is int and record['schema_version'] in (1, 2),
            'archive_reference_schema')
    if record['schema_version'] == 2:
        require(set(record) == {'kind', 'schema_version', 'archive_root', 'object', 'sha256', 'bytes', 'storage'},
                'archive_reference_schema')
        require(record['storage'] == {'kind': DATA_KIND, 'storage_id': DATA_STORAGE_ID},
                'archive_reference_storage')
    require(type(record.get('sha256')) is str and
            re.fullmatch('[0-9a-f]{64}', record['sha256']) is not None,
            'archive_reference_digest')
    require(type(record.get('bytes')) is int and record['bytes'] >= 0,
            'archive_reference_bytes')
    require(record.get('archive_root') == DEFAULT_ROOT, 'archive_reference_root')
    prefix = 'objects/sha256/' if record['schema_version'] == 1 else 'archive/objects/sha256/'
    require(record.get('object') == prefix+record['sha256'][:2]+'/'+record['sha256'],
            'archive_reference_object')
    return record


def _data_root(root=None):
    configured = root if root is not None else os.environ.get(DATA_ENV)
    if configured is None:
        configured = DATA_WINDOWS_ROOT if os.name == 'nt' else DATA_LINUX_ROOT
    requested = Path(configured).absolute()
    require(not any(p.is_symlink() or getattr(p, 'is_junction', lambda: False)()
                    for p in (requested, *requested.parents)), 'archive_data_root_alias')
    result = requested.resolve(strict=True)
    marker = load(result/'data.root.json')
    require(type(marker) is dict and marker.get('kind') == DATA_KIND and
            type(marker.get('schema_version')) is int and marker['schema_version'] == 1 and
            marker.get('storage_id') == DATA_STORAGE_ID, 'archive_data_root_identity_mismatch')
    return result


def _resolve_at_root(record, root):
    validate_reference(record)
    path = root/record['object']
    require(not any(p.is_symlink() or getattr(p, 'is_junction', lambda: False)()
                    for p in (path, *path.parents)), 'archive_object_symlink')
    require(path.is_file() and path.stat().st_size == record['bytes'], 'archive_object_missing_or_size')
    require(_sha(path) == record['sha256'], 'archive_object_digest')
    return path


def resolve(record, root=None, *, data_root=None):
    """Return a verified, read-only source path; never trust a server path alone."""
    record = validate_reference(record)
    if record['schema_version'] == 3:
        from .study_archive import resolve as resolve_study
        require(data_root is None, 'study_archive_legacy_data_root_forbidden')
        return resolve_study(record, root)
    if record['schema_version'] == 1:
        return _resolve_at_root(record, _root(_configured_root(root)))
    # A recorded, fully verified relocation can make an old schema2 reference
    # independent of disk2tb. Mere presence of a same-named primary object is
    # insufficient; without the relocation record the original contract holds.
    candidate = Path(_configured_root(root)).absolute()
    index = candidate/'relocations'/('data2-'+DATA_STORAGE_ID+'.json')
    relocation_available = root is not None
    if not relocation_available:
        try:
            relocation_available = index.exists()
        except OSError:
            # An optional primary mount must not make an explicitly selected,
            # independently verified Data2 volume unusable. Explicit primary
            # roots and any present-but-invalid relocation still fail closed.
            relocation_available = False
    if relocation_available:
        primary = _root(candidate)
        relocated = _relocated_data2(record, primary)
        if relocated is not None:
            return relocated
    return _resolve_at_root(record, _data_root(data_root))


def _relocated_data2(record, root):
    index = root/'relocations'/('data2-'+DATA_STORAGE_ID+'.json')
    if not index.exists():
        return None
    require(not any(p.is_symlink() or getattr(p, 'is_junction', lambda: False)()
                    for p in (index, *index.parents)), 'archive_relocation_alias')
    require(index.stat().st_size <= 4096, 'archive_relocation_index_budget')
    value = load(index)
    require(type(value) is dict and set(value) == {'kind', 'schema_version', 'source_storage', 'inventory'}
            and value['kind'] == 'nmsdk_archive_storage_relocation' and value['schema_version'] == 1
            and value['source_storage'] == record['storage'], 'archive_relocation_index_schema')
    inventory = validate_reference(value['inventory'])
    require(inventory['schema_version'] == 1 and inventory['bytes'] <= 16*1024**2,
            'archive_relocation_inventory_schema')
    manifest = load(_resolve_at_root(inventory, root))
    require(manifest.get('kind') == 'nmsdk_verified_storage_mirror' and
            manifest.get('schema_version') == 1 and manifest.get('source_storage') == record['storage']
            and manifest.get('target_archive_root') == DEFAULT_ROOT and
            manifest.get('all_destinations_verified') is True and
            type(manifest.get('objects')) is list, 'archive_relocation_inventory_schema')
    require(all(type(r) is dict and set(r) == {'source', 'target'} and
                type(r['source']) is dict and type(r['target']) is dict
                for r in manifest['objects']), 'archive_relocation_mapping_schema')
    for row in manifest['objects']:
        validate_reference(row['source']);validate_reference(row['target'])
    matches = [r for r in manifest['objects'] if r['source']['sha256'] == record['sha256']]
    require(len(matches) <= 1, 'archive_relocation_duplicate_identity')
    if not matches:
        return None
    row = matches[0];target = validate_reference(row['target'])
    require(row['source'] == record and target['schema_version'] == 1 and
            target['sha256'] == record['sha256'] and target['bytes'] == record['bytes'],
            'archive_relocation_reference_identity')
    return _resolve_at_root(target, root)


def store(source, root=None):
    """Copy exact bytes, verify the destination, and return a Git-sized reference."""
    from .study_archive import ArchiveContext, store as store_study
    if isinstance(root, ArchiveContext):
        return store_study(source, root)
    return _store_at_root(source, _root(_configured_root(root)), schema_version=1)


def store_data2(source, data_root=None):
    """Explicit overflow placement; never silently relocate a schema1 object.

    The caller owns the source and must reserve the real data volume, including
    staging space. No source or existing object is removed by this operation.
    """
    return _store_at_root(source, _data_root(data_root), schema_version=2)


def _store_at_root(source, root, *, schema_version, study_context=None):
    source = _native_path(source).resolve(strict=True)
    require(source.is_file(), 'archive_source_not_file')
    require(schema_version in (1, 2, 3) and
            ((schema_version == 3) == (study_context is not None)), 'archive_store_context_schema')
    prefix = 'objects/sha256/' if schema_version in (1, 3) else 'archive/objects/sha256/'
    directory = root/prefix
    require(not any(p.is_symlink() or getattr(p, 'is_junction', lambda: False)()
                    for p in (directory, *directory.parents)), 'archive_object_symlink')
    directory.mkdir(parents=True, exist_ok=True)
    require(not any(p.is_symlink() for p in (directory, *directory.parents)), 'archive_object_symlink')
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=directory, prefix='.incoming-', delete=False) as target:
            temporary = Path(target.name)
            digest = hashlib.sha256(); count = 0
            with source.open('rb') as stream:
                while chunk := stream.read(1024**2):
                    target.write(chunk); digest.update(chunk); count += len(chunk)
            target.flush(); os.fsync(target.fileno())
        digest = digest.hexdigest()
        require(source.stat().st_size == count and _sha(source) == digest,
                'archive_source_changed_during_copy')
        record = {'kind': REFERENCE_KIND, 'schema_version': schema_version,
                  'archive_root': DEFAULT_ROOT, 'object': prefix+digest[:2]+'/'+digest,
                  'sha256': digest, 'bytes': count}
        if schema_version == 2:
            record['storage'] = {'kind': DATA_KIND, 'storage_id': DATA_STORAGE_ID}
        elif schema_version == 3:
            require(study_context.checked() == root, 'study_archive_store_context_root')
            record = study_context.reference(digest, count)
        target = root/record['object']; target.parent.mkdir(exist_ok=True)
        require(not target.parent.is_symlink(), 'archive_object_symlink')
        # Hard-link creation is exclusive and atomic. Existing objects are never
        # replaced, including when a concurrent store chose the same digest.
        try:
            os.link(temporary, target)
        except FileExistsError:
            pass
        # The target now owns the complete, exclusively published inode (or
        # was already present). Release our staging name before opening it:
        # CIFS can reject that open while both names remain cached. Existing
        # objects are still never replaced and must pass the full readback.
        temporary.unlink()
        temporary = None
        _resolve_at_root(record, root)
        return record
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def locate(path, root=None):
    """Compatibility for materialized bundles: original bytes or a checked sidecar."""
    path = _native_path(path)
    if path.is_file():
        return path
    sidecar = path.with_name(path.name+'.archive.json')
    require(sidecar.is_file(), 'archive_reference_missing:'+str(path))
    return resolve(load(sidecar), root)


def logical_file_names(directory):
    """Original package namespace, with explicit references instead of payloads."""
    result = set()
    directory = Path(directory)
    for path in directory.rglob('*'):
        require(not path.is_symlink(), 'archive_package_symlink')
        if not path.is_file():
            continue
        name = path.relative_to(directory).as_posix()
        if name.endswith('.archive.json'):
            validate_reference(load(path))
            name = name[:-len('.archive.json')]
        result.add(name)
    return result


def materialize(reference, output, root=None, *, data_root=None):
    """Create an explicit local cache file for native tools requiring a filename."""
    source = resolve(reference, root, data_root=data_root)
    output = _native_path(output).absolute()
    require('.git' not in output.parts, 'archive_materialization_inside_git_metadata')
    require(not any(p.is_symlink() for p in (output, *output.parents)), 'archive_cache_symlink')
    if output.exists():
        require(output.is_file() and output.stat().st_size == reference['bytes']
                and _sha(output) == reference['sha256'], 'archive_cache_collision')
        return output
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, prefix='.archive-cache-', delete=False) as target:
            temporary = Path(target.name)
            with source.open('rb') as stream:
                for chunk in iter(lambda: stream.read(1024**2), b''):
                    target.write(chunk)
            target.flush(); os.fsync(target.fileno())
        require(temporary.stat().st_size == reference['bytes'] and _sha(temporary) == reference['sha256'],
                'archive_cache_copy_digest')
        os.link(temporary, output)
        return output
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def prepare_publication(source, output, root=None):
    """Archive a closed package and create a small Git publication directory.

    The original package namespace lives under output/package. Its historical
    checksums remain unchanged; the separate outer manifest lists physical Git
    files, including references. No Git index or remote is modified here.
    """
    from .history_guard import artifact_policy
    from .publisher import _new_report_artifact_policy
    source = Path(source).resolve(strict=True); requested = Path(output).absolute()
    require(not any(p.is_symlink() for p in (requested, *requested.parents)), 'archive_publication_output_symlink')
    output = requested.resolve()
    require(source.is_dir() and not output.exists() and not output.is_symlink(), 'archive_publication_new_directory_required')
    require(not output.is_relative_to(source) and not source.is_relative_to(output), 'archive_publication_overlapping_directories')
    paths = []
    for path in source.rglob('*'):
        require(not path.is_symlink(), 'archive_publication_source_symlink')
        if path.is_file():
            paths.append(path)
    require(paths, 'archive_publication_empty_package')
    output.mkdir(parents=True, exist_ok=False)
    physical = {}; originals = {}; external = 0
    for path in sorted(paths):
        name = path.relative_to(source).as_posix()
        if name.endswith('.archive.json'):
            resolve(load(path), root)
        reference = store(path, root); originals[name] = reference
        with path.open('rb') as stream:
            header = stream.read(512)
        externalize = False
        try:
            artifact_policy('Reports/StructTrain/TimeLearner/prepared/package/'+name,
                            reference['bytes'], header)
            _new_report_artifact_policy('Reports/StructTrain/TimeLearner/prepared/package/'+name,
                '100755' if os.name != 'nt' and path.stat().st_mode & 0o111 else '100644', header)
        except ValueError:
            externalize = True
        relative = 'package/'+name+('.archive.json' if externalize else '')
        require(relative not in physical, 'archive_publication_reference_path_collision')
        target = output/relative; target.parent.mkdir(parents=True, exist_ok=True)
        require(not target.exists(), 'archive_publication_reference_path_collision')
        raw = ((json.dumps(reference, sort_keys=True, indent=2)+'\n').encode() if externalize else path.read_bytes())
        if not externalize:
            require(hashlib.sha256(raw).hexdigest() == reference['sha256'], 'archive_publication_source_changed')
        target.write_bytes(raw); physical[relative] = hashlib.sha256(raw).hexdigest()
        external += externalize
    for name, record in originals.items():
        require((source/name).stat().st_size == record['bytes'] and _sha(source/name) == record['sha256'],
                'archive_publication_source_changed')
    require({p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file()} == set(originals),
            'archive_publication_source_namespace_changed')
    inventory = (json.dumps(physical, sort_keys=True, indent=2)+'\n').encode()
    (output/'SHA256SUMS.json').write_bytes(inventory)
    return {'kind': 'nmsdk_external_archive_publication_view', 'schema_version': 1,
            'files_archived': len(originals), 'payloads_externalized': external,
            'manifest': str(output/'SHA256SUMS.json'), 'manifest_sha256': hashlib.sha256(inventory).hexdigest(),
            'scientific_verdict': None}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', default=None)
    parser.add_argument('--data-root', default=None)
    actions = parser.add_subparsers(dest='action', required=True)
    actions.add_parser('store').add_argument('source', type=Path)
    actions.add_parser('store-data2').add_argument('source', type=Path)
    actions.add_parser('verify').add_argument('reference', type=Path)
    cache = actions.add_parser('materialize')
    cache.add_argument('reference', type=Path); cache.add_argument('output', type=Path)
    publication = actions.add_parser('prepare-publication')
    publication.add_argument('source', type=Path); publication.add_argument('output', type=Path)
    arguments = parser.parse_args(argv)
    require(arguments.data_root is None or arguments.action in ('store-data2', 'verify', 'materialize'),
            'archive_data2_option_not_supported_for_action')
    if arguments.action == 'store':
        result = store(arguments.source, arguments.root)
    elif arguments.action == 'store-data2':
        require(arguments.root is None, 'archive_data2_requires_data_root_option')
        result = store_data2(arguments.source, arguments.data_root)
    elif arguments.action == 'verify':
        result = {'verified_path': str(resolve(load(arguments.reference), arguments.root, data_root=arguments.data_root))}
    elif arguments.action == 'materialize':
        result = {'cache_path': str(materialize(load(arguments.reference), arguments.output, arguments.root, data_root=arguments.data_root))}
    else:
        result = prepare_publication(arguments.source, arguments.output, arguments.root)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
