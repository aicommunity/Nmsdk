import json
from pathlib import Path
import tempfile
import unittest
from ..recording_policy import default_policy, wrap_job
from ..recording_run import prepare, summary
from . import test_recording_audit


class RecordingRunTest(unittest.TestCase):
    def test_explicit_legacy_preflight_and_summary_keep_legacy_validation(self):
        from ..recording_policy import legacy_policy,_signed
        import hashlib
        job=_signed(dict(kind='timelearner_native_probe_job',schema_version=1))
        policy=legacy_policy()
        envelope=prepare(job,policy,'probe',dict(help_text='recording-envelope-v1 legacy-recording-v1'),contained=True,file_source=False)
        with self.assertRaisesRegex(ValueError,'capability_missing'):
            prepare(job,policy,'probe',dict(help_text='recording-envelope-v1 nmrec-v1'),contained=True,file_source=False)
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            for path,value in (('job.json',job),('recording-envelope.json',envelope)):
                (root/path).write_text(json.dumps(value))
            (root/'trial.csv').write_bytes(b'time,stimulus,soma0\r\n0,0,-0\r\n')
            execution=_signed(dict(job_sha256=job['sha256'],artifacts=[dict(path=p.name,bytes=p.stat().st_size,
                sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in root.iterdir()]))
            (root/'execution.json').write_text(json.dumps(execution))
            checked=summary(root,job,envelope,auditable=True)
            self.assertEqual(checked['status'],'legacy_validated');self.assertEqual(checked['containers'],[])
            self.assertIsNone(checked['samples']);self.assertIsNone(checked['scientific_verdict'])
            self.assertNotEqual(checked['attempt_identity'],summary(root,job,wrap_job(job),auditable=False)['attempt_identity'])
            (root/'trial.csv').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'artifact_changed'):summary(root,job,envelope,auditable=True)

    def test_calibration_and_posttune_share_the_explicit_envelope_contract(self):
        from ..recording_policy import _signed
        for mode,kind in (('calibrate','timelearner_native_calibration_job'),('posttune','timelearner_native_post_tune_job')):
            with self.subTest(mode=mode):
                job=_signed(dict(kind=kind,schema_version=1,synthetic_codec_fixture=True))
                value=prepare(job,default_policy(),mode,dict(help_text='recording-envelope-v1 nmrec-v1'),
                              contained=True,file_source=False)
                self.assertEqual(value['job'],job)
                with self.assertRaisesRegex(ValueError,'requires_contained'):
                    prepare(job,default_policy(),mode,dict(help_text='recording-envelope-v1 nmrec-v1'),
                            contained=False,file_source=False)

    def test_preflight_refuses_missing_capability_unsupported_mode_and_diagnostics(self):
        job = dict(kind='timelearner_native_probe_job', schema_version=1)
        from ..recording_policy import _signed
        job = _signed(job)
        cli = dict(help_text='recording-envelope-v1 nmrec-v1')
        options = dict(contained=True, file_source=False)
        envelope = prepare(job, default_policy(), 'probe', cli, **options)
        self.assertEqual(envelope['job'], job)
        for mode, help_text, flags in (
            ('probe', 'nmrec-v1', options),
            ('export', cli['help_text'], options),
            ('probe', cli['help_text'], dict(contained=False, file_source=False)),
            ('probe', cli['help_text'], dict(contained=True, file_source=True))):
            with self.subTest(mode=mode, flags=flags, help=help_text), self.assertRaises(ValueError):
                prepare(job, default_policy(), mode, dict(help_text=help_text), **flags)
        policy=default_policy()
        policy['diagnostics']=dict(components=['$.Owner.Neuron.Soma1'], maximum_bytes=4096, maximum_model_seconds=1.)
        with self.assertRaisesRegex(ValueError, 'capability_missing'):
            prepare(job, policy, 'probe', cli, **options)
        accepted=prepare(job,policy,'probe',dict(help_text=cli['help_text']+' addressed-component-numeric-v1'),**options)
        self.assertEqual(accepted['recording']['diagnostics'],policy['diagnostics'])

    def test_verified_summary_binds_policy_container_and_counters(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            execution=test_recording_audit.RecordingAuditTest().fixture(root)
            from ..recording_policy import _signed
            execution=_signed(execution)
            (root/'execution.json').write_text(json.dumps(execution))
            job=json.loads((root/'job.json').read_bytes())
            envelope=wrap_job(job)
            checked=summary(root,job,envelope,auditable=True)
            self.assertEqual(checked['status'],'verified')
            self.assertEqual(checked['logical_observations'],0)
            self.assertEqual(checked['containers'][0]['path'],'recording.nmrec')
            changed=default_policy();changed['chunk_bytes']=4096
            altered=wrap_job(job,changed)
            with self.assertRaisesRegex(ValueError,'executed_envelope'):
                summary(root,job,altered,auditable=True)
            unverified=summary(root,job,altered,auditable=False)
            self.assertNotEqual(checked['attempt_identity'],unverified['attempt_identity'])
            self.assertEqual(unverified['status'],'unverified')
            self.assertEqual(unverified['containers'],[])
            self.assertIsNone(unverified['samples'])

    def test_recording_failure_stays_separate_and_forbids_positive_publication(self):
        from ..recording_policy import _signed
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);job=_signed(dict(kind='timelearner_native_probe_job',schema_version=1))
            envelope=wrap_job(job)
            failure=_signed(dict(kind='nmsdk_recording_failure',schema_version=1,recording_invalid=True,
                reason='short_write',job_sha256=job['sha256'],envelope_sha256=envelope['sha256'],
                physical_result=None,scientific_verdict=None))
            path=root/'recording-failure.json';path.write_text(json.dumps(failure))
            invalid=summary(root,job,envelope,auditable=False)
            self.assertEqual(invalid['status'],'recording_invalid')
            self.assertEqual(invalid['diagnostic_reason'],'short_write')
            with self.assertRaisesRegex(ValueError,'recording_invalid'):
                summary(root,job,envelope,auditable=True)
            failure['reason']='tampered';path.write_text(json.dumps(failure))
            with self.assertRaisesRegex(ValueError,'failure_record_changed'):
                summary(root,job,envelope,auditable=False)


if __name__=='__main__':
    unittest.main()
