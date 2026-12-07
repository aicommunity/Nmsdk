"""DendrTimeLearner-2 preparation; this module never starts a Native model.

Storage identities are persisted before initialization. All scientific jobs
remain unbound until their source, runtime and resource admissions exist.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil

from . import external_archive
from .generated_metadata import write_json_record
from .native_evidence import load, require
from .study_archive import ArchiveContext, initialize, replicate

STUDY_ID = 'dendr-timelearner2'
BASELINE_ROOT = 'e51baba427c31b67e6784bf2499a93b06c14f62e'
DISK_FLOOR_BYTES = 64*1024**3


def contexts(configuration):
    require(configuration.get('kind') == 'dendr_timelearner2_storage_configuration' and
            type(configuration.get('schema_version')) is int and configuration['schema_version'] == 1 and
            configuration.get('study_id') == STUDY_ID, 'dendr_storage_configuration')
    result = {}
    require(set(configuration['locations']) <= {'primary', 'replica'} and
            'primary' in configuration['locations'], 'dendr_storage_locations')
    for role, row in configuration['locations'].items():
        require(set(row) == {'root', 'storage_id', 'volume_evidence'}, 'dendr_storage_location_fields')
        require(type(row['volume_evidence']) is dict and
                set(row['volume_evidence']) == {'provider', 'volume_serial'} and
                all(type(v) is str and bool(v) for v in row['volume_evidence'].values()),
                'dendr_storage_volume_evidence')
        result[role] = ArchiveContext(Path(row['root']).absolute(), STUDY_ID,
            configuration['archive_id'], row['storage_id'], role)
    if 'replica' in result:
        require(result['primary'].storage_id != result['replica'].storage_id,
                'dendr_storage_duplicate_identity')
        left, right = [configuration['locations'][role]['volume_evidence']
                       for role in ('primary', 'replica')]
        require(left and right and left != right, 'dendr_storage_replica_volume_not_distinct')
    return result


def initialize_storage(configuration):
    """Initialize declared roots, or verify those of this exact configuration."""
    selected = contexts(configuration)
    rows = {}
    for role, context in selected.items():
        path = context.root
        volume = path if path.exists() else path.parent
        try:
            free = shutil.disk_usage(volume).free
        except OSError as error:
            if role == 'primary':
                raise
            rows[role] = dict(status='deferred_unavailable', reason=str(error),
                             storage_id=context.storage_id)
            continue
        if free < DISK_FLOOR_BYTES + 1024**2:
            require(role != 'primary', 'dendr_primary_storage_disk_floor')
            rows[role] = dict(status='deferred_low_space', free_bytes=free,
                             minimum_free_bytes=DISK_FLOOR_BYTES, storage_id=context.storage_id)
            continue
        marker_names = ('archive.root.json', 'study.root.json')
        present = [bool((path/name).exists()) for name in marker_names]
        if any(present):
            require(all(present), 'dendr_storage_partial_initialization')
            context.checked()
        else:
            initialize(path, study_id=context.study_id, archive_id=context.archive_id,
                       storage_id=context.storage_id, role=context.role)
        for name in ('incoming', 'objects', 'runs', 'replication', 'historical-input-cache'):
            (path/name).mkdir(exist_ok=True)
        context.checked()
        rows[role] = dict(status='initialized_and_verified', storage_id=context.storage_id,
                         root=str(path), free_bytes=free)
    return dict(kind='dendr_timelearner2_storage_initialization', schema_version=1,
                study_id=STUDY_ID, archive_id=configuration['archive_id'], locations=rows,
                native_calls=0, scientific_verdict=None)


def storage_roundtrip(configuration, source):
    """Real byte verification. No source deletion and no scientific verdict."""
    selected = contexts(configuration)
    source = Path(source)
    require(shutil.disk_usage(selected['primary'].checked()).free >=
            DISK_FLOOR_BYTES+2*source.stat().st_size+1024**2,
            'dendr_primary_storage_disk_floor')
    reference = external_archive.store(source, selected['primary'])
    primary = external_archive.resolve(reference, selected['primary'])
    replica = dict(status='not_configured')
    if 'replica' in selected:
        target = selected['replica']
        needed = 2*reference['bytes']+1024**2
        try:
            if shutil.disk_usage(target.root.parent).free < DISK_FLOOR_BYTES+needed:
                replica = dict(status='deferred_low_space', references=[reference])
            elif not target.root.is_dir():
                replica = dict(status='deferred_not_initialized', references=[reference])
            else:
                replica = dict(status='verified', receipt=replicate(reference, selected['primary'], target))
        except OSError as error:
            replica = dict(status='deferred_unavailable', reason=str(error), references=[reference])
    return dict(kind='dendr_timelearner2_storage_roundtrip', schema_version=1,
                study_id=STUDY_ID, reference=reference, primary_verified_path=str(primary),
                replica=replica, source_files_deleted=0, native_calls=0, scientific_verdict=None)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    for action in ('initialize-storage', 'verify-storage'):
        command = commands.add_parser(action)
        command.add_argument('configuration', type=Path)
        command.add_argument('output', type=Path)
    commands.choices['verify-storage'].add_argument('source', type=Path)
    args = parser.parse_args(argv)
    configuration = load(args.configuration)
    result = (initialize_storage(configuration) if args.action == 'initialize-storage'
              else storage_roundtrip(configuration, args.source))
    require(args.output.parent.is_dir(), 'dendr_output_parent_required')
    write_json_record(args.output, result, output_root=args.output.parent)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
