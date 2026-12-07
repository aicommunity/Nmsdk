"""Verified Data4 consolidation operations; originals are never deleted here.

The caller supplies reservations and process/disk limits. Mirroring and
activating a relocation are separate operations: a copied payload alone must
not silently change the meaning of an old reference.
"""
import argparse
import json
import os
from pathlib import Path
import re
import uuid

from . import external_archive as archive
from .generated_metadata import write_json_record


def mirror_data2(archive_root, data_root, output):
    primary = archive._root(archive_root)
    secondary = archive._data_root(data_root)
    output = Path(output).absolute()
    if output.exists() or output.parent.resolve(strict=True) != output.parent:
        raise ValueError('fresh_mirror_output_required')
    if output.is_relative_to(primary) or output.is_relative_to(secondary):
        raise ValueError('mirror_control_directory_outside_archives_required')
    output.mkdir()
    paths = sorted((secondary/'archive/objects/sha256').glob('*/*'))
    source = []
    for path in paths:
        if not re.fullmatch('[0-9a-f]{64}', path.name):
            continue
        if path.is_symlink() or path.parent.name != path.name[:2] or not path.is_file():
            raise ValueError('invalid_Data2_object_namespace')
        source.append(dict(kind=archive.REFERENCE_KIND, schema_version=2,
            archive_root=archive.DEFAULT_ROOT, object=path.relative_to(secondary).as_posix(),
            sha256=path.name, bytes=path.stat().st_size,
            storage=dict(kind=archive.DATA_KIND, storage_id=archive.DATA_STORAGE_ID)))
    if not source:
        raise ValueError('empty_Data2_object_inventory')
    write_json_record(output/'source-inventory.json', dict(kind='Data2_object_inventory',
        references=source), output_root=output)
    rows = []
    for index, reference in enumerate(source):
        # Source bytes and marker are checked using the existing production API.
        path = archive._resolve_at_root(reference, secondary)
        target = archive.store(path, primary)
        if (target['sha256'], target['bytes']) != (reference['sha256'], reference['bytes']):
            raise ValueError('mirror_content_identity_changed')
        rows.append(dict(source=reference, target=target))
        if index % 25 == 0:
            print('Mirrored %d/%d objects' % (index+1, len(source)), flush=True)
    current = {p.name for p in (secondary/'archive/objects/sha256').glob('*/*')
               if re.fullmatch('[0-9a-f]{64}', p.name)}
    if current != {r['sha256'] for r in source}:
        raise ValueError('Data2_object_namespace_changed_during_mirror')
    for row in rows:
        archive.resolve(row['target'], primary)
    manifest = dict(kind='nmsdk_verified_storage_mirror', schema_version=1,
        source_storage=dict(kind=archive.DATA_KIND, storage_id=archive.DATA_STORAGE_ID),
        target_archive_root=archive.DEFAULT_ROOT, objects=rows,
        all_destinations_verified=True, original_files_removed=0)
    write_json_record(output/'mirror-inventory.json', manifest, output_root=output)
    inventory_reference = archive.store(output/'mirror-inventory.json', primary)
    result = dict(kind='nmsdk_Data2_mirror_to_Data4', schema_version=1,
        objects=len(rows), logical_bytes=sum(r['source']['bytes'] for r in rows),
        inventory_reference=inventory_reference, originals_preserved=True,
        relocation_activated=False, all_destinations_verified=True)
    write_json_record(output/'mirror-result.json', result, output_root=output)
    return result


def activate_mirror(inventory_reference, archive_root):
    """Publish a checked relocation without changing any old source document."""
    primary = archive._root(archive_root)
    archive.validate_reference(inventory_reference)
    if inventory_reference['schema_version'] != 1:
        raise ValueError('primary_mirror_inventory_required')
    manifest = json.loads(archive.resolve(inventory_reference, primary).read_bytes())
    storage = dict(kind=archive.DATA_KIND, storage_id=archive.DATA_STORAGE_ID)
    if (manifest.get('kind') != 'nmsdk_verified_storage_mirror' or
            manifest.get('schema_version') != 1 or manifest.get('source_storage') != storage or
            manifest.get('target_archive_root') != archive.DEFAULT_ROOT or
            manifest.get('all_destinations_verified') is not True or not manifest.get('objects')):
        raise ValueError('invalid_verified_mirror_inventory')
    seen = set()
    for row in manifest['objects']:
        source = archive.validate_reference(row['source']);target = archive.validate_reference(row['target'])
        if (source['schema_version'] != 2 or source['storage'] != storage or
                target['schema_version'] != 1 or source['sha256'] in seen or
                (source['sha256'], source['bytes']) != (target['sha256'], target['bytes'])):
            raise ValueError('invalid_mirror_identity_mapping')
        seen.add(source['sha256']);archive.resolve(target, primary)
    folder = primary/'relocations';folder.mkdir(exist_ok=True)
    index = folder/('data2-'+archive.DATA_STORAGE_ID+'.json')
    value = dict(kind='nmsdk_archive_storage_relocation', schema_version=1,
        source_storage=storage, inventory=inventory_reference)
    if index.exists():
        if index.is_symlink() or json.loads(index.read_bytes()) != value:
            raise ValueError('existing_relocation_requires_separate_review')
    else:
        temporary = folder/('.relocation-'+str(uuid.uuid4())+'.json')
        try:
            write_json_record(temporary, value, output_root=folder)
            try:
                os.link(temporary, index)
            except FileExistsError:
                if index.is_symlink() or json.loads(index.read_bytes()) != value:
                    raise ValueError('concurrent_relocation_publication')
        finally:
            temporary.unlink(missing_ok=True)
    return dict(kind='nmsdk_Data2_relocation_activated', objects=len(seen),
        index=str(index), inventory_reference=inventory_reference,
        source_references_unchanged=True, original_files_removed=0)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['mirror-data2', 'activate-mirror'])
    parser.add_argument('--archive-root', type=Path, required=True)
    parser.add_argument('--data-root', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--inventory-reference', type=Path)
    args = parser.parse_args(argv)
    if args.action == 'mirror-data2':
        if args.data_root is None or args.output is None:
            parser.error('mirror-data2 requires --data-root and --output')
        result = mirror_data2(args.archive_root, args.data_root, args.output)
    else:
        if args.inventory_reference is None:
            parser.error('activate-mirror requires --inventory-reference')
        result = activate_mirror(json.loads(args.inventory_reference.read_bytes()), args.archive_root)
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
