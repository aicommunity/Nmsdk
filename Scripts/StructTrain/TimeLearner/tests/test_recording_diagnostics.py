import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from ..recording_policy import _signed,default_policy,wrap_job
from ..trace_io import TraceSessionWriter
from ..recording_audit import audit_recording_artifacts


class DiagnosticRecordingAuditTest(unittest.TestCase):
    def fixture(self,root,*,source='$.Node:state',maximum_bytes=1024,timestamp=.01,enabled=True):
        policy=default_policy()
        if enabled:policy['diagnostics']=dict(components=['$.Node'],maximum_bytes=maximum_bytes,maximum_model_seconds=.01)
        job=_signed(dict(kind='timelearner_native_probe_job',schema_version=1,synthetic_codec_fixture=True))
        envelope=wrap_job(job,policy)
        for path,value in (('job.json',job),('recording-envelope.json',envelope)):(root/path).write_text(json.dumps(value))
        with (root/'recording.nmrec').open('xb') as data,(root/'recording.nmrec.index').open('xb') as index:
            writer=TraceSessionWriter(data,dict(job_sha256=job['sha256'],envelope_sha256=envelope['sha256']),policy=policy,index=index)
            physical=writer.register_stream([dict(name='required',units='raw',source='native')])
            diagnostic=writer.register_stream([dict(name=source,units='model_units_SI_unverified',
                source='addressed_component_numeric:'+source)],rest_convention='diagnostic_raw_native',dimensions=[1,17])
            writer.begin_trial(physical,{});writer.begin_trial(diagnostic,{})
            for time in (0.,timestamp):
                writer.append_sample(physical,time,[time]);writer.append_sample(diagnostic,time,[-0.]*17)
            for stream in (physical,diagnostic):writer.end_observation(stream,complete=True,valid=True,reason='physical_window_closed')
            writer.end_run(dict(execution='completed'))
        status=dict(kind='nmsdk_recording_status',schema_version=1,closed=True,invalid=False,samples=4,observations=2,scientific_verdict=None)
        (root/'recording-status.json').write_text(json.dumps(status))
        diagnostic_status=dict(kind='nmsdk_addressed_diagnostic_status',schema_version=1,stopped=False,reason='enabled',
            value_and_timestamp_bytes=288,samples=2,unavailable_capture_points=0,consumed_model_seconds=.01,
            maximum_bytes=maximum_bytes,maximum_model_seconds=.01,unavailable_fields=[],scientific_verdict=None)
        if enabled:(root/'recording-diagnostics.json').write_text(json.dumps(diagnostic_status))
        return dict(job_sha256=job['sha256'],execution='completed')

    def records(self,root,execution):
        execution['artifacts']=[dict(path=p.name,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
            for p in root.iterdir() if p.is_file()]

    def test_actual_wire_numeric_samples_bind_policy_and_status(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);execution=self.fixture(root);self.records(root,execution)
            checked=audit_recording_artifacts(root,execution)
            self.assertEqual(checked['status']['samples'],4)
            self.assertIn('recording-diagnostics.json',checked['auxiliary_paths'])
            self.assertIsNone(checked['scientific_verdict'])

    def test_validly_rehashed_wire_cannot_exceed_byte_or_model_time_budget(self):
        for options,reason in ((dict(maximum_bytes=200),'diagnostic_byte_budget_exceeded'),
                               (dict(timestamp=.02),'diagnostic_model_time_budget_exceeded')):
            with self.subTest(options=options),tempfile.TemporaryDirectory() as name:
                root=Path(name);execution=self.fixture(root,**options);self.records(root,execution)
                with self.assertRaisesRegex(ValueError,reason):audit_recording_artifacts(root,execution)

    def test_source_address_cannot_escape_or_silently_enable_disabled_diagnostics(self):
        for options in (dict(source='$.Other:state'),dict(enabled=False)):
            with self.subTest(options=options),tempfile.TemporaryDirectory() as name:
                root=Path(name);execution=self.fixture(root,**options);self.records(root,execution)
                with self.assertRaisesRegex(ValueError,'diagnostic_source_outside_policy'):audit_recording_artifacts(root,execution)

    def test_missing_status_and_rehashed_false_counter_do_not_receive_acceptance(self):
        for mutation in ('missing','samples','bytes','time'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as name:
                root=Path(name);execution=self.fixture(root);path=root/'recording-diagnostics.json'
                if mutation=='missing':path.unlink()
                else:
                    status=json.loads(path.read_bytes());status[dict(samples='samples',bytes='value_and_timestamp_bytes',time='consumed_model_seconds')[mutation]]=0
                    path.write_text(json.dumps(status))
                self.records(root,execution)
                with self.assertRaises(ValueError):audit_recording_artifacts(root,execution)
