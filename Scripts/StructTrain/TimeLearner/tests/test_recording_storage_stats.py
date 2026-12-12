import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from ..recording_storage_stats import measure_container
from ..trace_io import TraceSessionWriter,TraceError


class RecordingStorageStatsTest(unittest.TestCase):
    def fixture(self,path):
        model=b'exact compressed model fixture\x00'*(120000)
        with path.open('xb') as data:
            writer=TraceSessionWriter(data,dict(synthetic_codec_fixture=True))
            stream=writer.register_stream([dict(name='potential',units='raw',source='fixture')])
            writer.begin_trial(stream,dict(trial_id='first'))
            writer.append_sample(stream,-0.,[-0.]);writer.append_event(stream,dict(kind='input',time=0.))
            writer.end_observation(stream,complete=False,valid=False,reason='fixture')
            writer.append_member('model-objects/model.qz',io.BytesIO(model),len(model),hashlib.sha256(model).hexdigest(),'model_object')
            metadata=b'{"precise":1.00}\r\n'
            writer.append_member('trial.json',io.BytesIO(metadata),len(metadata),hashlib.sha256(metadata).hexdigest(),'censored')
            writer.end_run(dict(execution='completed'))
        return model,metadata

    def test_all_physical_bytes_are_accounted_across_model_parts(self):
        with tempfile.TemporaryDirectory() as name:
            path=Path(name)/'recording.nmrec';model,metadata=self.fixture(path)
            result=measure_container(path);groups=result['categories']
            self.assertEqual(sum(g['stored_bytes'] for g in groups.values()),path.stat().st_size)
            self.assertEqual(groups['model_objects']['logical_member_bytes'],len(model))
            self.assertGreater(groups['model_objects']['records'],1)
            self.assertEqual(groups['model_objects']['logical_members'],1)
            self.assertEqual(groups['metadata']['logical_member_bytes'],len(metadata))
            self.assertEqual(groups['events']['records'],1)
            self.assertEqual((result['samples'],result['observations']),(1,1))
            self.assertIsNone(result['scientific_verdict']);self.assertIsNone(result['performance_verdict'])

    def test_damaged_or_unclosed_bytes_never_receive_an_accounting_receipt(self):
        with tempfile.TemporaryDirectory() as name:
            path=Path(name)/'recording.nmrec';self.fixture(path);raw=path.read_bytes()
            for damaged in (raw[:-1],raw+b'extra',raw[:100]):
                path.write_bytes(damaged)
                with self.assertRaises((ValueError,TraceError)):measure_container(path)
