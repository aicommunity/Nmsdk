"""Bounded nmrec-v1 physical frames. Scientific validity belongs to adapters.

Header: 8-byte magic. Frame: <QHHQQQQII (52 bytes), SHA256 (32), payload.
Fields: seqno, type, codec, stream, trial, schema, revision, raw size, stored size.
SHA256 covers the packed header followed by the uncompressed payload.
Codec 0 is raw, 1 is an independent zlib stream. Type 65535 is terminal.
The terminal payload is <QQ: preceding frame count and preceding raw bytes.
"""
from dataclasses import dataclass
import hashlib
import struct
import zlib

MAGIC = b'NMRREC01'
HEADER = struct.Struct('<QHHQQQQII')
TERMINAL = 65535
MAX_CHUNK = 1048576


class TraceError(ValueError):
    pass


@dataclass(frozen=True)
class Frame:
    sequence: int
    kind: int
    stream: int
    trial: int
    schema: int
    revision: int
    payload: bytes


class FrameWriter:
    """Physical writer; caller owns the stream and semantic lifecycle."""
    def __init__(self, stream, *, chunk_bytes=MAX_CHUNK, index=None):
        if type(chunk_bytes) is not int or not 4096 <= chunk_bytes <= MAX_CHUNK:
            raise TraceError('invalid_chunk_bound')
        self.stream, self.index, self.bound = stream, index, chunk_bytes
        self.sequence = self.raw_bytes = self.offset = 0
        self.closed = self.failed = False
        self._write(MAGIC)

    def _write(self, data):
        try:
            if self.stream.write(data) != len(data):
                raise OSError('short_recording_write')
            self.offset += len(data)
        except Exception:
            self.failed = True
            raise

    def append(self, kind, payload, *, stream=0, trial=0, schema=0, revision=0):
        if type(kind) is not int or not 1 <= kind <= 8:
            raise TraceError('recording_frame_type')
        return self._append(kind, payload, stream=stream, trial=trial, schema=schema, revision=revision)

    def _append(self, kind, payload, *, stream=0, trial=0, schema=0, revision=0):
        if self.closed or self.failed:
            raise TraceError('recording_not_writable')
        if type(payload) is not bytes or len(payload) > self.bound:
            raise TraceError('recording_payload_bound')
        if type(kind) is not int or not 1 <= kind <= TERMINAL:
            raise TraceError('recording_frame_type')
        if any(type(v) is not int or not 0 <= v < 2**64 for v in (stream, trial, schema, revision)):
            raise TraceError('recording_frame_identity')
        compressed = zlib.compress(payload, 1)
        codec, stored = (1, compressed) if len(compressed) < len(payload) else (0, payload)
        header = HEADER.pack(self.sequence, kind, codec, stream, trial, schema, revision,
                             len(payload), len(stored))
        offset = self.offset
        self._write(header)
        self._write(hashlib.sha256(header + payload).digest())
        self._write(stored)
        try:
            if self.index is not None:
                entry = struct.pack('<QQ', self.sequence, offset)
                if self.index.write(entry) != len(entry):
                    raise OSError('short_recording_index_write')
        except Exception:
            self.failed = True
            raise
        self.sequence += 1
        self.raw_bytes += len(payload)

    def finish(self):
        if self.closed:
            raise TraceError('recording_already_closed')
        self._append(TERMINAL, struct.pack('<QQ', self.sequence, self.raw_bytes))
        try:
            self.stream.flush()
            if self.index is not None:
                self.index.flush()
        except Exception:
            self.failed = True
            raise
        self.closed = True


class FrameReader:
    """A diagnostic prefix never sets complete; errors retain their reason."""
    def __init__(self, stream, *, diagnostic=False):
        self.stream, self.diagnostic = stream, diagnostic
        self.complete = False
        self.error = None
        self.started = False

    def __iter__(self):
        if self.started:
            raise TraceError('recording_reader_already_consumed')
        self.started = True
        try:
            yield from self._frames()
        except (TraceError, zlib.error, struct.error, OSError) as error:
            self.error = str(error)
            if not self.diagnostic:
                raise TraceError(self.error) from error

    def _exact(self, size):
        data = self.stream.read(size)
        if len(data) != size:
            raise TraceError('truncated_recording')
        return data

    def _frames(self):
        if self._exact(len(MAGIC)) != MAGIC:
            raise TraceError('unknown_recording_magic')
        sequence = total = 0
        while True:
            header = self._exact(HEADER.size)
            seq, kind, codec, stream, trial, schema, revision, raw, stored = HEADER.unpack(header)
            if seq != sequence or kind not in (*range(1, 9), TERMINAL) or codec not in (0, 1):
                raise TraceError('recording_sequence_type_or_codec')
            if raw > MAX_CHUNK or stored > MAX_CHUNK or (codec == 0 and raw != stored):
                raise TraceError('recording_frame_length')
            digest = self._exact(32)
            payload = self._exact(stored)
            if codec:
                decoder = zlib.decompressobj()
                payload = decoder.decompress(payload, raw + 1)
                if (len(payload) != raw or not decoder.eof or decoder.unused_data or
                        decoder.unconsumed_tail):
                    raise TraceError('recording_compressed_length')
            if hashlib.sha256(header + payload).digest() != digest:
                raise TraceError('recording_checksum')
            if kind == TERMINAL:
                if (stream or trial or schema or revision or len(payload) != 16 or
                        struct.unpack('<QQ', payload) != (sequence, total)):
                    raise TraceError('recording_terminal_counts')
                if self.stream.read(1):
                    raise TraceError('recording_trailing_bytes')
                self.complete = True
                return
            yield Frame(seq, kind, stream, trial, schema, revision, payload)
            sequence += 1
            total += raw
