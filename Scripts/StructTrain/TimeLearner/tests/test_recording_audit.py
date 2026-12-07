import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from ..recording_policy import _signed,wrap_job
from ..trace_io import TraceSessionWriter
from ..recording_audit import audit_recording_artifacts,copy_recorded_source


class RecordingAuditTest(unittest.TestCase):
    def fixture(self,root):
        job=_signed(dict(kind='timelearner_native_probe_job',schema_version=1,synthetic_codec_fixture=True))
        envelope=wrap_job(job)
        (root/'job.json').write_text(json.dumps(job))
        (root/'recording-envelope.json').write_text(json.dumps(envelope))
        with (root/'recording.nmrec').open('xb') as data,(root/'recording.nmrec.index').open('xb') as index:
            session=TraceSessionWriter(data,dict(job_sha256=job['sha256'],envelope_sha256=envelope['sha256']),index=index)
            session.end_run(dict(execution='cancelled'))
        status=dict(kind='nmsdk_recording_status',schema_version=1,closed=True,invalid=False,samples=0,
                    observations=0,scientific_verdict=None)
        (root/'recording-status.json').write_text(json.dumps(status))
        execution=dict(job_sha256=job['sha256'],execution='cancelled')
        self.records(root,execution)
        return execution

    def records(self,root,execution):
        execution['artifacts']=[dict(path=p.relative_to(root).as_posix(),bytes=p.stat().st_size,
            sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in root.rglob('*') if p.is_file()]

    def test_exact_recording_scope_and_status_are_checked(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);execution=self.fixture(root)
            result=audit_recording_artifacts(root,execution)
            self.assertEqual(result['logical_observations'],0)
            self.assertIsNone(result['scientific_verdict'])
            status=json.loads((root/'recording-status.json').read_bytes());status['samples']=1
            (root/'recording-status.json').write_text(json.dumps(status));self.records(root,execution)
            with self.assertRaisesRegex(ValueError,'counters'):
                audit_recording_artifacts(root,execution)

    def test_extra_missing_and_changed_artifacts_are_rejected(self):
        for mutation in ('extra','missing','changed'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as name:
                root=Path(name);execution=self.fixture(root)
                if mutation=='extra':(root/'extra.txt').write_text('unexpected')
                elif mutation=='missing':(root/'recording-status.json').unlink()
                else:(root/'recording.nmrec').write_bytes(b'changed')
                with self.assertRaises((ValueError,FileNotFoundError)):
                    audit_recording_artifacts(root,execution)

    def test_snapshot_retains_the_exact_checked_namespace(self):
        with tempfile.TemporaryDirectory() as name:
            base=Path(name);root=base/'source';root.mkdir();execution=self.fixture(root)
            execution=_signed(execution)
            (root/'execution.json').write_text(json.dumps(execution))
            copied=copy_recorded_source(root/'job.json',base/'copy')
            self.assertEqual(copied,base/'copy/job.json')
            for path in root.rglob('*'):
                if path.is_file():
                    self.assertEqual(path.read_bytes(),(copied.parent/path.relative_to(root)).read_bytes())
