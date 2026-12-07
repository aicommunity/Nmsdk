"""Synthetic codec/adapter regressions, never evidence of native execution."""
import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from ..model_identity import canonical_model_sha256 as sha
from ..recording_observations import load_recorded_observation
from ..recognition_trial_evidence import _TrialModel, _audit_recognition_observation
from ..trace_io import TraceSessionWriter


class RecordedObservationTest(unittest.TestCase):
    def fixture(self, root):
        frames=[dict(time=i/2000, stimulus=1. if i<2 else 0., soma=[i*.1,i*.2],
                     lt_output=1. if i==1 else 0., stimulus_history=[0.] if i==0 else [0.,.0005],
                     spike_history=[] if i==0 else [.0005]) for i in range(3)]
        legacy=dict(kind='native_recognition_trial',schema_version=1,run_id='run',trial_id='trial',sample_id='target',
                    label='target',pattern_hash=sha([0.,.0005]),pattern_isi=[0.,.0005],reset_policy='reset_per_trial',
                    frequency_hz=2000.,begin=0.,end=.001,closed_at=.001,maximum_samples=4,model_before='a'*64,
                    model_after='a'*64,armed=True,complete=True,censored=False,valid=True,reason='window_closed',
                    stimulus_onset=0.,stimulus_times=[0.,.0005],spike_times=[.0005],relative_stimulus_times=[0.,.0005],
                    relative_spike_times=[.0005],spike_count=1,samples=frames,evaluation_verdict=None)
        path=root/'recording.nmrec'
        with path.open('xb') as output:
            writer=TraceSessionWriter(output, {'synthetic_codec_fixture':True})
            names=['stimulus','soma0','soma1','lt_output']
            stream=writer.register_stream([dict(name=n,units='raw',source='fixture') for n in names])
            reference=dict(kind='nmsdk_recorded_recognition_samples',schema_version=1,container=path.name,
                           stream=stream,trial=1,channels=2,offset=writer.writer.offset,
                           sequence=writer.writer.sequence,preceding_raw_bytes=writer.writer.raw_bytes)
            writer.begin_trial(stream, {'trial_id':'trial'})
            packet={k:v for k,v in legacy.items() if k!='samples'}
            packet.update(schema_version=3,source_observation_schema=1,sample_count=3,samples_ref=reference)
            for frame in frames:
                writer.append_event(stream,dict(kind='raw_event_histories',time=frame['time'],
                    stimulus_history=frame['stimulus_history'],spike_history=frame['spike_history']))
                writer.append_sample(stream,frame['time'],[frame['stimulus'],*frame['soma'],frame['lt_output']])
            writer.end_observation(stream,complete=True,valid=True,reason='window_closed',packet=packet)
            writer.end_run({'execution':'completed'})
        (root/'trial.json').write_text(json.dumps(packet),encoding='utf-8')
        execution=dict(artifacts=[dict(path=path.name,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())])
        execution['sha256']=sha(execution)
        (root/'execution.json').write_text(json.dumps(execution),encoding='utf-8')
        return legacy,packet

    def test_streamed_and_inline_observations_have_identical_audits_and_semantic_hash(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root); legacy,_=self.fixture(root)
            projected=load_recorded_observation(root/'trial.json')
            model=_TrialModel('a'*64,2,False,2000.,'LTZone',())
            self.assertEqual(_audit_recognition_observation(projected,model),_audit_recognition_observation(legacy,model))
            self.assertEqual(sha(projected),sha(legacy))
            self.assertEqual(list(projected['samples']),legacy['samples'])
            self.assertLessEqual(len(projected['samples'].cache),2)
            self.assertEqual(projected['samples'][-1],legacy['samples'][-1])
            self.assertEqual(copy.deepcopy(projected),legacy)
            with self.assertRaises(TypeError):projected['samples'].append({})

    def test_source_corruption_is_rejected_even_when_size_and_mtime_are_preserved(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root);self.fixture(root)
            view=load_recorded_observation(root/'trial.json')
            path=root/'recording.nmrec'; before=path.stat(); raw=bytearray(path.read_bytes())
            raw[view['samples'].reference['offset']+53]^=1
            path.write_bytes(raw);os.utime(path,ns=(before.st_atime_ns,before.st_mtime_ns))
            with self.assertRaises(ValueError):list(view['samples'])

    def test_packet_tampering_and_path_escape_fail_before_scoring(self):
        for field in ('reason','path'):
            with self.subTest(field=field),tempfile.TemporaryDirectory() as root:
                root=Path(root);_,packet=self.fixture(root)
                if field=='reason':packet['reason']='changed'
                else:packet['samples_ref']['container']='../recording.nmrec'
                (root/'trial.json').write_text(json.dumps(packet),encoding='utf-8')
                with self.assertRaises(ValueError):load_recorded_observation(root/'trial.json')
