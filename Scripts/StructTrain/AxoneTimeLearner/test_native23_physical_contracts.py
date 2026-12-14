"""Targeted actual414 regressions; serialized fixtures only, no old suites."""
import copy
import math
import struct
import unittest
from unittest.mock import patch

from Scripts.StructTrain.AxoneTimeLearner import native23_calibration_reading as cal
from Scripts.StructTrain.AxoneTimeLearner import native23_closed_composition as composition
from Scripts.StructTrain.AxoneTimeLearner import native23_own_feedback_case_reading as own
from Scripts.StructTrain.AxoneTimeLearner.joint_calibration_observation import audit_observation
from Scripts.StructTrain.AxoneTimeLearner.test_native23_calibration_reading import files, changed_case
from test_native23_own_feedback_case_reading import tree
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest


def with_somas(snapshot, count):
    value = copy.deepcopy(snapshot)
    root, = [node for node in value['model']['nodes'] if node['path'] == '$']
    root['parameters']['NumSomaMembraneParts'] = dict(
        binding=False, data=dict(type='signed_integer', value=str(count)))
    value['model']['nodes'].extend(dict(path='$.Soma'+str(i+1), parameters={}) for i in range(count))
    value['sha256'] = digest(value['model'])
    return value


def snapshot(model):
    return dict(valid=True, diagnostics=[], model=model, sha256=digest(model))


