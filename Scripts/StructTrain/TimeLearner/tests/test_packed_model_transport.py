import base64
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from ..model_transport import write_model_transport,resolve_model_transport,ModelObjectEmitter
from ..trace_io import TraceSessionWriter,FrameReader,FrameWriter


class PackedModelTransportTest(unittest.TestCase):
    def fixture(self,root):
        shared='precise \u03b1\u03b2\u03b3 model object '*100000
        value=dict(sha256='codec_fixture_not_native_proof',before=dict(identity=shared),after=dict(identity=shared),graph=[1.,2.,17])
        with (root/'recording.nmrec').open('xb') as data,(root/'recording.nmrec.index').open('xb') as index:
            s=TraceSessionWriter(data,dict(synthetic_codec_fixture=True),index=index)
            with ModelObjectEmitter(s) as emitter:
                a=write_model_transport(value,root,object_sink=emitter)
                b=write_model_transport(dict(value,revision=2),root,object_sink=emitter)
            self.assertEqual(s.members,3)
            s.end_run(dict(execution='converted'))
        return value,a,b

    def edit(self,envelope,change):
        value=dict(envelope);raw=json.loads(base64.b64decode(value['payload_base64']))
        change(raw);encoded=json.dumps(raw,separators=(',',':'),ensure_ascii=False).encode()
        value.update(payload_base64=base64.b64encode(encoded).decode(),payload_sha256=hashlib.sha256(encoded).hexdigest())
        return value

    def test_exact_shared_objects_are_members_with_fixed_physical_file_count(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);value,a,b=self.fixture(root)
            self.assertEqual(a['schema_version'],2);self.assertEqual(resolve_model_transport(a,root),value)
            self.assertEqual(resolve_model_transport(b,root),dict(value,revision=2))
            self.assertEqual({p.name for p in root.iterdir()},{'recording.nmrec','recording.nmrec.index'})

    def test_job_envelope_and_model_restore_through_common_loader(self):
        from ..native_evidence import load
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            model=dict(kind='fixture-model',sha256='model-fixture',native_xml='x'*8192,
                       identity=dict(data='y'*8192))
            job=dict(kind='fixture-job',sha256='job-fixture',source=model)
            envelope=dict(kind='timelearner_recorded_job',schema_version=1,job=job,sha256='envelope-fixture')
            with (root/'recording.nmrec').open('xb') as data,(root/'recording.nmrec.index').open('xb') as index:
                session=TraceSessionWriter(data,dict(synthetic_codec_fixture=True),index=index)
                with ModelObjectEmitter(session) as emitter:
                    for filename,value in [('job.json',job),('recording-envelope.json',envelope),('model.json',model)]:
                        transport=write_model_transport(value,root,object_sink=emitter)
                        (root/filename).write_text(json.dumps(transport),encoding='utf-8')
                    # Two common boundaries plus three distinct document skeletons.
                    self.assertEqual(session.members,5)
                session.end_run(dict(execution='converted'))
            from ..recording_policy import _signed
            records=[dict(path=p.name,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                     for p in root.iterdir() if p.is_file()]
            (root/'execution.json').write_text(json.dumps(_signed(dict(artifacts=records))),encoding='utf-8')
            for filename,value in [('job.json',job),('recording-envelope.json',envelope),('model.json',model)]:
                self.assertEqual(load(root/filename),value)
                self.assertLess((root/filename).stat().st_size,4096)
            self.assertFalse((root/'model-objects').exists())

    def test_missing_and_changed_positions_or_raw_object_hash_refuse(self):
        changes=[lambda x:x['root']['artifact'].__setitem__('offset',0),
                 lambda x:x['root']['artifact'].__setitem__('member',999),
                 lambda x:x['references'][0]['object']['artifact'].__setitem__('sha256','0'*64),
                 lambda x:x['root'].pop('artifact')]
        for i,change in enumerate(changes):
            with self.subTest(case=i),tempfile.TemporaryDirectory() as name:
                root=Path(name);_,a,_=self.fixture(root)
                with self.assertRaises((ValueError,RuntimeError)):resolve_model_transport(self.edit(a,change),root)

    def test_rehashed_bad_lifecycle_and_truncated_container_do_not_import(self):
        for mutation in ('lifecycle','truncated'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as name:
                root=Path(name);_,a,_=self.fixture(root);path=root/'recording.nmrec';raw=path.read_bytes()
                if mutation=='truncated':path.write_bytes(raw[:-1])
                else:
                    result=io.BytesIO();writer=FrameWriter(result)
                    for frame in FrameReader(io.BytesIO(raw)):
                        payload=frame.payload
                        if frame.kind==1:
                            value=json.loads(payload)
                            if 'terminal' in value:value['artifacts']+=1;payload=json.dumps(value).encode()
                        writer.append(frame.kind,payload,stream=frame.stream,trial=frame.trial,schema=frame.schema,revision=frame.revision)
                    writer.finish();path.write_bytes(result.getvalue())
                with self.assertRaises((ValueError,RuntimeError)):resolve_model_transport(a,root)


if __name__=='__main__':unittest.main()
