import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from ..recording_policy import _signed,wrap_job
from ..trace_io import TraceSessionWriter
from ..recording_audit import audit_recording_artifacts,copy_recorded_source


class RecordingAuditTest(unittest.TestCase):
    def test_scoped_repeated_audit_shares_verification_but_rejects_changed_bytes_with_restored_mtime(self):
        import os
        from unittest.mock import patch
        from ..artifact_context import artifact_scope
        from .. import artifact_ref
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);execution=_signed(self.fixture(root,'nested/trial.json'))
            (root/'execution.json').write_text(json.dumps(execution),encoding='utf-8')
            with artifact_scope(root):
                original=artifact_ref.iter_trace_records
                with patch.object(artifact_ref,'iter_trace_records',wraps=original) as scan:
                    first=audit_recording_artifacts(root,execution)
                    self.assertEqual(audit_recording_artifacts(root,execution),first)
                    self.assertEqual(scan.call_count,1)
                container=root/'recording.nmrec';before=container.stat();raw=container.read_bytes()
                container.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
                os.utime(container,ns=(before.st_atime_ns,before.st_mtime_ns))
                with self.assertRaisesRegex(ValueError,'artifact_changed'):
                    audit_recording_artifacts(root,execution)

    def test_scoped_metadata_cannot_be_rebound_to_a_rehashed_execution_inventory(self):
        import copy
        from ..artifact_context import artifact_scope
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);execution=_signed(self.fixture(root))
            (root/'execution.json').write_text(json.dumps(execution),encoding='utf-8')
            with artifact_scope(root):
                audit_recording_artifacts(root,execution)
                status=json.loads((root/'recording-status.json').read_bytes());status['samples']=1
                changed=root/'recording-status.json';changed.write_text(json.dumps(status),encoding='utf-8')
                other=copy.deepcopy(execution)
                for record in other['artifacts']:
                    if record['path']==changed.name:
                        record.update(bytes=changed.stat().st_size,sha256=hashlib.sha256(changed.read_bytes()).hexdigest())
                other=_signed(other);(root/'execution.json').write_text(json.dumps(other),encoding='utf-8')
                with self.assertRaisesRegex(ValueError,'scope_execution_changed'):
                    audit_recording_artifacts(root,other)

    def fixture(self,root,member=None):
        job=_signed(dict(kind='timelearner_native_probe_job',schema_version=1,synthetic_codec_fixture=True))
        envelope=wrap_job(job)
        (root/'job.json').write_text(json.dumps(job))
        (root/'recording-envelope.json').write_text(json.dumps(envelope))
        with (root/'recording.nmrec').open('xb') as data,(root/'recording.nmrec.index').open('xb') as index:
            session=TraceSessionWriter(data,dict(job_sha256=job['sha256'],envelope_sha256=envelope['sha256']),index=index)
            if member:
                raw=b'{"precise":1.00}\r\n'
                session.append_member(member,io.BytesIO(raw),len(raw),hashlib.sha256(raw).hexdigest(),'censored')
            session.end_run(dict(execution='cancelled'))
        status=dict(kind='nmsdk_recording_status',schema_version=1,closed=True,invalid=False,samples=0,
                    observations=0,scientific_verdict=None)
        if member:status['artifacts']=1
        (root/'recording-status.json').write_text(json.dumps(status))
        execution=dict(job_sha256=job['sha256'],execution='cancelled')
        self.records(root,execution)
        if member and member not in {r['path'] for r in execution['artifacts']}:
            execution['artifacts'].append(dict(path=member,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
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

    def test_input_context_metadata_is_checked_separately_from_observations(self):
        from .test_recording_source_jobs import RecordingSourceJobsTest
        from ..recording_source_jobs import wrap_source_job
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);execution=self.fixture(root)
            envelope=wrap_source_job(json.loads((root/'job.json').read_bytes()),RecordingSourceJobsTest().sources())
            body=dict(kind='timelearner_recording_input_context',schema_version=1,
                      source_job_sha256=envelope['sha256'],original_input_path='/original/job.json',
                      recording_sources=envelope['recording_sources'])
            path=root/'recording-input.json';path.write_text(json.dumps(_signed(body)),encoding='utf-8')
            self.records(root,execution)
            result=audit_recording_artifacts(root,execution)
            self.assertIn(path.name,result['auxiliary_paths'])
            self.assertEqual(result['logical_observations'],0)
            self.assertIsNone(result['scientific_verdict'])
            path.write_text(json.dumps(_signed({**body,'schema_version':True})),encoding='utf-8')
            self.records(root,execution)
            with self.assertRaisesRegex(ValueError,'provenance_schema'):audit_recording_artifacts(root,execution)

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

    def test_logical_members_are_audited_and_snapshot_copies_container_once(self):
        from ..native_evidence import load
        with tempfile.TemporaryDirectory() as name:
            base=Path(name);root=base/'source';root.mkdir()
            execution=_signed(self.fixture(root,'nested/trial.json'))
            (root/'execution.json').write_text(json.dumps(execution))
            self.assertEqual(audit_recording_artifacts(root,execution)['status']['artifacts'],1)
            copied=copy_recorded_source(root/'job.json',base/'copy')
            self.assertFalse((copied.parent/'nested').exists())
            self.assertEqual(load(copied.parent/'nested/trial.json'),dict(precise=1.))
            self.assertEqual((root/'recording.nmrec').read_bytes(),(copied.parent/'recording.nmrec').read_bytes())

    def test_member_binding_and_file_collision_are_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);execution=self.fixture(root,'nested/trial.json')
            execution['artifacts'][-1]['sha256']='0'*64
            with self.assertRaisesRegex(ValueError,'member_binding_changed'):audit_recording_artifacts(root,execution)
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);execution=self.fixture(root,'job.json')
            with self.assertRaisesRegex(ValueError,'member_file_collision'):audit_recording_artifacts(root,execution)

    def test_declared_proof_index_is_auxiliary_without_becoming_scientific_evidence(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            execution = self.fixture(root, 'recording-objects/index.jsonl')
            result = audit_recording_artifacts(root, execution)
            self.assertIn('recording-objects/index.jsonl', result['auxiliary_paths'])
            self.assertIsNone(result['scientific_verdict'])
            # This layer binds bytes only. ProofSource must separately parse and
            # validate the index before a scientific consumer can use it.
