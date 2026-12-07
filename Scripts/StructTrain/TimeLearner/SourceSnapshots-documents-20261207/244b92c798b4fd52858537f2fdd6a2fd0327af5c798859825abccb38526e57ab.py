"""Production window arithmetic; these data tests grant no native Train proof."""
from copy import deepcopy
import unittest

from ..candidate_window_contract import calculate_window, validate_policy, GRID_TAGS


def fixture(frequency=20000, peak=298):
    last=36000 if frequency==20000 else 3600
    row=dict(delay_frames_per_segment=0,base_left_guard_frames=0,base_right_guard_frames=0,
        length_guard_frames=0,synapse_count_guard_frames=0,resistance_change_guard_frames=0,
        capacitance_change_guard_frames=0,hard_first_frame=0,hard_last_frame=last,maximum_window_frames=last+1)
    policy=dict(schema_version=2,policy_id='declared-native-envelope-window-v2',seed_rule='immutable_reference_full_before',
        coordinate_mode='declared_native_frame_interval',proposals_per_logical_request=1,maximum_feature_terms=12,
        inputs=[deepcopy(row)for _ in range(4)])
    grid=dict(frequency_hz=frequency,source_origin='a'*64,source_pattern_binding='b'*64,source_profile_binding='c'*64,**GRID_TAGS)
    parameters=[dict(length=1,synapses=1,resistance=86000000)for _ in range(4)]
    seed=dict(input_index=0,first_frame=peak,last_frame=peak,frame_count=last+1,grid=grid,
        initial_parameters=parameters,initial_capacitance=None)
    candidate=dict(grid=deepcopy(grid),declared_maximum_samples=last+5,parameters=deepcopy(parameters),capacitance=None)
    return policy,seed,candidate


class DeclaredEnvelopeArithmetic(unittest.TestCase):
    def test_measured_reference_frames_need_not_scale_exactly(self):
        for frequency,peak in [(2000,27),(20000,298)]:
            p,s,c=fixture(frequency,peak);r=calculate_window(p,s,c)
            self.assertEqual((r['first_frame'],r['last_frame']),(0,p['inputs'][0]['hard_last_frame']))

    def test_window_is_declared_while_physical_edits_are_still_counted(self):
        p,s,c=fixture();c['parameters'][0].update(length=8,synapses=4,resistance=8000000)
        r=calculate_window(p,s,c)
        self.assertEqual((r['first_frame'],r['last_frame']),(0,36000))
        self.assertEqual((r['length_change'],r['synapse_count_change'],r['resistance_changes']),(7,3,1))

    def test_prediction_parameters_cannot_be_silently_ignored(self):
        p,s,c=fixture()
        for key in set(p['inputs'][0])-{'hard_first_frame','hard_last_frame','maximum_window_frames'}:
            changed=deepcopy(p);changed['inputs'][0][key]=1
            with self.assertRaisesRegex(ValueError,'declared_envelope_has_prediction_guards'):calculate_window(changed,s,c)

    def test_missing_seed_and_incomplete_or_overwide_window_are_rejected(self):
        p,s,c=fixture();s['first_frame']=0
        with self.assertRaisesRegex(ValueError,'invalid_reference_frame_seed'):calculate_window(p,s,c)
        s['first_frame']=298;c['declared_maximum_samples']=36000
        with self.assertRaisesRegex(ValueError,'invalid_declared_envelope'):calculate_window(p,s,c)
        c['declared_maximum_samples']=36005;p['inputs'][0]['maximum_window_frames']=36000
        with self.assertRaisesRegex(ValueError,'declared_envelope_exceeds_width'):calculate_window(p,s,c)

    def test_schema_and_coordinate_cannot_mix_strategies(self):
        p,s,c=fixture();p['schema_version']=1
        with self.assertRaisesRegex(ValueError,'unknown_policy_or_strategy'):validate_policy(p,4,36005)

    def test_original_twenty_khz_overshoot_remains_rejected_in_legacy(self):
        p,s,c=fixture();p.update(schema_version=1,policy_id='reference-anchored-candidate-window-v1',coordinate_mode='relative_native_frame_interval')
        p['inputs'][0].update(base_left_guard_frames=270,base_right_guard_frames=35730)
        with self.assertRaisesRegex(ValueError,'outside_declared_envelope'):calculate_window(p,s,c)


if __name__=='__main__':unittest.main()
