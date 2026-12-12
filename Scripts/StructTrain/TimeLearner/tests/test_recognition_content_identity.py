"""Raw codec contracts; no scientific verdict or physical execution."""
import copy
import math
import unittest
from ..recognition_content_identity import recognition_content_id
from ..trace_io import TraceError


class RecognitionContentIdentityTest(unittest.TestCase):
    def fixture(self):
        return dict(schema_version=1,run_id='r',trial_id='t',sample_id='sample',label='target',pattern_hash='pattern',
            pattern_isi=[.125],maximum_samples=8,reset_policy='reset_per_trial',model_before='before',model_after='after',
            reason='fixture',begin=-0.,end=.5,closed_at=.5,frequency_hz=2.,armed=True,complete=True,valid=False,
            stimulus_times=[-0.],spike_times=[],samples=[dict(time=-0.,stimulus=-0.,lt_output=1.,soma=[-0.,math.inf],
                                                          stimulus_history=[-0.],spike_history=[])])

    def test_native_341_byte_golden_matches(self):
        self.assertEqual(recognition_content_id(self.fixture(),.5),
                         '42330fc92a19c9f159b9bbcdbedf6965d75c84aae4ce576ed7e200abd8b29b60')

    def test_container_reference_does_not_change_raw_identity(self):
        packet=self.fixture();expected=recognition_content_id(packet,.5);rows=packet.pop('samples')
        packet.update(schema_version=3,source_observation_schema=1,sample_count=1,samples_ref={'container':'first'})
        self.assertEqual(recognition_content_id(packet,.5,samples=iter(rows)),expected)
        packet['samples_ref']={'content_id':'second'}
        self.assertEqual(recognition_content_id(packet,.5,samples=iter(rows)),expected)

    def test_signed_zero_metadata_and_sample_bits_are_part_of_identity(self):
        original=self.fixture();expected=recognition_content_id(original,.5)
        for field in ('begin','stimulus_times','samples'):
            changed=copy.deepcopy(original)
            if field=='begin':changed['begin']=0.
            elif field=='stimulus_times':changed[field][0]=0.
            else:changed[field][0]['soma'][0]=0.
            self.assertNotEqual(recognition_content_id(changed,.5),expected)

    def test_short_extra_and_empty_streams_do_not_match_declared_count(self):
        packet=self.fixture();rows=packet.pop('samples');packet.update(schema_version=3,source_observation_schema=1,sample_count=1)
        for source in ([],rows+rows):
            with self.assertRaises(TraceError):recognition_content_id(packet,.5,samples=iter(source))
        packet['sample_count']=0
        with self.assertRaises(TraceError):recognition_content_id(packet,.5,samples=iter(rows))

    def test_unknown_reset_and_boolean_counters_are_rejected(self):
        for field,value in (('reset_policy','unknown'),('maximum_samples',True),('valid',1)):
            packet=self.fixture();packet[field]=value
            with self.assertRaises(TraceError):recognition_content_id(packet,.5)
