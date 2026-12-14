"""Read every byte of qt-qcompress-frames-v1 with bounded decompression.

Only a fully exhausted reader can attest verification. Complete native CSV,
clock, source-event, model and process audits remain separate requirements.
"""
from __future__ import annotations
import hashlib
import re
import struct
import zlib

MAGIC = b'AXQCF001'
FRAME_LIMIT = 65536
MAXIMUM_RAW_BYTES = 512*1024**2
MAXIMUM_STORED_BYTES = MAXIMUM_RAW_BYTES+16*1024**2
FIELDS = {'path', 'encoding', 'frame_raw_limit', 'frame_count', 'raw_bytes',
          'raw_sha256', 'stored_bytes', 'stored_sha256'}


def need(value, reason):
    if not value:
        raise ValueError(reason)


class FramedArtifactReader:
    def __init__(self, path, record):
        need(set(record) == FIELDS and record['encoding'] == 'qt-qcompress-frames-v1' and
             record['frame_raw_limit'] == FRAME_LIMIT, 'framed_artifact_record_schema')
        need(isinstance(record['path'], str) and
             re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*\.qcf', record['path']) and
             '..' not in record['path'] and path.name == record['path'], 'framed_artifact_name')
        for key in ('frame_count', 'raw_bytes', 'stored_bytes'):
            need(type(record[key]) is int and record[key] > 0, 'framed_artifact_integer')
        need(record['raw_bytes'] <= MAXIMUM_RAW_BYTES and record['stored_bytes'] <= MAXIMUM_STORED_BYTES and
             record['frame_count'] == (record['raw_bytes']+FRAME_LIMIT-1)//FRAME_LIMIT,
             'framed_artifact_budget')
        need(all(isinstance(record[key], str) and re.fullmatch('[0-9a-f]{64}', record[key])
                 for key in ('raw_sha256', 'stored_sha256')), 'framed_artifact_digest')
        self.path, self.record = path, dict(record)
        self.verified, self.started = False, False

    def chunks(self):
        need(not self.started, 'framed_artifact_reader_reused')
        self.started = True
        before = self.path.stat()
        need(not self.path.is_symlink() and not self.path.is_junction() and
             before.st_size == self.record['stored_bytes'], 'framed_artifact_stored_size')
        raw_hash, stored_hash = hashlib.sha256(), hashlib.sha256()
        raw_count = stored_count = 0
        with self.path.open('rb') as stream:
            def read(count):
                nonlocal stored_count
                data = stream.read(count)
                need(len(data) == count, 'framed_artifact_truncated')
                stored_hash.update(data)
                stored_count += count
                return data
            need(read(8) == MAGIC, 'framed_artifact_magic')
            for index in range(self.record['frame_count']):
                size = struct.unpack('>I', read(4))[0]
                need(4 < size <= FRAME_LIMIT+1024, 'framed_artifact_frame_size')
                payload = read(size)
                declared = struct.unpack('>I', payload[:4])[0]
                expected = min(FRAME_LIMIT, self.record['raw_bytes']-raw_count)
                need(declared == expected > 0, 'framed_artifact_raw_frame_size')
                decoder = zlib.decompressobj()
                raw = decoder.decompress(payload[4:], declared+1)
                need(len(raw) == declared and decoder.eof and not decoder.unused_data and
                     not decoder.unconsumed_tail, 'framed_artifact_invalid_zlib_frame')
                raw_hash.update(raw)
                raw_count += len(raw)
                yield raw
            need(stream.read(1) == b'', 'framed_artifact_trailing_bytes')
        after = self.path.stat()
        need((before.st_size, before.st_mtime_ns, before.st_ino) ==
             (after.st_size, after.st_mtime_ns, after.st_ino), 'framed_artifact_changed_while_reading')
        need(raw_count == self.record['raw_bytes'] and stored_count == self.record['stored_bytes'] and
             raw_hash.hexdigest() == self.record['raw_sha256'] and
             stored_hash.hexdigest() == self.record['stored_sha256'], 'framed_artifact_digest_mismatch')
        self.verified = True

    def lines(self, maximum_line_bytes=4096):
        """CSV line iterator: also bound malformed input without a newline."""
        need(type(maximum_line_bytes) is int and 16 <= maximum_line_bytes <= FRAME_LIMIT,
             'framed_artifact_line_budget')
        pending = bytearray()
        try:
            for raw in self.chunks():
                start = 0
                while start < len(raw):
                    end = raw.find(b'\n', start)
                    stop = end+1 if end >= 0 else len(raw)
                    need(len(pending)+stop-start <= maximum_line_bytes, 'framed_artifact_line_too_long')
                    pending.extend(raw[start:stop])
                    start = stop
                    if end >= 0:
                        yield pending.decode('utf-8', errors='strict')
                        pending.clear()
            need(not pending, 'framed_artifact_incomplete_final_line')
        except BaseException:
            self.verified = False
            raise

    def verification(self):
        need(self.verified, 'framed_artifact_not_fully_verified')
        return {'verified': True, 'raw_bytes': self.record['raw_bytes'],
                'stored_bytes': self.record['stored_bytes'], 'frame_count': self.record['frame_count']}
