"""New-only JSON output with bounded settling of its strict provenance capture.

CIFS may refresh a just-closed file's attributes on its first read. Only bytes
written exclusively by this call can enter the retry. Immutable source capture
continues to use runtime.file_record directly; native operations are never
retried here. The caller must own the output directory/reservation.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import time

from .runtime import file_record


class GeneratedMetadataError(RuntimeError):
    pass


def _require(value, reason):
    if not value:
        raise GeneratedMetadataError(reason)


def _scope(path, root):
    _require(root.is_dir() and root.resolve(strict=True) == root and
             path.parent.is_dir() and path.parent.resolve(strict=True) == path.parent and
             path.is_relative_to(root) and path.suffix.lower() == '.json',
             'generated_json_output_scope')
    _require(not any(p.is_symlink() or getattr(p, 'is_junction', lambda: False)()
                     for p in (path, *path.parents)), 'generated_json_output_alias')


def _same_bytes(path, expected):
    # Bound a changed/oversized file too; never read an arbitrary replacement.
    with path.open('rb') as stream:
        actual = stream.read(len(expected) + 1)
    _require(actual == expected, 'generated_json_bytes_changed:' + str(path))


def write_json_record(path, value, *, output_root, attempts=6, pause_seconds=2,
                      maximum_bytes=16 * 1024**2):
    """Exclusively create JSON, then return a fully verified strict file record.

    A byte change, alias, I/O error or unrelated provenance error fails at once.
    Only the exact metadata-instability exception for this new file is retried.
    Exhaustion leaves the original output available for explicit recovery.
    """
    path, root = Path(path).absolute(), Path(output_root).absolute()
    _require(type(attempts) is int and 1 <= attempts <= 6 and
             type(pause_seconds) in (int, float) and math.isfinite(pause_seconds) and
             0 <= pause_seconds <= 2 and type(maximum_bytes) is int and
             1 <= maximum_bytes <= 16 * 1024**2, 'generated_json_capture_policy')
    _scope(path, root)
    _require(type(value) is dict, 'generated_json_object_required')
    raw = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                      allow_nan=False) + '\n').encode('utf-8')
    _require(json.loads(raw) == value, 'generated_json_lossy_value')
    _require(len(raw) <= maximum_bytes, 'generated_json_byte_budget')
    return _write_new_encoded_json_record(path, raw, output_root=root,
                                         attempts=attempts, pause_seconds=pause_seconds)


def _write_new_encoded_json_record(path, raw, *, output_root, attempts=6,
                                   pause_seconds=2):
    """Internal creator for a producer's already encoded JSON inventory.

    Bundle inventories retain their producer's existing size policy and wire
    bytes. Ordinary metadata must use write_json_record and its 16 MiB limit.
    This function also exclusively creates the file; it cannot adopt an old
    source or an output created by another writer.
    """
    path, root = Path(path).absolute(), Path(output_root).absolute()
    _require(type(attempts) is int and 1 <= attempts <= 6 and
             type(pause_seconds) in (int, float) and math.isfinite(pause_seconds) and
             0 <= pause_seconds <= 2, 'generated_json_capture_policy')
    _require(type(raw) is bytes and bool(raw) and type(json.loads(raw)) is dict,
             'generated_json_object_required')
    _scope(path, root)
    # Existing primary data cannot be adopted or overwritten through this API.
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    digest = hashlib.sha256(raw).hexdigest()
    metadata_error = 'file changed during provenance capture: ' + str(path)
    for index in range(attempts):
        _scope(path, root)
        _same_bytes(path, raw)
        try:
            record = file_record(path)
        except RuntimeError as error:
            # Recheck content even on the last failure. Mutation is not settling.
            _scope(path, root)
            _same_bytes(path, raw)
            if str(error) != metadata_error or index + 1 == attempts:
                raise
            time.sleep(pause_seconds)
            continue
        _scope(path, root)
        _same_bytes(path, raw)
        _require(record == dict(path=str(path), sha256=digest, size=len(raw)),
                 'generated_json_capture_mismatch')
        return dict(kind='timelearner_generated_json_write', schema_version=1,
                    file=record, strict_capture_attempts=index + 1,
                    capture_policy='new-owned-json-strict-settling-v1',
                    new_file_exclusively_created=True,
                    known_bytes_verified_before_and_after_capture=True,
                    immutable_source_capture_changed=False,
                    native_operations_repeated=0)
    raise AssertionError('unreachable_generated_json_capture')
