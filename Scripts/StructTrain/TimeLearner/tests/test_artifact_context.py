import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from ..artifact_context import artifact_scope,artifact_paths
from ..native_evidence import load
from ..recording_policy import _signed,wrap_job
from ..trace_io import TraceSessionWriter


class ArtifactContextTest(unittest.TestCase):
    def fixture(self,root):
        job=_signed(dict(kind='timelearner_native_probe_job',schema_version=1,synthetic_codec_fixture=True))
        envelope=wrap_job(job)
        (root/'job.json').write_text(json.dumps(job));(root/'recording-envelope.json').write_text(json.dumps(envelope))
        raw=b'{"precise":1.00}\r\n'
        with (root/'recording.nmrec').open('xb') as data:
            session=TraceSessionWriter(data,dict(job_sha256=job['sha256'],envelope_sha256=envelope['sha256']))
            session.append_member('nested/trial.json',io.BytesIO(raw),len(raw),hashlib.sha256(raw).hexdigest())
            session.end_run(dict(execution='cancelled'))
        records=[dict(path=p.name,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                 for p in root.iterdir() if p.is_file()]
        records.append(dict(path='nested/trial.json',bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        execution=_signed(dict(job_sha256=job['sha256'],execution='cancelled',artifacts=records))
        (root/'execution.json').write_text(json.dumps(execution));return execution

    def test_existing_json_reader_and_globs_use_one_scoped_disk_index(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name).resolve(strict=True);self.fixture(root)
            self.assertEqual(load(root/'nested/trial.json'),dict(precise=1.))
            self.assertFalse((root/'nested').exists())
            with artifact_scope(root) as scope:
                with artifact_scope(root/'nested/trial.json') as same:self.assertIs(scope,same)
                self.assertEqual(list(artifact_paths(root,'nested/*.json')),[root/'nested/trial.json'])
                self.assertNotIn(root/'nested/trial.json',artifact_paths(root,'*.json'))
                self.assertIn(root/'nested/trial.json',artifact_paths(root,'**/*.json'))
                self.assertEqual(list(artifact_paths(root/'nested','*.json')),[root/'nested/trial.json'])
            self.assertFalse((root/'nested').exists())
            self.assertFalse(scope.resolver.containers)

    def test_composite_primary_mirror_uses_exact_member_bytes(self):
        from ..composite_primary import filesystem_primary_resolver
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);self.fixture(root)
            self.assertEqual(filesystem_primary_resolver(root)('nested/trial.json'),b'{"precise":1.00}\r\n')
            self.assertFalse((root/'nested').exists())

    def test_rehashed_manifest_cannot_change_member_binding(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);execution=self.fixture(root)
            execution['artifacts'][-1]['sha256']='0'*64
            (root/'execution.json').write_text(json.dumps(_signed(execution)))
            with self.assertRaisesRegex(ValueError,'logical_binding_changed'):load(root/'nested/trial.json')


if __name__=='__main__':unittest.main()
