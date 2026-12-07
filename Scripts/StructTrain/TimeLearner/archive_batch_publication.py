"""Publish closed package files over an already mounted shared archive.

A live M40 coordinator owns the positive Data4 reservation in the grant. The
source caller owns its local CPU/read scope. The coordinator must observe the
foreign writer's closure before releasing its reservation; its own cgroup's
closure alone is insufficient. No automatic expiry recovery is provided here.
"""
import json
from pathlib import Path
import time

from . import external_archive as archive
from .generated_metadata import write_json_record

GRANT_BYTE_LIMITS = {1: 2*1024**3, 2: 8*1024**3, 3: 8*1024**3}


def _require(value, reason):
    if not value:
        raise ValueError(reason)


def publish(grant_path, archive_root, source_root, output, *, source_host):
    from .study_archive import ArchiveContext
    context = archive_root if isinstance(archive_root, ArchiveContext) else None
    primary = context.checked() if context is not None else archive._root(archive_root)
    grant_path = Path(grant_path).absolute()
    _require(grant_path.resolve(strict=True) == grant_path and
             grant_path.is_relative_to(primary/'operations') and not grant_path.is_symlink(),
             'archive_batch_grant_location')
    grant = json.loads(grant_path.read_bytes())
    version = grant.get('schema_version')
    if context is None:
        identity = (grant.get('kind') == 'nmsdk_Data4_publication_grant' and
                    type(version) is int and version in (1, 2) and
                    grant.get('archive_root') == archive.DEFAULT_ROOT)
    else:
        identity = (grant.get('kind') == 'nmsdk_study_publication_grant' and
                    type(version) is int and version == 3 and
                    'archive_root' not in grant and
                    grant.get('study_id') == context.study_id and
                    grant.get('archive_id') == context.archive_id and
                    grant.get('target_storage_id') == context.storage_id)
    _require(identity and
             grant.get('source_host') == source_host and grant.get('requires_foreign_writer_closure') is True and
             type(grant.get('expires_unix')) in (int,float) and time.time() < grant['expires_unix'],
             'archive_batch_grant_schema_or_expiry')
    root = Path(source_root).absolute(); output = Path(output).absolute()
    _require(root.resolve(strict=True) == root and root.is_dir() and
             str(root) == grant['source_root'] and not output.exists() and
             not output.is_relative_to(root) and output.parent.resolve(strict=True) == output.parent,
             'archive_batch_source_or_output_scope')
    items = grant['items']
    _require(type(items) is list and 0 < len(items) <= 10000 and
             type(grant['maximum_source_bytes']) is int and
             0 <= sum(r['bytes'] for r in items) <= grant['maximum_source_bytes'] <= GRANT_BYTE_LIMITS[version],
             'archive_batch_size_budget')
    names = [r['relative_path'] for r in items]
    _require(len(set(names)) == len(names), 'archive_batch_duplicate_source')
    paths = []
    for row in items:
        from .portable_primary import _name
        _name(row['relative_path'])
        p = root/row['relative_path']
        _require(p.resolve(strict=True) == p and p.is_relative_to(root) and p.is_file()
                 and not p.is_symlink(), 'archive_batch_source_alias')
        if context is not None:
            context.reference(row['sha256'], row['bytes'])
        else:
            archive.validate_reference(dict(kind=archive.REFERENCE_KIND,schema_version=1,
                archive_root=archive.DEFAULT_ROOT,object='objects/sha256/'+row['sha256'][:2]+'/'+row['sha256'],
                sha256=row['sha256'],bytes=row['bytes']))
        _require(p.stat().st_size == row['bytes'] and archive._sha(p) == row['sha256'],
                 'archive_batch_source_preimage')
        paths.append(p)
    output.mkdir()
    records = []
    for row,p in zip(items, paths):
        _require(time.time() < grant['expires_unix'], 'archive_batch_grant_expired')
        reference = archive.store(p, context if context is not None else primary)
        _require((reference['sha256'],reference['bytes']) == (row['sha256'],row['bytes']),
                 'archive_batch_published_identity')
        records.append(dict(relative_path=row['relative_path'],reference=reference))
    result = dict(kind='nmsdk_archive_batch_published',schema_version=1,
        grant_id=grant['grant_id'],source_host=source_host,objects=records,
        grant_schema_version=version,
        all_destinations_verified=True,source_files_deleted=0,
        source_worker_closure_attested=False,scientific_verdict=None)
    if context is not None:
        context.checked()
        result.update(study_id=context.study_id, archive_id=context.archive_id,
                      target_storage_id=context.storage_id)
    write_json_record(output/'result.json',result,output_root=output)
    # One producer serialization for local evidence and the named acknowledgement.
    target=grant_path.parent/'acknowledgement.json'
    with target.open('xb') as stream:
        stream.write((output/'result.json').read_bytes())
    _require(target.read_bytes() == (output/'result.json').read_bytes(), 'archive_batch_acknowledgement_bytes')
    return result
