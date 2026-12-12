"""Verified file/member references, bounded reads and explicit materialization."""
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import io
from contextlib import contextmanager
from .recording_members import check_path,MemberPaths,MemberValidator
from .trace_io import FrameReader,TraceError,iter_trace_records
from .recording_index import VerificationIndex


def _require(value,reason):
    if not value:raise TraceError(reason)


def _identity(path):
    s=path.stat();return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns


def _digest(value):
    _require(type(value) is str and re.fullmatch('[0-9a-f]{64}',value),'artifact_reference_digest')
    return value


class _ArtifactStream(io.RawIOBase):
    def __init__(self,chunks):
        super().__init__();self.chunks=iter(chunks);self.pending=memoryview(b'')

    def readable(self):return True

    def readinto(self,target):
        if self.closed:raise ValueError('read of closed artifact')
        if not len(target):return 0
        while not self.pending:
            try:self.pending=memoryview(next(self.chunks))
            except StopIteration:return 0
        size=min(len(target),len(self.pending));target[:size]=self.pending[:size];self.pending=self.pending[size:]
        return size

    def close(self):
        try:
            if hasattr(self.chunks,'close'):self.chunks.close()
        finally:super().close()


class _Container:
    def __init__(self):
        self.paths=MemberPaths();self.frames=VerificationIndex()
        self.run_begin=self.run_end=self.recording_status=None
        self.paths.database.execute('CREATE TABLE members(id INTEGER PRIMARY KEY,path TEXT UNIQUE,position TEXT,metadata TEXT,total INTEGER)')
        self.paths.database.execute('CREATE TABLE schemas(stream INTEGER PRIMARY KEY,definition TEXT)')
        self.paths.database.execute('CREATE TABLE trials(trial INTEGER PRIMARY KEY,stream INTEGER,external_id TEXT,position TEXT,role TEXT,physical_id TEXT,metadata TEXT)')
        self.paths.database.execute('CREATE INDEX trial_external_id ON trials(stream,external_id)')
        self.paths.database.execute('CREATE INDEX trial_physical_id ON trials(physical_id,role,trial)')


