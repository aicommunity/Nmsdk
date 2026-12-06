"""Bounded POSIX FIFO receiver for an already hashed closed archive object.

Transport writes only the owned pipe. The receiver owns the archive write lease
and publishes exclusively through external_archive.store after complete SHA256.
Interrupted or incorrect transport never becomes a successful archive object.
"""
import hashlib
import os
from pathlib import Path
import select
import shutil
import stat
import time

from . import external_archive as archive
from .generated_metadata import write_json_record


def _require(value, reason):
    if not value:
        raise ValueError(reason)


def _lease(registry, token, roots):
    registry.validate_paths(token)
    found = [r for r in registry.inspect()['leases'] if r['token'] == token]
    _require(len(found) == 1 and found[0]['state'] == 'held', 'archive_receive_lease')
    for root in roots:
        _require(any(r['canonical_path'] == str(root) and r['access'] == 'write'
                     for r in found[0]['resources']), 'archive_receive_write_scope')


def receive(control, archive_root, expected, registry, token, *, source,
            minimum_free_bytes=8*1024**3, idle_seconds=60, startup_seconds=120):
    _require(os.name == 'posix', 'archive_receive_posix_required')
    control = Path(control).absolute(); primary = archive._root(archive_root)
    _require(control.is_dir() and control.resolve(strict=True) == control and
             not control.is_relative_to(primary) and not primary.is_relative_to(control),
             'archive_receive_control_scope')
    reference = dict(kind=archive.REFERENCE_KIND, schema_version=1,
        archive_root=archive.DEFAULT_ROOT, object='objects/sha256/'+expected['sha256'][:2]+'/'+expected['sha256'],
        sha256=expected['sha256'], bytes=expected['bytes'])
    archive.validate_reference(reference)
    _require(expected['bytes'] <= 8*1024**3 and type(source) is dict and
             type(idle_seconds) in (int,float) and 0 < idle_seconds <= 600 and
             type(startup_seconds) in (int,float) and 0 < startup_seconds <= 600,
             'archive_receive_budget')
    _lease(registry, token, [control, primary])
    write_json_record(control/'receive-request.json', dict(kind='owned_archive_object_receive_request',
        expected=reference, source=source, source_files_deleted=0), output_root=control)
    if (primary/reference['object']).exists():
        archive.resolve(reference, primary)
        result = dict(kind='owned_archive_object_receive_result', reference=reference,
                      existing_object_verified=True, transport_bytes=0, source_files_deleted=0)
        write_json_record(control/'result.json', result, output_root=control)
        return result
    _require(shutil.disk_usage(primary).free >= minimum_free_bytes+2*expected['bytes']+16*1024**2,
             'archive_receive_free_floor')
    temporary = control/'incoming.bin'; pipe = control/'stream.pipe'
    _require(not temporary.exists() and not pipe.exists(), 'archive_receive_fresh_transport')
    digest = hashlib.sha256(); count = 0
    try:
        if expected['bytes']:
            os.mkfifo(pipe, 0o600); pstat = pipe.lstat()
            _require(stat.S_ISFIFO(pstat.st_mode), 'archive_receive_pipe_kind')
            fd = os.open(pipe, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
            try:
                write_json_record(control/'ready.json', dict(kind='owned_archive_object_receive_ready',
                    pipe=str(pipe), dev=str(pstat.st_dev), ino=str(pstat.st_ino),
                    expected=reference), output_root=control)
                last = time.monotonic()
                with temporary.open('xb') as stream:
                    while True:
                        if shutil.disk_usage(primary).free < minimum_free_bytes+1024**2:
                            raise ValueError('archive_receive_free_floor')
                        ready,_,_ = select.select([fd], [], [], min(1, idle_seconds))
                        now = time.monotonic()
                        if now-last > (idle_seconds if count else startup_seconds):
                            raise ValueError('archive_receive_transport_timeout')
                        if not ready:
                            continue
                        data = os.read(fd, min(1024**2, expected['bytes']-count+1))
                        if not data:
                            if count == expected['bytes']:
                                break
                            if count:
                                raise ValueError('archive_receive_premature_eof')
                            time.sleep(.05); continue
                        count += len(data)
                        _require(count <= expected['bytes'], 'archive_receive_excess_bytes')
                        stream.write(data); digest.update(data); last = now
                    stream.flush(); os.fsync(stream.fileno())
            finally:
                os.close(fd)
        else:
            temporary.open('xb').close()
        _require(count == expected['bytes'] and digest.hexdigest() == expected['sha256'],
                 'archive_receive_content_mismatch')
        _lease(registry, token, [control, primary])
        actual = archive.store(temporary, primary)
        _require(actual == reference, 'archive_receive_published_identity')
        temporary.unlink()
        result = dict(kind='owned_archive_object_receive_result', reference=actual,
                      existing_object_verified=False, transport_bytes=count, source_files_deleted=0)
        write_json_record(control/'result.json', result, output_root=control)
        return result
    except BaseException as error:
        write_json_record(control/'failure.json', dict(kind='owned_archive_object_receive_failure',
            error=repr(error), received_bytes=count, partial_path=str(temporary),
            successful_object_publication_attested=False, source_files_deleted=0), output_root=control)
        raise
    finally:
        if pipe.exists():
            _require(stat.S_ISFIFO(pipe.lstat().st_mode), 'archive_receive_pipe_replaced')
            pipe.unlink()
