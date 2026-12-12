import csv
from pathlib import Path
import struct
import tempfile
import unittest
from ..trace_io import TraceSessionWriter
from ..recording_export import export_csv


class RecordingExportTest(unittest.TestCase):
    def test_explicit_trial_and_wide_rows_roundtrip_through_text(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);source=root/'trace.nmrec';target=root/'trace.csv'
            values=[-0.]+[i/3 for i in range(1,700)]
            with source.open('xb') as data:
                writer=TraceSessionWriter(data,{'synthetic_codec_fixture':True})
                stream=writer.register_stream([dict(name=str(i),source='fixture',units='raw') for i in range(700)])
                writer.policy['chunk_bytes']=4096
                writer.begin_trial(stream,{'trial_id':'one'});writer.append_sample(stream,-0.,values)
                writer.end_observation(stream,complete=False,valid=False,reason='fixture')
                writer.begin_trial(stream,{'trial_id':'two'});writer.append_sample(stream,1.,[9.]*700)
                writer.end_observation(stream,complete=False,valid=False,reason='fixture');writer.end_run({'execution':'completed'})
            result=export_csv(source,target,stream_id=1,trial_id=1)
            with target.open(newline='') as data:
                rows=list(csv.reader(data))
            self.assertEqual(len(rows),2);self.assertEqual(result['samples'],1)
            actual=list(map(float,rows[1]))
            self.assertEqual(struct.pack('<701d',*actual),struct.pack('<701d',-0.,*values))
            with self.assertRaises(FileExistsError):export_csv(source,target,stream_id=1,trial_id=1)

    def test_bad_container_or_missing_trial_never_publishes_final_csv(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);source=root/'bad.nmrec';source.write_bytes(b'broken')
            with self.assertRaises(ValueError):export_csv(source,root/'bad.csv',stream_id=1,trial_id=1)
            self.assertFalse((root/'bad.csv').exists());self.assertTrue((root/'bad.csv.pending').exists())
