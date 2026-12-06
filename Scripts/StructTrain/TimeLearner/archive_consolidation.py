"""Verified Data4 consolidation operations; originals are never deleted here.

The caller supplies reservations and process/disk limits. Mirroring and
activating a relocation are separate operations: a copied payload alone must
not silently change the meaning of an old reference.
"""
import argparse
import json
from pathlib import Path
import re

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
        path = archive.resolve(reference, primary, data_root=secondary)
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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['mirror-data2'])
    parser.add_argument('--archive-root', type=Path, required=True)
    parser.add_argument('--data-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    result = mirror_data2(args.archive_root, args.data_root, args.output)
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
