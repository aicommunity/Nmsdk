import hashlib
import io
from pathlib import Path
import struct
import unittest
from ..recording_index import VerificationIndex
from ..trace_io import TraceError


class RecordingIndexTest(unittest.TestCase):
    def test_retained_lazy_indexes_close_handles_before_interpreter_temp_cleanup(self):
        import json,subprocess,sys,tempfile
        root=Path(__file__).resolve().parents[4]
        code='''import sys,json,tempfile
from pathlib import Path
sys.path.insert(0,sys.argv[1]);tempfile.tempdir=sys.argv[2]
from Scripts.StructTrain.TimeLearner.recording_index import VerificationIndex
from Scripts.StructTrain.TimeLearner.recording_members import MemberPaths
retained=[VerificationIndex(),MemberPaths()]
retained[0].append(0,b'x'*32);retained[0].seal()
retained[1].add('retained-until-interpreter-exit')
(Path(sys.argv[2])/'paths.json').write_text(json.dumps([v.directory.name for v in retained]))
'''
        with tempfile.TemporaryDirectory() as name:
            result=subprocess.run([sys.executable,'-I','-B','-c',code,str(root),name],
                                  stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
            self.assertEqual(result.stderr,b'')
            for path in json.loads((Path(name)/'paths.json').read_bytes()):
                self.assertFalse(Path(path).exists(),path)

    def test_model_revisions_are_stable_disk_ordinals_and_rehashed_mismatch_fails(self):
        from ..trace_io import TraceSessionWriter,iter_trace_records,FrameReader,FrameWriter
        data=io.BytesIO();session=TraceSessionWriter(data,dict(synthetic_codec_fixture=True))
        stream=session.register_stream([dict(name='fixture',units='raw',source='codec_fixture')])
        for sha in ('a'*64,'b'*64,'a'*64):
            session.begin_trial(stream,{},model_revision=sha)
            session.append_sample(stream,-0.,[-0.])
            session.end_observation(stream,complete=False,valid=False,reason='codec_fixture')
        session.end_run({})
        records=list(iter_trace_records(io.BytesIO(data.getvalue())))
        self.assertEqual([r['revision'] for r in records if r['kind']=='record' and r['type']==3],[1,2,1])
        frames=list(FrameReader(io.BytesIO(data.getvalue())));changed=io.BytesIO();writer=FrameWriter(changed)
        for frame in frames:
            payload=frame.payload.replace(b'a'*64,b'c'*64) if frame.kind==3 and frame.trial==3 else frame.payload
            writer.append(frame.kind,payload,stream=frame.stream,trial=frame.trial,schema=frame.schema,revision=frame.revision)
        writer.finish()
        with self.assertRaisesRegex(TraceError,'model_revision_binding'):
            list(iter_trace_records(io.BytesIO(changed.getvalue())))

    def test_large_verification_table_uses_visible_disk_files(self):
        index=VerificationIndex();root=Path(index.directory.name)
        try:
            for sequence in range(70000):
                index.append(sequence,hashlib.sha256(struct.pack('<Q',sequence)).digest())
            index.seal()
            self.assertEqual((root/'frames.bin').stat().st_size,70000*32)
            for sequence in (0,65535,65536,69999):
                self.assertEqual(index.get(sequence),hashlib.sha256(struct.pack('<Q',sequence)).digest())
            self.assertIsNone(index.get(70000))
        finally:
            index.close()
        self.assertFalse(root.exists())

    def test_packet_closures_can_arrive_out_of_trial_order(self):
        index=VerificationIndex()
        try:
            for trial in range(1,4):index.begin_trial(trial)
            index.packet(2,3,'ab'*32);index.packet(1,1,'cd'*32);index.seal()
            self.assertEqual(index.get_packet((2,3)),'ab'*32)
            self.assertEqual(index.get_packet((1,1)),'cd'*32)
            self.assertIsNone(index.get_packet((2,2)))
            self.assertIsNone(index.get_packet((1,3)))
        finally:index.close()

    def test_unsealed_wrong_sequence_and_truncated_indexes_refuse_reads(self):
        index=VerificationIndex()
        try:
            with self.assertRaises(TraceError):index.get(0)
            with self.assertRaises(TraceError):index.append(1,b'x'*32)
            with self.assertRaises(TraceError):index.begin_trial(1000000000000)
            index.append(0,b'x'*32);index.seal();index.frames.truncate(10)
            with self.assertRaisesRegex(TraceError,'truncated'):index.get(0)
        finally:index.close()
