"""Explicit schedule admission/projection fixtures, not scientific captures."""
import copy
import unittest
from p8_interleaved_training_reading import InterleavedManagedPhysicalStream,schedule_window
from p8_scientific_parent_reading import ManagedTrainStream,PhysicalTrainStream


def inputs(schedule='safe_step_round_robin',method='managed'):
    ids=['R0','R1']
    return dict(schedule=schedule,training_binding=dict(method=method,
        receiver_targets=[dict(receiver_id=rid) for rid in ids],
        physical_and_algorithm_parameters=dict(initial_delay_ticks=[20,20,20,20]))),dict(recipients=[dict(receiver_id=rid) for rid in ids])


class InterleavedPhysicalProfileTests(unittest.TestCase):
    def test_explicit_interleaved_profile_is_required(self):
        c,i=inputs()
        with self.assertRaises(ValueError):ManagedTrainStream(c,i,'.')
        stream=InterleavedManagedPhysicalStream(c,i,'.')
        self.assertEqual(stream.schedule_profile,'current_interleaved_managed_v1')
        self.assertEqual(stream.global_captures,[])

    def test_sequential_source_cannot_be_relabelled(self):
        c,i=inputs('complete_sessions')
        ManagedTrainStream(c,i,'.')
        with self.assertRaises(ValueError):InterleavedManagedPhysicalStream(c,i,'.')

    def test_local_method_not_admitted_by_managed_profile(self):
        c,i=inputs(method='teacher_plastic')
        with self.assertRaises(ValueError):InterleavedManagedPhysicalStream(c,i,'.')

    def test_unknown_profile_refused(self):
        c,i=inputs()
        with self.assertRaises(ValueError):PhysicalTrainStream(c,i,'.',schedule_profile='unchecked')

    def test_projection_preserves_primary_identity_and_negative_flags(self):
        value=dict(receiver_id='R1',purpose='MeasuringInput',input_index=1,capture_complete=True,packet_preserved=False,
            evidence=dict(observation=dict(valid=False,specification=dict(run_id='r',trial_id='t'))),
            tree_model_identity=dict(large_primary_image='kept_in_stream_not_projection'))
        original=copy.deepcopy(value);projection=schedule_window(value)
        self.assertEqual(value,original)
        self.assertEqual(projection['evidence']['observation'],dict(valid=False,specification=dict(run_id='r',trial_id='t')))
        self.assertFalse(projection['packet_preserved'])
        self.assertNotIn('tree_model_identity',projection)


if __name__=='__main__':unittest.main()