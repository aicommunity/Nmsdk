import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from ..artifact_context import artifact_scope,open_artifact
from ..probe_primary import primary_trace_source
from ..trace_io import probe_rows, TraceSessionWriter
from ..recording_policy import _signed,wrap_job
from . import test_recording_probe_index


class RecordingProbePrimaryTest(unittest.TestCase):
    def test_existing_csv_member_streams_through_common_reader_and_exact_report_copy(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);job=_signed(dict(kind='timelearner_native_probe_job',schema_version=1,synthetic_codec_fixture=True))
            envelope=wrap_job(job);records=[]
            (root/'job.json').write_text(json.dumps(job));(root/'recording-envelope.json').write_text(json.dumps(envelope))
            raw=b'time,stimulus,soma0\r\n-0.00,1.000,2e0\r\n'
            unicode=('\u03b1'*700000+'\r\n').encode()
            with (root/'recording.nmrec').open('xb') as data:
                s=TraceSessionWriter(data,dict(job_sha256=job['sha256'],envelope_sha256=envelope['sha256']))
                for path,content in (('nested/trace.csv',raw),('nested/unicode.txt',unicode)):
                    s.append_member(path,io.BytesIO(content),len(content),hashlib.sha256(content).hexdigest())
                    records.append(dict(path=path,bytes=len(content),sha256=hashlib.sha256(content).hexdigest()))
                s.end_run(dict(execution='converted'))
            for p in root.iterdir():
                if p.is_file():records.append(dict(path=p.name,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
            (root/'execution.json').write_text(json.dumps(_signed(dict(artifacts=records))))
            out=root/'primary';out.mkdir()
            with artifact_scope(root),primary_trace_source(root/'nested/trace.csv') as source:
                self.assertEqual(list(probe_rows(root/'nested/trace.csv',{})),[['time','stimulus','soma0'],['-0.00','1.000','2e0']])
                self.assertEqual(source.copy(out),'trace.csv')
                digest=hashlib.sha256();count=0
                with open_artifact(root/'nested/unicode.txt',encoding='utf-8',newline='') as stream:
                    for block in iter(lambda:stream.read(8192),''):
                        digest.update(block.encode());count+=len(block)
                self.assertEqual(count,700002);self.assertEqual(digest.hexdigest(),hashlib.sha256(unicode).hexdigest())
            self.assertEqual((out/'trace.csv').read_bytes(),raw)
            self.assertFalse((root/'nested').exists())

    def test_virtual_reference_becomes_portable_binary_without_csv(self):
        with tempfile.TemporaryDirectory() as name:
            base=Path(name);root=base/'job';root.mkdir();test_recording_probe_index.RecordingProbeIndexTest().fixture(root)
            out=base/'primary';out.mkdir()
            with artifact_scope(root),primary_trace_source(root/'nested/trial-0.nmtrace') as source:
                original_sha=source.source_sha256
                self.assertEqual(source.copy(out),'trace.nmtrace')
            ref=json.loads((out/'trace.nmtrace').read_bytes())
            packet=dict(observation=dict(specification=dict(trial_id='trial-0')),synthetic_codec_fixture=True)
            self.assertEqual(list(probe_rows(out/'trace.nmtrace',packet))[2],[.0005,1.,1.])
            self.assertEqual(ref['container'],'trace.nmrec')
            self.assertEqual((out/'trace.nmrec').read_bytes(),(root/'recording.nmrec').read_bytes())
            self.assertEqual(original_sha,hashlib.sha256((out/'source-trace.nmtrace').read_bytes()).hexdigest())
            self.assertEqual(list(out.glob('*.csv')),[])

    def test_legacy_bytes_remain_exact_and_changed_source_never_publishes(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);csv=root/'old.csv';raw=b'time,stimulus,soma0\r\n-0.00,1.000,2e0\r\n';csv.write_bytes(raw)
            out=root/'primary';out.mkdir()
            with primary_trace_source(csv) as source:
                self.assertEqual(source.copy(out),'trace.csv')
            self.assertEqual((out/'trace.csv').read_bytes(),raw)
            other=root/'changed';other.mkdir()
            with primary_trace_source(csv) as source:
                csv.write_bytes(raw.replace(b'2e0',b'3e0'))
                with self.assertRaisesRegex(ValueError,'content_changed'):source.copy(other)
            self.assertFalse((other/'trace.csv').exists())

    def test_direct_container_is_copied_with_its_format_and_full_integrity(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);path=root/'input.nmrec';out=root/'primary';out.mkdir()
            with path.open('xb') as data:
                writer=TraceSessionWriter(data,dict(synthetic_codec_fixture=True))
                writer.end_run(dict(execution='converted'))
            with primary_trace_source(path) as source:
                self.assertEqual(source.copy(out),'trace.nmrec')
            self.assertEqual((out/'trace.nmrec').read_bytes(),path.read_bytes())
            self.assertFalse((out/'trace.csv').exists())


if __name__=='__main__':unittest.main()
