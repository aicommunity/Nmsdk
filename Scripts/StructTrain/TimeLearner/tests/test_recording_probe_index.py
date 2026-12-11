import hashlib
import io
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from ..artifact_context import artifact_scope
from ..native_evidence import load
from ..recording_policy import _signed,wrap_job
from ..trace_io import TraceSessionWriter,probe_rows,iter_trace_records,FrameReader,FrameWriter


class RecordingProbeIndexTest(unittest.TestCase):
    def fixture(self,root,*,ambiguous=False):
        job=_signed(dict(kind='timelearner_native_probe_job',schema_version=1,synthetic_codec_fixture=True))
        envelope=wrap_job(job)
        (root/'job.json').write_text(json.dumps(job));(root/'recording-envelope.json').write_text(json.dumps(envelope))
        members=[]
        with (root/'recording.nmrec').open('xb') as data:
            s=TraceSessionWriter(data,dict(job_sha256=job['sha256'],envelope_sha256=envelope['sha256']))
            stream=s.register_stream([dict(name=n,units='raw',source='fixture') for n in ('stimulus','soma0')])
            for i in range(100):
                identity='trial-0' if ambiguous and i==99 else 'trial-'+str(i)
                packet=dict(observation=dict(specification=dict(trial_id=identity)),synthetic_codec_fixture=True)
                s.begin_trial(stream,dict(trial_id=identity))
                s.append_sample(stream,-0.,[-0.,float(i)])
                s.append_sample(stream,.0005,[1.,float(i+1)])
                s.end_observation(stream,complete=True,valid=True,reason='fixture',packet=packet)
                ref=dict(kind='nmsdk_trace_reference',schema_version=1,container='recording.nmrec',stream=stream,packet_trial_id=identity)
                for suffix,value in (('.json',packet),('.nmtrace',ref)):
                    raw=json.dumps(value).encode();path='nested/trial-'+str(i)+suffix
                    s.append_member(path,io.BytesIO(raw),len(raw),hashlib.sha256(raw).hexdigest())
                    members.append(dict(path=path,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
            s.end_run(dict(execution='completed'))
        records=[dict(path=p.name,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in root.iterdir()]
        (root/'execution.json').write_text(json.dumps(_signed(dict(artifacts=records+members))))

    def test_one_verification_pass_serves_many_virtual_probe_packets(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);self.fixture(root)
            with patch('Scripts.StructTrain.TimeLearner.artifact_ref.iter_trace_records',wraps=iter_trace_records) as scan:
                with artifact_scope(root):
                    for i in range(100):
                        path=root/('nested/trial-'+str(i)+'.json');packet=load(path)
                        rows=list(probe_rows(path.with_suffix('.nmtrace'),packet))
                        self.assertEqual(rows[0],['time','stimulus','soma0'])
                        self.assertEqual(rows[2],[.0005,1.,float(i+1)])
                        self.assertEqual(struct.pack('<dd',*rows[1][:2]),b'\0'*7+b'\x80'+b'\0'*7+b'\x80')
                    self.assertEqual(scan.call_count,1)
            self.assertFalse((root/'nested').exists())

    def test_rehashed_sample_with_preserved_stat_is_rejected_by_pinned_frame(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);self.fixture(root);source=root/'recording.nmrec'
            with artifact_scope(root):
                packet=load(root/'nested/trial-0.json')
                self.assertEqual(len(list(probe_rows(root/'nested/trial-0.nmtrace',packet))),3)
                old=source.read_bytes();stat=source.stat();frames=list(FrameReader(io.BytesIO(old)))
                target=next(f for f in frames if f.kind==4);changed=None
                for byte in range(1,256):
                    raw=bytearray(target.payload);raw[4+36]=byte
                    output=io.BytesIO();writer=FrameWriter(output)
                    for f in frames:writer.append(f.kind,bytes(raw) if f is target else f.payload,
                        stream=f.stream,trial=f.trial,schema=f.schema,revision=f.revision)
                    writer.finish()
                    if len(output.getvalue())==len(old):changed=output.getvalue();break
                self.assertIsNotNone(changed)
                source.write_bytes(changed);os.utime(source,ns=(stat.st_atime_ns,stat.st_mtime_ns))
                with self.assertRaisesRegex(ValueError,'probe_recording_source_changed'):
                    list(probe_rows(root/'nested/trial-0.nmtrace',packet))

    def test_duplicate_external_trial_ids_are_not_guessed(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);self.fixture(root,ambiguous=True)
            with artifact_scope(root):
                packet=load(root/'nested/trial-0.json')
                with self.assertRaisesRegex(ValueError,'missing_or_ambiguous'):
                    list(probe_rows(root/'nested/trial-0.nmtrace',packet))


if __name__=='__main__':unittest.main()
