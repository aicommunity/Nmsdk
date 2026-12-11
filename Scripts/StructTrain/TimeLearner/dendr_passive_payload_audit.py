"""Bounded streaming audit of the explicitly synthetic raw-memory benchmark.

This format contains no learned service state and cannot qualify model export.
Only tiny generated contract fixtures may be read on a management host.
"""
import base64
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from .composite_primary import decode_primary_blob, PRIMARY_ZLIB_ENCODING


def require(value, reason):
    if not value:
        raise ValueError(reason)


class JSONStream:
    def __init__(self, stream, maximum_value_bytes):
        self.stream=stream;self.maximum=maximum_value_bytes;self.buffer='';self.eof=False
        self.sha=hashlib.sha256();self.bytes=0;self.decoder=json.JSONDecoder(object_pairs_hook=self.unique_pairs)

    @staticmethod
    def unique_pairs(pairs):
        result={}
        for key,value in pairs:
            require(key not in result,'passive_payload_duplicate_or_invalid_key')
            result[key]=value
        return result

    def more(self):
        raw=self.stream.read(1024*1024)
        self.sha.update(raw);self.bytes+=len(raw)
        require(raw.isascii(),'passive_payload_non_ASCII_JSON')
        if raw:self.buffer+=raw.decode('ascii')
        else:self.eof=True

    def peek(self):
        while True:
            self.buffer=self.buffer.lstrip()
            if self.buffer:return self.buffer[0]
            if self.eof:return None
            self.more()

    def expect(self, token):
        require(self.peek()==token,'passive_payload_JSON_token')
        self.buffer=self.buffer[1:]

    def value(self):
        self.peek()
        while True:
            try:
                result,end=self.decoder.raw_decode(self.buffer)
                require(end<=self.maximum,'passive_payload_value_ceiling')
                self.buffer=self.buffer[end:]
                return result
            except json.JSONDecodeError:
                require(not self.eof,'passive_payload_truncated_or_invalid_JSON')
                require(len(self.buffer)<=self.maximum,'passive_payload_value_ceiling')
                self.more()

    def members(self):
        self.expect('{');seen=set()
        if self.peek()=='}':self.expect('}');return
        while True:
            key=self.value()
            require(type(key) is str and key not in seen,'passive_payload_duplicate_or_invalid_key')
            seen.add(key);self.expect(':');yield key
            token=self.peek()
            require(token in (',','}'),'passive_payload_JSON_separator')
            self.buffer=self.buffer[1:]
            if token=='}':return


def _near(actual, expected):
    # Engineering waveform arithmetic only: allow rounding from fused operations.
    # This never changes the scientific model's synchronization/amplitude policy.
    return math.isfinite(actual) and abs(actual-expected)<=8*max(math.ulp(actual),math.ulp(expected))


def audit_payload(path, trials, channels, *, frames_per_trial=30001, maximum_file_bytes=24*1024**3,
                  maximum_value_bytes=32*1024**2, compressed=False, monitor=lambda:None):
    require(type(trials) is int and trials>0 and channels in (1,4) and frames_per_trial>10,
            'passive_payload_declared_shape')
    require(type(compressed) is bool,'passive_payload_transport_mode')
    path=Path(path);before=path.stat()
    require(path.is_file() and not path.is_symlink() and 0<before.st_size<=maximum_file_bytes,
            'passive_payload_file_ceiling_or_empty')
    checked=set();counts=0;raw_bytes=0;fields=set()
    with path.open('rb') as stream:
        reader=JSONStream(stream,maximum_value_bytes)
        for field in reader.members():
            require(field in ('kind','valid_training_archive','primary_blobs'),'passive_payload_unknown_field')
            fields.add(field)
            if field=='kind':
                expected='passive_raw_payload_compressed_memory_benchmark' if compressed else 'passive_raw_payload_memory_benchmark'
                require(reader.value()==expected,'passive_payload_wrong_kind')
            elif field=='valid_training_archive':
                require(reader.value() is False,'passive_payload_cannot_be_training_archive')
            else:
                for sha in reader.members():
                    monitor();encoded=reader.value()
                    require(len(sha)==64 and all(c in '0123456789abcdef' for c in sha),
                            'passive_payload_blob_identity')
                    if compressed:
                        require(type(encoded) is dict and encoded.get('encoding')==PRIMARY_ZLIB_ENCODING,
                                'passive_payload_compressed_blob_required')
                        raw=decode_primary_blob(encoded,maximum_value_bytes)
                    else:
                        require(type(encoded) is str,'passive_payload_blob_identity')
                        require(len(encoded)<=maximum_value_bytes,'passive_payload_blob_ceiling')
                        raw=base64.b64decode(encoded,validate=True)
                    require(hashlib.sha256(raw).hexdigest()==sha,'passive_payload_blob_sha256')
                    table=csv.reader(io.TextIOWrapper(io.BytesIO(raw),encoding='ascii',newline=''))
                    require(next(table,None)==['time','stimulus']+['soma'+str(c) for c in range(channels)],
                            'passive_payload_CSV_header')
                    ordinal=None;n=0
                    for row in table:
                        require(len(row)==channels+2,'passive_payload_CSV_width')
                        values=list(map(float,row))
                        if ordinal is None:
                            ordinal=round(values[0]/2)
                            require(0<=ordinal<trials and ordinal not in checked,'passive_payload_trial_identity')
                        require(n<frames_per_trial and _near(values[0],ordinal*2.+n*.00005) and
                                values[1]==(1. if n==10 else 0.),'passive_payload_clock_or_stimulus')
                        require(all(_near(values[c+2],(n+c)*.000001+ordinal*.000000001) for c in range(channels)),
                                'passive_payload_potential')
                        n+=1
                        if n%4096==0:monitor()
                    require(n==frames_per_trial,'passive_payload_missing_frames')
                    checked.add(ordinal);counts+=n;raw_bytes+=len(raw)
        require(fields=={'kind','valid_training_archive','primary_blobs'} and reader.peek() is None,
                'passive_payload_fields_or_trailing_bytes')
    after=path.stat()
    require((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==
            (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns),'passive_payload_changed_during_audit')
    require(checked==set(range(trials)) and counts==trials*frames_per_trial and reader.bytes==before.st_size,
            'passive_payload_trial_or_frame_inventory')
    return dict(kind='dendr_timelearner2_synthetic_payload_full_stream_audit',schema_version=1,
                trials=trials,channels=channels,frames=counts,potential_values=counts*channels,
                bytes=reader.bytes,sha256=reader.sha.hexdigest(),raw_primary_bytes=raw_bytes,
                primary_encoding=PRIMARY_ZLIB_ENCODING if compressed else 'base64',
                all_blob_hashes_checked=True,all_synthetic_rows_and_channels_checked=True,
                synthetic_rounding_comparison_maximum_ULPs=8,valid_training_archive=False,
                scientific_model_export_qualified=False,native_model_calls=0)
