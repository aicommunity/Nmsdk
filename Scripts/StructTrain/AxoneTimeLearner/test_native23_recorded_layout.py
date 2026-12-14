"""Targeted regressions for actual413 findings; no old suite or model replay."""
import copy
import unittest
from unittest.mock import patch

from Scripts.StructTrain.AxoneTimeLearner import native23_recorded_layout as layout
from Scripts.StructTrain.AxoneTimeLearner.scoped_native_process_reading import audit_process_binding
from test_scoped_native_process_reading import fixture


class RecordedNative23Tests(unittest.TestCase):
    def test_backend_float_wall_preserves_failed_process_accounting(self):
        data = fixture()
        data['request']['maximum_wall_seconds'] = 28800.0
        data['process'].update(execution='process_error', returncode=1)
        result = audit_process_binding(**data)
        self.assertEqual(result['returncode'], 1)
        self.assertFalse(result['native_executed_by_reader'])

    def test_nonfinite_boolean_string_or_different_wall_rejected(self):
        for value in (float('nan'), float('inf'), True, '28800', 28800.5):
            data = fixture(); data['request']['maximum_wall_seconds'] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                audit_process_binding(**data)

    def test_memory_and_process_limits_still_require_integers(self):
        for name in ('memory_bytes', 'maximum_processes'):
            data = fixture(); data['request'][name] = float(data['request'][name])
            with self.subTest(name=name), self.assertRaises(ValueError):
                audit_process_binding(**data)

    def test_every_physical_declared_case_maps_to_its_junit_suite(self):
        names = ['AxoneNativeProbe/'+full.split('.')[1]+'/probe.json'
                 for full in layout.EXPECTED if full.split('.')[0] in layout.SUITES[1:]]
        mapping = layout.recorded_names(names)
        self.assertEqual(set(mapping.values()), set(names))
        self.assertEqual(len(mapping), 11)
        self.assertIn(layout.SUITES[2]+'/TwoActiveReceiversKeepTheirOwnMeasuredFeedbackAndUpdates/probe.json', mapping)

    def test_unknown_suite_projection_or_extra_path_rejected(self):
        physical = 'TwoRecipientsShareOneActualWindow'
        for name in ('Other/'+physical+'/x.json', 'AxoneNativeProbe/Unknown/x.json',
                     'AxoneNativeProbe/RejectsUndeclaredTestRow/x.json',
                     'AxoneNativeProbe/'+physical+'/extra/x.json'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                layout.recorded_names([name])

    def test_duplicate_and_unsafe_members_rejected(self):
        name = 'AxoneNativeProbe/TwoRecipientsShareOneActualWindow/x.json'
        for names in ([name, name], [name.replace('/x.json', '/../x.json')],
                      [name.replace('/', '\\')], ['/AxoneNativeProbe/a/x.json']):
            with self.subTest(names=names), self.assertRaises(ValueError):
                layout.recorded_names(names)

    def test_callbacks_use_original_paths_and_preserve_negative_result(self):
        actual = 'AxoneNativeProbe/TwoRecipientsShareOneActualWindow/x.json'
        expected = layout.SUITES[1]+'/TwoRecipientsShareOneActualWindow/x.json'
        seen = []
        def reader(policy, names, load_json, load_csv, junit):
            self.assertEqual(names, [expected])
            self.assertEqual(load_json(expected), {'negative': True})
            self.assertEqual(load_csv(expected), [[0.]])
            return dict(complete=True, physical_reading_complete=False)
        with patch.object(layout, 'declaration'), patch.object(layout, 'audit_cases', reader):
            result = layout.audit_recorded_cases({}, [actual],
                lambda name: (seen.append(name) or {'negative': True}),
                lambda name: (seen.append(name) or [[0.]]), {})
        self.assertEqual(seen, [actual, actual])
        self.assertFalse(result['physical_reading_complete'])
        self.assertEqual(result['recorded_directory_layout']['mapping'], {expected: actual})


if __name__ == '__main__':
    unittest.main()