class ArtifactResolver:
    def __init__(self,root,container_records=()):
        self.root=Path(root).resolve(strict=True);self.containers={};self.records={}
        for record in container_records:
            name=check_path(record['path']);_digest(record['sha256'])
            _require(name not in self.records and len(self.records)<256,'artifact_container_inventory')
            self.records[name]=record

    def close(self):
        for table in self.containers.values():
            table.frames.close();table.paths.close()
        self.containers.clear()

    def _path(self,name):
        path=self.root
        for part in check_path(name).split('/'):
            path=path/part;_require(not path.is_symlink(),'artifact_reference_symlink')
        _require(path.resolve(strict=True).is_relative_to(self.root) and path.is_file(),'artifact_reference_escape')
        return path

    def _container(self,name,digest):
        path=self._path(name)
        existing=self.containers.get(name)
        if existing is not None:
            _require(existing.identity==_identity(path) and existing.digest==digest,'artifact_container_changed')
            return path,existing
        _require(len(self.containers)<256,'artifact_container_cache_budget')
        table=_Container();table.digest=digest
        actual=hashlib.sha256()
        with path.open('rb') as data:
            # Opening revalidates network filesystem metadata. Pin the handle
            # actually read, rather than a potentially stale pre-open stat.
            stat=os.fstat(data.fileno())
            identity=stat.st_dev,stat.st_ino,stat.st_size,stat.st_mtime_ns
            _require(_identity(path)==identity,'artifact_container_changed_during_verification')
            table.identity=identity
            for block in iter(lambda:data.read(1048576),b''):actual.update(block)
        _require(actual.hexdigest()==digest,'artifact_container_digest')
        position=None
        with path.open('rb') as data:
            for record in iter_trace_records(data,include_sample_tiles=False):
                if record['kind']=='record' and record['type']==1:
                    if table.run_begin is None:table.run_begin=record['value']
                    else:table.run_end=record['value']
                elif record['kind']=='recording_status':table.recording_status=record
                elif record['kind']=='frame_integrity':
                    table.frames.append(record['sequence'],record['checksum'])
                    position={k:record[k] for k in ('offset','sequence','preceding_raw_bytes')}
                elif record['kind']=='artifact_part' and record['offset']==0:
                    table.paths.database.execute('INSERT INTO members VALUES(?,?,?,?,?)',
                        (record['member'],record['metadata']['path'],json.dumps(position),json.dumps(record['metadata']),record['total']))
                elif record['kind']=='record' and record['type']==2:
                    table.paths.database.execute('INSERT INTO schemas VALUES(?,?)',
                        (record['stream'],json.dumps(record['value'])))
                elif record['kind']=='record' and record['type']==3:
                    table.frames.begin_trial(record['trial'])
                    external=record['value'].get('trial_id')
                    metadata=record['value'];role=metadata.get('role');physical=metadata.get('physical_trial_id')
                    table.paths.database.execute('INSERT INTO trials VALUES(?,?,?,?,?,?,?)',
                        (record['trial'],record['stream'],external if type(external) is str else None,json.dumps(position),
                         role if type(role) is str else None,physical if type(physical) is str else None,json.dumps(metadata)))
                elif record['kind']=='record' and record['type']==7 and isinstance(record['value'].get('packet'),dict):
                    from .model_identity import canonical_model_sha256
                    table.frames.packet(record['stream'],record['trial'],canonical_model_sha256(record['value']['packet']))
        _require(_identity(path)==identity,'artifact_container_changed_during_verification')
        table.frames.seal();table.paths.database.commit();self.containers[name]=table
        return path,table

    def trace_source(self,container,stream,external_id):
        """Seek a logical observation using the same verified disk index.

        No per-trial scan of the entire job and no in-memory trial dictionary.
        The consumer still checks pinned frames and the actual closing packet.
        """
        record=self.records.get(check_path(container))
        _require(record is not None,'artifact_container_binding_missing')
        _require(type(stream) is int and stream>0 and type(external_id) is str,'artifact_trace_identity')
        path,table=self._container(container,record['sha256'])
        _require(record['bytes']==table.identity[2],'artifact_container_size')
        rows=table.paths.database.execute('SELECT trial,position FROM trials WHERE stream=? AND external_id=? LIMIT 2',
                                          (stream,external_id)).fetchall()
        _require(len(rows)==1,'artifact_trace_missing_or_ambiguous')
        schema=table.paths.database.execute('SELECT definition FROM schemas WHERE stream=?',(stream,)).fetchone()
        _require(schema is not None,'artifact_trace_schema_missing')
        return path,table,dict(stream=stream,trial=rows[0][0],**json.loads(rows[0][1])),json.loads(schema[0])

    def reference_for(self,path,container):
        """Resolve a logical path using the explicitly bound container manifest."""
        check_path(path);check_path(container)
        record=self.records.get(container)
        _require(record is not None,'artifact_container_binding_missing')
        _,table=self._container(container,record['sha256'])
        _require(record['bytes']==table.identity[2],'artifact_container_size')
        row=table.paths.database.execute('SELECT id,position,metadata,total FROM members WHERE path=?',(path,)).fetchone()
        _require(row is not None,'artifact_member_missing')
        meta=json.loads(row[2])
        return dict(kind='nmsdk_artifact_ref',schema_version=1,storage='nmrec-member',container=container,
                    member=row[0],bytes=row[3],**meta,**json.loads(row[1]))

    def trace_source_at(self,container,reference):
        """Bind numeric session identities; human trial labels may repeat."""
        record=self.records.get(check_path(container))
        _require(record is not None,'artifact_container_binding_missing')
        for key in ('stream','trial','offset','sequence','preceding_raw_bytes'):
            _require(type(reference.get(key)) is int and 0<=reference[key]<=2**53-1,'artifact_trace_position')
        path,table=self._container(container,record['sha256'])
        _require(record['bytes']==table.identity[2],'artifact_container_size')
        row=table.paths.database.execute('SELECT position FROM trials WHERE stream=? AND trial=?',
                                        (reference['stream'],reference['trial'])).fetchone()
        _require(row is not None and json.loads(row[0])=={k:reference[k] for k in ('offset','sequence','preceding_raw_bytes')},
                 'artifact_trace_numeric_binding_changed')
        schema=table.paths.database.execute('SELECT definition FROM schemas WHERE stream=?',
                                           (reference['stream'],)).fetchone()
        _require(schema is not None,'artifact_trace_schema_missing')
        return path,table,json.loads(schema[0])

    def paths(self,container):
        record=self.records.get(check_path(container))
        _require(record is not None,'artifact_container_binding_missing')
        _,table=self._container(container,record['sha256'])
        for row in table.paths.database.execute('SELECT path FROM members ORDER BY path'):yield row[0]

    def recording_metadata(self,container):
        """Return closures from the same complete, checksum-pinned index pass."""
        record=self.records.get(check_path(container))
        _require(record is not None,'artifact_container_binding_missing')
        _,table=self._container(container,record['sha256'])
        _require(record['bytes']==table.identity[2],'artifact_container_size')
        import copy
        return copy.deepcopy(dict(begin=table.run_begin,end=table.run_end,status=table.recording_status))

    def schemas(self,container):
        record=self.records.get(check_path(container))
        _require(record is not None,'artifact_container_binding_missing')
        _,table=self._container(container,record['sha256'])
        for stream,definition in table.paths.database.execute('SELECT stream,definition FROM schemas ORDER BY stream'):
            yield stream,json.loads(definition)

    def iter_bytes(self,reference):
        _require(type(reference) is dict and reference.get('kind')=='nmsdk_artifact_ref' and
                 type(reference.get('schema_version')) is int and reference['schema_version']==1,
                 'artifact_reference_schema')
        storage=reference.get('storage');common={'kind','schema_version','storage','path','bytes','sha256'}
        _require(type(reference.get('bytes')) is int and 0<=reference['bytes']<=2**53-1,'artifact_reference_size')
        _digest(reference.get('sha256'))
        digest=hashlib.sha256();size=0
        if storage=='file':
            _require(set(reference)==common,'artifact_reference_fields')
            path=self._path(reference['path']);identity=_identity(path)
            _require(identity[2]==reference['bytes'],'artifact_reference_size')
            with path.open('rb') as data:
                for block in iter(lambda:data.read(1048576),b''):
                    digest.update(block);size+=len(block);yield block
            _require(_identity(path)==identity,'artifact_file_changed')
        elif storage=='nmrec-member':
            fields={'container','member','offset','sequence','preceding_raw_bytes','source_status'}
            _require(set(reference) in (common|fields,common|fields|{'container_sha256'}),'artifact_reference_fields')
            for key in ('member','offset','sequence','preceding_raw_bytes'):
                _require(type(reference[key]) is int and 0<=reference[key]<=2**53-1,'artifact_reference_position')
            name=check_path(reference['container']);record=self.records.get(name)
            expected=reference.get('container_sha256',record['sha256'] if record else None)
            _digest(expected)
            _require(record is None or record['sha256']==expected,'artifact_container_binding_changed')
            path,table=self._container(name,expected)
            if record is not None:_require(record['bytes']==table.identity[2],'artifact_container_size')
            row=table.paths.database.execute('SELECT path,position,metadata,total FROM members WHERE id=?',
                                             (reference['member'],)).fetchone()
            _require(row is not None,'artifact_member_missing')
            position=json.loads(row[1]);meta=json.loads(row[2])
            _require(all(reference[k]==v for k,v in position.items()) and row[3]==reference['bytes'] and
                     row[0]==reference['path'] and meta['sha256']==reference['sha256'] and
                     meta['source_status']==reference['source_status'],'artifact_member_binding_changed')
            validator=MemberValidator();validator.count=reference['member']-1
            with path.open('rb') as data:
                for frame in FrameReader(data,position=tuple(position[k] for k in ('offset','sequence','preceding_raw_bytes'))):
                    _require(table.frames.get(frame.sequence)==frame.checksum,'artifact_member_source_changed')
                    _require(frame.kind==8,'artifact_member_frame_changed')
                    part=validator.feed(frame);digest.update(part['data']);size+=len(part['data']);yield part['data']
                    if validator.active is None:break
            validator.check_closed();_require(validator.count==reference['member'],'artifact_member_incomplete')
            _require(_identity(path)==table.identity,'artifact_container_changed')
        else:raise TraceError('artifact_reference_storage')
        _require(size==reference['bytes'] and digest.hexdigest()==reference['sha256'],'artifact_reference_content_changed')

    def read_bytes(self,reference,*,maximum_bytes=16*1024**2):
        _require(type(reference) is dict and type(maximum_bytes) is int and maximum_bytes>=0 and
                 type(reference.get('bytes')) is int and reference['bytes']<=maximum_bytes,'artifact_read_budget')
        return b''.join(self.iter_bytes(reference))

    @contextmanager
    def open(self,reference):
        """Bounded sequential access. Exhaust to verify final file/member SHA."""
        with io.BufferedReader(_ArtifactStream(self.iter_bytes(reference))) as stream:
            yield stream

    def materialize(self,reference,output):
        output=Path(output);_require(not output.exists() and not output.is_symlink(),'artifact_export_exists')
        # A bad hash or an incomplete container never creates the final path.
        with tempfile.NamedTemporaryFile(prefix='.'+output.name+'-',suffix='.pending',dir=output.parent,delete=False) as data:
            pending=Path(data.name)
            try:
                for block in self.iter_bytes(reference):data.write(block)
                data.flush();os.fsync(data.fileno())
            except BaseException:
                # Preserve a visibly unfinished export for diagnosis.
                raise
        os.link(pending,output)
        pending.unlink()
        return output