class Native23PhysicalContractTests(unittest.TestCase):
    def test_legacy_four_and_actual_two_channel_designs_are_explicit(self):
        self.assertEqual(cal.native_design(1)['soma_channels'], 4)
        self.assertEqual(cal.mutation_requests(0)[0]['soma_channels'], 4)
        self.assertEqual(cal.native_design(16, soma_channels=2)['soma_channels'], 2)
        self.assertTrue(all(row['soma_channels'] == 2 for row in cal.mutation_requests(0, soma_channels=2)))

    def test_unknown_boolean_or_fractional_soma_profiles_rejected(self):
        for channels in (1, 3, True, 2., '2'):
            with self.subTest(channels=channels), self.assertRaises(ValueError):
                cal.native_design(1, soma_channels=channels)

    def test_every_frame_requires_exactly_two_declared_channels(self):
        data = files(1)['joint-cal-Characterization_0.json'][0]
        for frame in data['samples']:
            frame['soma'] = [0., 0.]
        request = cal.mutation_requests(0, soma_channels=2)[0]
        result = audit_observation(data, request)
        self.assertEqual((result['samples'], result['soma_channels']), (601, 2))
        for count in (1, 3):
            changed = copy.deepcopy(data); changed['samples'][-1]['soma'] = [0.]*count
            with self.subTest(count=count), self.assertRaises(ValueError):
                audit_observation(changed, request)

    def test_count_is_bound_to_typed_parameter_and_all_physical_somas(self):
        before = with_somas(changed_case()[0]['threshold_edits'][0]['before'], 2)
        cal.audit_soma_count(before, 2)
        for action in ('parameter', 'binding', 'missing', 'extra'):
            value = copy.deepcopy(before)
            root = value['model']['nodes'][0]
            if action == 'parameter':root['parameters']['NumSomaMembraneParts']['data']['value'] = '3'
            elif action == 'binding':root['parameters']['NumSomaMembraneParts']['binding'] = True
            elif action == 'missing':value['model']['nodes'].pop()
            else:value['model']['nodes'].append(dict(path='$.Soma3', parameters={}))
            value['sha256'] = digest(value['model'])
            with self.subTest(action=action), self.assertRaises(ValueError):
                cal.audit_soma_count(value, 2)

    def test_threshold_edit_checks_two_soma_before_and_after_images(self):
        summary, windows = changed_case()
        edit = summary['threshold_edits'][0]
        edit['before'], edit['after'] = with_somas(edit['before'], 2), with_somas(edit['after'], 2)
        for window, image in zip(windows, [edit['before']]*2+[edit['after']]*4):
            window['receivers']['r1']['model_sha256'] = image['sha256']
        result = cal.audit_threshold_edits(summary, windows, soma_channels=2)
        self.assertEqual(result['physical_receiver_images_checked'], 2)
        with self.assertRaises(ValueError):
            cal.audit_threshold_edits(summary, windows, soma_channels=4)

    def test_changed_delay_uses_nextafter_and_preserves_input_map(self):
        ticks = {'r1': [4, 4]}; base = tree(ticks)
        initial = own.initial_delay_values(base, ticks); saved = dict(initial)
        changed = own.advance_native_delays(initial, 'r1', [17, 4], 1)
        path = own.delay_paths(1)['r1'][0]
        self.assertEqual(initial, saved)
        self.assertEqual(changed[path], math.nextafter(17/2000., math.inf))
        self.assertNotEqual(struct.pack('>d', changed[path]), struct.pack('>d', 17/2000.))
        self.assertEqual(own.delay_blueprint(base, ticks), base['model'])

    def test_same_tick_retains_bits_and_return_to_initial_tick_retains_history(self):
        ticks = {'r1': [4, 4]}; base = tree(ticks)
        initial = own.initial_delay_values(base, ticks)
        changed = own.advance_native_delays(initial, 'r1', [17, 4], 1)
        self.assertEqual(own.advance_native_delays(changed, 'r1', [17, 4], 1), changed)
        returned = own.advance_native_delays(changed, 'r1', [4, 4], 1)
        path = own.delay_paths(1)['r1'][0]
        self.assertEqual(returned[path], math.nextafter(4/2000., math.inf))
        self.assertNotEqual(returned[path], initial[path])
        self.assertEqual(own.advance_native_delays(returned, 'r1', [4, 4], 1), returned)

    def test_exact_native_tree_rejects_another_ulp_with_the_same_tick(self):
        initial_ticks = {'r1': [4, 4]}; base = tree(initial_ticks)
        values = own.advance_native_delays(own.initial_delay_values(base, initial_ticks), 'r1', [17, 4], 1)
        ticks = {'r1': [17, 4]}
        physical = snapshot(own.delay_blueprint(base, ticks, values))
        own.audit_tree(physical, base, ticks, values)
        path = own.delay_paths(1)['r1'][0]
        node, = [node for node in physical['model']['nodes'] if node['path'] == path]
        node['parameters']['DelayTime']['data']['value'] = struct.pack('>d', math.nextafter(values[path], math.inf)).hex()
        physical['sha256'] = digest(physical['model'])
        with self.assertRaises(ValueError):
            own.audit_tree(physical, base, ticks, values)

    def test_native_tree_keeps_unowned_model_fields_exact(self):
        ticks = {'r1': [4, 4]}; base = tree(ticks)
        values = own.initial_delay_values(base, ticks)
        physical = copy.deepcopy(base); physical['model']['unexpected'] = True
        physical['sha256'] = digest(physical['model'])
        with self.assertRaises(ValueError):
            own.audit_tree(physical, base, ticks, values)

    def test_compositor_passes_actual_profiles_only_when_explicitly_requested(self):
        calls = []
        def calibration(name, files, load, **options):
            calls.append(('cal', options)); return dict(complete=True)
        def feedback(name, files, load, csv, **options):
            calls.append(('own', options)); return dict(complete=True, all_control_expectations_met=True)
        junit = dict(rows={name:[dict(passed=True, finished=True)] for name in composition.EXPECTED},
                     parse_error=None, missing=[], unexpected=[], duplicates=[])
        with patch.object(composition, 'declaration'), patch.object(composition, 'audit_native_cal_case', calibration), \
             patch.object(composition, 'audit_case', feedback):
            composition.audit_cases({}, [], lambda name: None, lambda name: None, junit)
            self.assertTrue(all(not options for kind, options in calls))
            calls.clear()
            composition.audit_cases({}, [], lambda name: None, lambda name: None, junit, native_runtime_profile=True)
        self.assertEqual(sum(kind == 'cal' for kind, options in calls), 8)
        self.assertEqual(sum(kind == 'own' for kind, options in calls), 3)
        for kind, options in calls:
            self.assertEqual(options, dict(soma_channels=2, bind_soma_images=True) if kind == 'cal'
                             else dict(native_delay_rounding=True))


if __name__ == '__main__':
    unittest.main()
