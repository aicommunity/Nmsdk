"""Explicit identities for a new study, independent of historical defaults.

References bind immutable bytes to a logical archive. A context additionally
binds one physical storage and is required for every study-archive operation.
Replica contexts share archive_id, but never storage_id. No process-global
environment or historical archive marker is changed here.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import uuid

from .native_evidence import parse_json_bytes, require

ARCHIVE_KIND = 'nmsdk_structtrain_external_experiment_archive'
STORAGE_KIND = 'nmsdk_research_archive_storage'
REFERENCE_KIND = 'nmsdk_structtrain_external_object'
REFERENCE_KEYS = {'kind', 'schema_version', 'study_id', 'archive_id',
                  'object', 'sha256', 'bytes'}


def _identity(study_id, archive_id, storage_id=None):
    require(type(study_id) is str and
            re.fullmatch(r'[a-z][a-z0-9-]{0,79}', study_id) is not None,
            'study_archive_study_identity')
    for value in (archive_id,) if storage_id is None else (archive_id, storage_id):
        require(type(value) is str, 'study_archive_uuid')
        try:
            parsed = uuid.UUID(value)
        except ValueError:
            raise ValueError('study_archive_uuid') from None
        require(str(parsed) == value, 'study_archive_uuid')


def _path(root):
    path = Path(root).absolute()
    require(not any(p.is_symlink() or getattr(p, 'is_junction', lambda: False)()
                    for p in (path, *path.parents)), 'study_archive_root_alias')
    # Windows resolves a mapped drive (E:) to its UNC provider. This is a
    # declared volume alias, unlike a filesystem symlink/junction above.
    return path.resolve(strict=False)


def validate_reference(record):
    require(type(record) is dict and set(record) == REFERENCE_KEYS and
            record.get('kind') == REFERENCE_KIND and
            type(record.get('schema_version')) is int and record['schema_version'] == 3,
            'archive_reference_schema')
    _identity(record['study_id'], record['archive_id'])
    require(type(record['sha256']) is str and
            re.fullmatch('[0-9a-f]{64}', record['sha256']) is not None,
            'archive_reference_digest')
    require(type(record['bytes']) is int and record['bytes'] >= 0,
            'archive_reference_bytes')
    require(record['object'] == 'objects/sha256/'+record['sha256'][:2]+'/'+record['sha256'],
            'archive_reference_object')
    return record


@dataclass(frozen=True)
class ArchiveContext:
    root: Path
    study_id: str
    archive_id: str
    storage_id: str
    role: str

    def checked(self):
        _identity(self.study_id, self.archive_id, self.storage_id)
        require(self.role in ('primary', 'replica'), 'study_archive_storage_role')
        path = _path(self.root)
        require(path.is_dir() and path.resolve(strict=True) == path,
                'study_archive_root_not_canonical')
        expected_archive = dict(kind=ARCHIVE_KIND, schema_version=2,
                                study_id=self.study_id, archive_id=self.archive_id)
        expected_storage = dict(kind=STORAGE_KIND, schema_version=1,
                                study_id=self.study_id, archive_id=self.archive_id,
                                storage_id=self.storage_id, role=self.role)
        for name, expected in [('archive.root.json', expected_archive),
                               ('study.root.json', expected_storage)]:
            marker = path/name
            require(not marker.is_symlink() and
                    not getattr(marker, 'is_junction', lambda: False)() and
                    marker.stat().st_size <= 4096, 'study_archive_marker_scope')
            with marker.open('rb') as stream:
                actual = stream.read(4097)
            value = parse_json_bytes(actual)
            require(len(actual) <= 4096 and type(value) is dict and
                    set(value) == set(expected) and
                    all(type(value[k]) is type(v) and value[k] == v for k, v in expected.items()),
                    'study_archive_root_identity_mismatch')
        return path

    def reference(self, digest, size):
        return validate_reference(dict(kind=REFERENCE_KIND, schema_version=3,
            study_id=self.study_id, archive_id=self.archive_id,
            object='objects/sha256/'+digest[:2]+'/'+digest, sha256=digest, bytes=size))


def initialize(root, *, study_id, archive_id, storage_id, role):
    """Exclusively initialize an empty root; never adopt somebody else's data."""
    from .generated_metadata import write_json_record
    _identity(study_id, archive_id, storage_id)
    require(role in ('primary', 'replica'), 'study_archive_storage_role')
    path = _path(root)
    require(path.parent.resolve(strict=True) == path.parent,
            'study_archive_parent_not_canonical')
    if path.exists():
        require(path.is_dir() and not any(path.iterdir()), 'study_archive_root_not_empty')
    else:
        path.mkdir()
    write_json_record(path/'archive.root.json',
        dict(kind=ARCHIVE_KIND, schema_version=2, study_id=study_id, archive_id=archive_id),
        output_root=path)
    write_json_record(path/'study.root.json',
        dict(kind=STORAGE_KIND, schema_version=1, study_id=study_id, archive_id=archive_id,
             storage_id=storage_id, role=role), output_root=path)
    context = ArchiveContext(path, study_id, archive_id, storage_id, role)
    context.checked()
    return context


def store(source, context):
    from . import external_archive as archive
    require(isinstance(context, ArchiveContext), 'study_archive_explicit_context_required')
    root = context.checked()
    source = _path(source)
    record = archive._store_at_root(source, root, schema_version=3, study_context=context)
    context.checked()
    return record


def resolve(record, context):
    from . import external_archive as archive
    validate_reference(record)
    require(isinstance(context, ArchiveContext), 'study_archive_explicit_context_required')
    require((record['study_id'], record['archive_id']) ==
            (context.study_id, context.archive_id), 'study_archive_reference_identity_mismatch')
    path = archive._resolve_at_root(record, context.checked())
    context.checked()
    return path


def replicate(record, source_context, target_context):
    """Copy verified bytes without granting completion or deleting the source."""
    require(source_context.storage_id != target_context.storage_id,
            'study_archive_replica_same_storage')
    require(target_context.role == 'replica', 'study_archive_replica_role_required')
    require((source_context.study_id, source_context.archive_id) ==
            (target_context.study_id, target_context.archive_id),
            'study_archive_replica_identity_mismatch')
    copied = store(resolve(record, source_context), target_context)
    require(copied == record, 'study_archive_replica_content_mismatch')
    resolve(record, source_context)
    resolve(record, target_context)
    return dict(kind='nmsdk_study_object_replication', schema_version=1,
                reference=record, source_storage_id=source_context.storage_id,
                target_storage_id=target_context.storage_id,
                all_destinations_verified=True, source_files_deleted=0)
