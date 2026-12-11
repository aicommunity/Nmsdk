import hashlib
import io
import tempfile
from pathlib import Path
import unittest
from ..artifact_ref import ArtifactResolver
from ..trace_io import TraceSessionWriter,TraceError


class ArtifactRefTest(unittest.TestCase):
    def test_numeric_trial_binding_disambiguates_repeated_labels_and_pins_packet(self):
        from ..model_identity import canonical_model_sha256
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);path=root/'recording.nmrec';references=[]
            with path.open('xb') as data:
                session=TraceSessionWriter(data,dict(codec_fixture=True))
                stream=session.register_stream([dict(name='signal',units='raw',source='fixture')])
                for ordinal in range(2):
                    reference=dict(stream=stream,trial=ordinal+1,offset=session.writer.offset,
                                   sequence=session.writer.sequence,preceding_raw_bytes=session.writer.raw_bytes)
                    packet=dict(trial_id='same-human-label',ordinal=ordinal)
                    session.begin_trial(stream,dict(trial_id='same-human-label'))
                    session.append_sample(stream,0.,[float(ordinal)])
                    session.end_observation(stream,complete=True,valid=True,reason='fixture',packet=packet)
                    references.append((reference,packet))
                session.end_run(dict(execution='completed'))
            record=dict(path=path.name,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            resolver=ArtifactResolver(root,[record])
            try:
                with self.assertRaisesRegex(TraceError,'ambiguous'):
                    resolver.trace_source(path.name,stream,'same-human-label')
                for reference,packet in references:
                    admitted,table,schema=resolver.trace_source_at(path.name,reference)
                    self.assertEqual(admitted,path.resolve(strict=True))
                    self.assertEqual(schema['channels'][0]['name'],'signal')
                    self.assertEqual(table.frames.get_packet((stream,reference['trial'])),canonical_model_sha256(packet))
                    with self.assertRaisesRegex(TraceError,'numeric_binding_changed'):
                        resolver.trace_source_at(path.name,{**reference,'offset':reference['offset']+1})
            finally:resolver.close()

    def fixture(self,root):
        path=root/'recording.nmrec';expected=b'{"precise":1.000}\r\n'+bytes(range(256))*6000
        with path.open('xb') as data:
            session=TraceSessionWriter(data,dict(codec_fixture=True))
            ref=session.append_member('nested/packet.json',io.BytesIO(expected),len(expected),hashlib.sha256(expected).hexdigest(),'invalid_source')
            session.end_run(dict(execution='completed'))
        record=dict(path=path.name,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        ref.update(kind='nmsdk_artifact_ref',schema_version=1,storage='nmrec-member',container=path.name)
        return path,expected,ref,record

    def test_member_and_file_have_one_interface_and_exact_materialization(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);path,raw,ref,record=self.fixture(root)
            resolver=ArtifactResolver(root,[record])
            self.assertEqual(list(resolver.paths(path.name)),['nested/packet.json'])
            self.assertEqual(resolver.reference_for('nested/packet.json',path.name),ref)
            self.assertEqual(resolver.read_bytes(ref),raw)
            output=resolver.materialize(ref,root/'restored.json')
            self.assertEqual(output.read_bytes(),raw)
            file_ref=dict(kind='nmsdk_artifact_ref',schema_version=1,storage='file',path=output.name,
                          bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
            self.assertEqual(resolver.read_bytes(file_ref),raw)
            with self.assertRaisesRegex(TraceError,'exists'):resolver.materialize(ref,output)
            self.assertEqual(output.read_bytes(),raw)

    def test_bad_binding_budget_or_container_never_publishes_final_file(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);path,raw,ref,record=self.fixture(root)
            resolver=ArtifactResolver(root,[record])
            for key,value in [('path','missing'),('member',True),('offset',ref['offset']+1),
                              ('source_status','complete'),('sha256','0'*64)]:
                with self.subTest(key=key),self.assertRaises(TraceError):
                    resolver.materialize({**ref,key:value},root/('bad-'+key))
                self.assertFalse((root/('bad-'+key)).exists())
            with self.assertRaisesRegex(TraceError,'budget'):resolver.read_bytes(ref,maximum_bytes=4)
            with self.assertRaises(TraceError):ArtifactResolver(root).read_bytes(ref)
            changed=bytearray(path.read_bytes());changed[-1]^=1;path.write_bytes(changed)
            with self.assertRaises(TraceError):ArtifactResolver(root,[record]).read_bytes(ref)

    def test_cached_member_detects_rehashed_frame_with_preserved_file_stat(self):
        import os
        import zlib
        from ..trace_io import HEADER
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);path,raw,ref,record=self.fixture(root)
            resolver=ArtifactResolver(root,[record]);self.assertEqual(resolver.read_bytes(ref),raw)
            before=path.stat();changed=bytearray(path.read_bytes())
            at=ref['offset'];fields=list(HEADER.unpack_from(changed,at));fields[6]=1
            header=HEADER.pack(*fields);stored=bytes(changed[at+HEADER.size+32:at+HEADER.size+32+fields[8]])
            payload=zlib.decompress(stored) if fields[2] else stored
            changed[at:at+HEADER.size]=header
            changed[at+HEADER.size:at+HEADER.size+32]=hashlib.sha256(header+payload).digest()
            path.write_bytes(changed)
            os.utime(path,ns=(before.st_atime_ns,before.st_mtime_ns))
            with self.assertRaisesRegex(TraceError,'member_source_changed'):resolver.read_bytes(ref)


if __name__=='__main__':unittest.main()
