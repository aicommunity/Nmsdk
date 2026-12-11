import hashlib
import io
import json
import struct
import unittest
from ..recording_policy import default_policy
from ..recording_members import PART
from ..trace_io import TraceSessionWriter,FrameReader,FrameWriter,TraceError,iter_trace_records


class RecordingMembersTest(unittest.TestCase):
    def fixture(self):
        data=io.BytesIO();policy=default_policy();policy['chunk_bytes']=4096
        session=TraceSessionWriter(data,dict(codec_fixture=True),policy=policy)
        values={'каталог/packet.json':b'{"exact":1.00}\r\n', 'empty':b'', 'large':bytes(range(256))*100}
        refs=[]
        for path,raw in values.items():
            refs.append(session.append_member(path,io.BytesIO(raw),len(raw),hashlib.sha256(raw).hexdigest(),'censored'))
        session.end_run(dict(execution='completed'))
        return data.getvalue(),values,refs

    def test_exact_bytes_empty_unicode_wide_members_and_positions(self):
        raw,expected,refs=self.fixture();actual={}
        for record in iter_trace_records(io.BytesIO(raw)):
            if record['kind']=='artifact_part':
                path=record['metadata']['path'];actual.setdefault(path,bytearray()).extend(record['data'])
                self.assertEqual(record['metadata']['source_status'],'censored')
        self.assertEqual(actual,expected)
        for ref in refs:
            frame=next(iter(FrameReader(io.BytesIO(raw),position=(ref['offset'],ref['sequence'],ref['preceding_raw_bytes']))))
            self.assertEqual(frame.trial,ref['member']);self.assertEqual(frame.kind,8)

    def rewrite(self,frames):
        output=io.BytesIO();writer=FrameWriter(output)
        for frame in frames:
            writer.append(frame.kind,frame.payload,stream=frame.stream,trial=frame.trial,schema=frame.schema,revision=frame.revision)
        writer.finish();return output.getvalue()

    def test_semantic_damage_is_detected_even_with_valid_frame_hashes(self):
        from dataclasses import replace
        raw,_,_=self.fixture();frames=list(FrameReader(io.BytesIO(raw)))
        large=next(i for i,f in enumerate(frames) if f.kind==8 and f.trial==3)
        changed=bytearray(frames[large+1].payload);struct.pack_into('<Q',changed,0,1)
        wrong_offset=[*frames];wrong_offset[large+1]=replace(frames[large+1],payload=bytes(changed))
        duplicate_path=[*frames];f=frames[large];offset,total,length=PART.unpack_from(f.payload)
        meta=json.loads(f.payload[PART.size:PART.size+length]);meta['path']='empty';encoded=json.dumps(meta).encode()
        duplicate_path[large]=replace(f,payload=PART.pack(offset,total,len(encoded))+encoded+f.payload[PART.size+length:])
        altered=bytearray(frames[large+1].payload);altered[-1]^=1
        wrong_content=[*frames];wrong_content[large+1]=replace(frames[large+1],payload=bytes(altered))
        for label,damaged in [('offset',wrong_offset),('duplicate_path',duplicate_path),('content',wrong_content),
                              ('dropped',frames[:large+1]+frames[large+2:]),
                              ('repeated',frames[:large+2]+frames[large+1:]),
                              ('interleaved',frames[:large+1]+frames[-1:])]:
            with self.subTest(label=label),self.assertRaises(TraceError):
                list(iter_trace_records(io.BytesIO(self.rewrite(damaged))))

    def test_short_extra_or_changed_source_poison_writer(self):
        for source,size,digest in [(b'a',2,hashlib.sha256(b'ab').hexdigest()),
                                   (b'ab',1,hashlib.sha256(b'a').hexdigest()),
                                   (b'a',1,'0'*64)]:
            with self.subTest(source=source,size=size,digest=digest):
                output=io.BytesIO();session=TraceSessionWriter(output,{})
                with self.assertRaises(TraceError):session.append_member('a',io.BytesIO(source),size,digest)
                with self.assertRaises(TraceError):session.end_run(dict(execution='completed'))
                reader=FrameReader(io.BytesIO(output.getvalue()),diagnostic=True);list(reader)
                self.assertFalse(reader.complete)

    def test_unsafe_duplicate_paths_and_truncation_cannot_pass(self):
        raw,_,_=self.fixture()
        for path in ('../escape','/absolute','a\\b','a//b','drive:foo','a/./b'):
            with self.subTest(path=path),self.assertRaises(TraceError):
                TraceSessionWriter(io.BytesIO(),{}).append_member(path,io.BytesIO(b''),0,hashlib.sha256(b'').hexdigest())
        for cut in (1,8,len(raw)//2,len(raw)-1):
            records=list(iter_trace_records(io.BytesIO(raw[:cut]),diagnostic=True))
            self.assertFalse(records[-1]['physical_complete']);self.assertIsNone(records[-1]['scientific_verdict'])


if __name__=='__main__':unittest.main()
