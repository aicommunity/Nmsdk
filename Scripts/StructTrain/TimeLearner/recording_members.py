"""Exact-byte logical members inside nmrec-v1; directories/indexes stay on disk."""
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import struct
import tempfile
import weakref
from .trace_io import TraceError

PART=struct.Struct('<QQI') # member byte offset, total bytes, metadata bytes


def check_path(path):
    if (type(path) is not str or not path or len(path.encode('utf-8'))>4096 or
            '\\' in path or ':' in path or any(ord(c)<32 for c in path) or
            any(p in ('','.','..') for p in path.split('/'))):
        raise TraceError('recording_member_path')
    return path


def metadata(value):
    if (type(value) is not dict or set(value)!={'path','sha256','source_status'} or
            type(value['sha256']) is not str or not re.fullmatch('[0-9a-f]{64}',value['sha256']) or
            type(value['source_status']) is not str or not value['source_status'] or
            len(value['source_status'].encode('utf-8'))>4096):
        raise TraceError('recording_member_metadata')
    check_path(value['path'])
    return value


class MemberPaths:
    """A bounded SQLite cache with a unique path index, never a Python set."""
    def __init__(self):
        self.directory=tempfile.TemporaryDirectory(prefix='nmrec-members-')
        try:self.database=sqlite3.connect(str(Path(self.directory.name)/'paths.sqlite'))
        except BaseException:
            self.directory.cleanup()
            raise
        self._finalizer=weakref.finalize(self,_close_member_files,self.database,self.directory)
        self.database.execute('PRAGMA cache_size=-256')
        self.database.execute('PRAGMA temp_store=FILE')
        self.database.execute('CREATE TABLE paths(path TEXT PRIMARY KEY) WITHOUT ROWID')

    def add(self,path):
        check_path(path)
        try:self.database.execute('INSERT INTO paths VALUES(?)',(path,))
        except sqlite3.IntegrityError as error:raise TraceError('recording_member_duplicate_path') from error

    def close(self):
        finalizer=getattr(self,'_finalizer',None)
        if finalizer is not None:finalizer()
        self.database=None;self.directory=None

    def __del__(self):
        self.close()


def _close_member_files(database,directory):
    try:database.close()
    finally:directory.cleanup()


def append_member(session,path,source,size,sha256,source_status='stored'):
    if type(size) is not int or not 0<=size<=2**53-1 or session.closed:
        raise TraceError('recording_member_size_or_closed')
    value=metadata(dict(path=path,sha256=sha256,source_status=source_status))
    encoded=json.dumps(value,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    bound=session.policy['chunk_bytes']
    if len(encoded)+PART.size+(size>0)>bound:raise TraceError('recording_member_metadata_budget')
    if not hasattr(session,'member_paths'):session.member_paths=MemberPaths()
    session.member_paths.add(path)
    session._flush()
    ordinal=getattr(session,'members',0)+1
    position=dict(offset=session.writer.offset,sequence=session.writer.sequence,
                  preceding_raw_bytes=session.writer.raw_bytes)
    offset=0;digest=hashlib.sha256();first=True
    try:
        while first or offset<size:
            header=encoded if first else b''
            count=min(size-offset,bound-PART.size-len(header))
            block=bytearray()
            while len(block)<count:
                part=source.read(count-len(block))
                if not part:raise TraceError('recording_member_source_truncated')
                block.extend(part)
            digest.update(block)
            session.writer.append(8,PART.pack(offset,size,len(header))+header+block,trial=ordinal)
            offset+=count;first=False
        if source.read(1) or digest.hexdigest()!=sha256:raise TraceError('recording_member_source_changed')
    except BaseException:
        session.writer.failed=True
        raise
    session.members=ordinal
    return dict(member=ordinal,bytes=size,sha256=sha256,source_status=source_status,path=path,**position)


class MemberValidator:
    def __init__(self):
        self.paths=MemberPaths();self.count=0;self.active=None

    def check_closed(self):
        if self.active is not None:raise TraceError('recording_member_incomplete')

    def feed(self,frame):
        if frame.stream or frame.schema or frame.revision or len(frame.payload)<PART.size:
            raise TraceError('recording_member_identity_or_header')
        offset,total,length=PART.unpack_from(frame.payload)
        if total>2**53-1 or length>16384 or length>len(frame.payload)-PART.size:
            raise TraceError('recording_member_length')
        data=frame.payload[PART.size+length:]
        if self.active is None:
            if frame.trial!=self.count+1 or offset!=0 or length==0:
                raise TraceError('recording_member_order')
            from .native_evidence import parse_json_bytes
            try:value=metadata(parse_json_bytes(frame.payload[PART.size:PART.size+length]))
            except (ValueError,UnicodeError) as error:raise TraceError('recording_member_metadata_json') from error
            self.paths.add(value['path'])
            self.active=dict(member=frame.trial,offset=0,total=total,value=value,digest=hashlib.sha256())
        else:
            if frame.trial!=self.active['member'] or length:
                raise TraceError('recording_member_interleaved')
        state=self.active
        if offset!=state['offset'] or total!=state['total'] or len(data)>total-offset or (not data and total!=0):
            raise TraceError('recording_member_order_or_length')
        state['digest'].update(data);state['offset']+=len(data)
        result=dict(kind='artifact_part',member=frame.trial,offset=offset,total=total,
                    metadata=state['value'],data=data)
        if state['offset']==total:
            if state['digest'].hexdigest()!=state['value']['sha256']:
                raise TraceError('recording_member_digest')
            self.active=None;self.count+=1
        return result
