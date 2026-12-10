"""Numeric/serialization tests only; analytic fixtures are not Native results.

Codec checks additionally use the immutable real495 train0. No scientific
parent, post-Cal export or model execution is fabricated by these tests.
"""
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import unittest
import zlib

import p8_scientific_artifact_reading as artifacts
import p8_streaming_calibration_reading as streaming
from Scripts.StructTrain.AxoneTimeLearner.test_joint_calibration_observation import fixture
from Scripts.StructTrain.AxoneTimeLearner.native_threshold_proposal_reading import derive_proposal
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest


def analytic(target=.8,foil=.2,early=.1):
    base,q=fixture();values=[];requests=[]
    for i in range(17):
        value=copy.deepcopy(base);request=copy.deepcopy(q);label='target' if i==0 else 'foil'
        isi=[.002,.004] if i==0 else [.001,.005];ticks=[2,6] if i==0 else [1,6]
        stimuli=[value['begin']+tick/1000 for tick in ticks];sample='analytic_target' if i==0 else 'analytic_foil'+str(i)
        value.update(trial_id='window'+str(i),sample_id=sample,label=label,pattern_isi=isi,pattern_hash=digest(isi),
            stimulus_times=stimuli,stimulus_onset=stimuli[0],relative_stimulus_times=[v-stimuli[0] for v in stimuli],
            spike_times=[],relative_spike_times=[],spike_count=0)
        request.update(trial_id=value['trial_id'],sample_id=sample,label=label,pattern_isi=isi,source_ticks=ticks)
        for tick,frame in enumerate(value['samples']):
            frame.update(stimulus=1 if tick in ticks else 0,lt_output=0,spike_history=[],
                stimulus_history=[t for k,t in zip(ticks,stimuli) if tick>=k],
                lt_potential=(target if tick>=6 else early) if i==0 else foil)
        values.append(value);requests.append(request)
    return values,requests


class ScientificParentReadingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        context=json.loads(Path(os.environ['AXONE_P8_PARENT_READING_CONTEXT']).read_bytes())
        cls.root=Path(context['actual_window_root']);cls.record=context['actual_train0_record']

    def compare_proposal(self,*,target=.8,foil=.2,early=.1,minimum=1e-9,maximum=1.):
        values,requests=analytic(target,foil,early);target_hash=digest(requests[0]['pattern_isi'])
        expected=derive_proposal(values,requests,training_pattern_hash=target_hash,minimum_threshold=minimum,maximum_threshold=maximum)
        features=[streaming.feature(o,q) for o,q in zip(values,requests)]
        actual=streaming.proposal(features[::-1],target_hash,minimum,maximum)
        self.assertEqual(actual,expected);return actual

    def test_numeric_proposal_matches_independent_existing_verifier(self):
        self.assertEqual(self.compare_proposal()['threshold'],.5)

    def test_no_gap_remains_negative(self):
        value=self.compare_proposal(target=.4,foil=.6);self.assertEqual((value['status'],value['threshold']),('no_measured_gap',None))

    def test_early_target_potential_blocks_calibration(self):
        self.assertEqual(self.compare_proposal(early=.9)['status'],'no_measured_gap')

    def test_adjacent_binary64_has_no_interior_threshold(self):
        self.assertEqual(self.compare_proposal(target=math.nextafter(.5,math.inf),foil=.5)['status'],'no_representable_threshold')

    def test_single_point_declared_domain_can_be_feasible(self):
        self.assertEqual(self.compare_proposal(minimum=.5,maximum=.5)['threshold'],.5)

    def test_characterization_context_change_is_rejected(self):
        values,requests=analytic();features=[streaming.feature(o,q) for o,q in zip(values,requests)]
        features[1]['revision']='b'*64
        with self.assertRaises(ValueError):streaming.proposal(features,digest(requests[0]['pattern_isi']),1e-9,1.)

    def test_missing_one_foil_is_rejected(self):
        values,requests=analytic();features=[streaming.feature(o,q) for o,q in zip(values,requests)]
        with self.assertRaises(ValueError):streaming.proposal(features[:-1],digest(requests[0]['pattern_isi']),1e-9,1.)

    def test_altered_native_frame_clock_is_rejected(self):
        values,requests=analytic();values[0]['samples'][5]['time']+=.001
        with self.assertRaises(ValueError):streaming.feature(values[0],requests[0])

    def test_codec_reads_actual_closed_train0(self):
        raw=(self.root/self.record['path']).read_bytes();expected=json.loads(zlib.decompress(raw[4:]))
        self.assertEqual(artifacts.json_record(self.root,self.record),expected)
        self.assertTrue(expected['capture_complete'])

    def test_codec_rejects_bad_stored_hash(self):
        value=copy.deepcopy(self.record);value['stored_sha256']='0'*64
        with self.assertRaises(ValueError):artifacts.json_record(self.root,value)

    def test_codec_rejects_bad_uncompressed_hash(self):
        value=copy.deepcopy(self.record);value['raw_sha256']='0'*64
        with self.assertRaises(ValueError):artifacts.json_record(self.root,value)

    def test_codec_rejects_foreign_path_and_encoding(self):
        value=copy.deepcopy(self.record);value['path']='../foreign.json.zlib'
        with self.assertRaises(ValueError):artifacts.json_record(self.root,value)
        value=copy.deepcopy(self.record);value['encoding']='unknown'
        with self.assertRaises(ValueError):artifacts.json_record(self.root,value)

    def test_codec_rejects_duplicate_and_nonfinite_serialization(self):
        # Explicit JSON transport fault fixtures, not a physical observation.
        folder=Path(os.environ['AXONE_P8_PARENT_READING_TEMP'])/'serialization-faults';folder.mkdir(exist_ok=False)
        for n,raw in enumerate((b'{"x":1,"x":2}',b'{"x":NaN}')):
            path=folder/('transport'+str(n)+'.json')
            with path.open('xb') as stream:stream.write(raw)
            signature=hashlib.sha256(raw).hexdigest()
            value=dict(path=path.name,stored_bytes=len(raw),stored_sha256=signature,raw_bytes=len(raw),raw_sha256=signature,encoding='identity')
            with self.assertRaises(ValueError):artifacts.json_record(folder,value)

    def test_serialization_fixture_is_not_a_postcal_parent(self):
        class FixtureStudy:
            summary=dict(kind='unit_test_serialization_fixture',schema_version=1)
        with self.assertRaises(ValueError):artifacts.postcal_export(FixtureStudy(),{})
