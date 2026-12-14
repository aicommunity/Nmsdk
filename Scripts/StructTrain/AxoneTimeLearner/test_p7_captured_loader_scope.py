"""Six new checks against all eleven closed retained466 manifests/captures."""
from copy import deepcopy
from pathlib import PureWindowsPath
import unittest

import p7_captured_loader_scope as loader

ACTUAL = None


class CapturedLoader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if ACTUAL is None:raise RuntimeError('real_closed466_context_required')
        cls.x = ACTUAL
        cls.scope = loader.CapturedLoaderScope(ACTUAL['context'], ACTUAL['controls'])
        cls.bridge = loader.clone_bridge(ACTUAL['bridge'], cls.scope)

    def test_all_eleven_actual_manifests_bind_without_relabelling_their_loader(self):
        result = self.bridge.all_controls(self.x['context'], self.x['controls'])
        self.assertEqual(result['actual_control_manifests_read'], 11)
        self.assertTrue(result['complete'])
        self.assertFalse(self.scope.summary()['runtime_environment_equivalence_claimed'])
        for case, row in self.x['controls'].items():
            with self.subTest(case=case):
                result = self.bridge.gate_binding(self.x['context'], row['manifest'], row['inventory'])
                self.assertIsNone(result['loader_environment']['QT_QPA_PLATFORM'])
                self.assertFalse(result['loader_environment_identity_claimed'])

    def test_unknown_directory_context_or_environment_cannot_use_the_new_route(self):
        row = self.x['controls']['serial_0'];manifest = row['manifest']
        directory = str(PureWindowsPath(manifest['executable']['path']).parent)
        environment = manifest['loader_environment']
        for context, path, candidate in (
                (dict(self.x['context'], execution_root='0'*40), directory, environment),
                (self.x['context'], directory.replace('-s0-01', '-p10-01'), environment),
                (self.x['context'], directory.replace('42780600b185', '000000000000'), environment),
                (self.x['context'], directory, dict(environment, PATH=environment['PATH']+';unexpected')),
                (self.x['context'], directory, dict(environment, QT_PLUGIN_PATH=r'C:\unexpected')),
                (self.x['context'], directory, dict(environment, QT_QPA_PLATFORM='None'))):
            with self.subTest(path=path, candidate_Qt=candidate['QT_QPA_PLATFORM']):
                with self.assertRaises(ValueError):
                    self.bridge.prospective_gate(context, path, loader_environment=candidate)

    def test_expected_manifests_keep_every_field_and_the_same_fingerprints(self):
        for case, row in self.x['controls'].items():
            with self.subTest(case=case):
                manifest = deepcopy(row['manifest'])
                manifest['resolved_libraries'].sort(key=lambda r:PureWindowsPath(r['path']))
                expected = self.bridge.prospective_gate(self.x['context'],
                    str(PureWindowsPath(manifest['executable']['path']).parent),
                    loader_environment=manifest['loader_environment'])
                self.assertEqual(expected, manifest)
                self.assertIsNone(manifest['loader_environment']['QT_QPA_PLATFORM'])

    def test_capture_validation_still_rejects_changed_declared_files(self):
        row = self.x['controls']['serial_0']
        for kind in ('boundary', 'loaded'):
            changed = deepcopy(row[kind])
            executable = row['manifest']['executable']['path']
            selected = next(r for r in changed if r['path'] == executable)
            selected['sha256'] = '0'*64
            kwargs = {key:changed if key == kind else row[key] for key in ('boundary', 'loaded')}
            with self.subTest(kind=kind):
                with self.assertRaisesRegex(ValueError, 'loaded_declared_content_changed'):
                    self.bridge.captured_files(self.x['context'], row['manifest'], row['inventory'], **kwargs)

    def test_complete_original_postflight_body_and_dynamic_preflight_are_retained(self):
        original = self.x['guard'];projected = loader.clone_guard(original, self.bridge)
        self.assertIs(projected.postflight.__code__, original.postflight.__code__)
        self.assertIs(projected.postflight.__globals__['bridge'], self.bridge)
        seen = []
        projected.preflight = lambda *args, **kwargs:seen.append((args, kwargs))
        projected.postflight.__globals__['preflight']('scope-test', closed=True)
        self.assertEqual(seen, [(('scope-test',), dict(closed=True))])

    def test_original_offscreen_loader_is_unchanged_and_retained_null_is_not_generalized(self):
        original = self.x['bridge']
        environment = self.x['controls']['serial_0']['manifest']['loader_environment']
        self.assertIs(self.bridge.loader, original.loader)
        with self.assertRaisesRegex(ValueError, 'explicit_loader_environment'):original.loader(environment)
        offscreen = dict(environment, QT_QPA_PLATFORM='offscreen')
        self.assertEqual(original.loader(offscreen), offscreen)
        controls = deepcopy(self.x['controls'])
        controls['parallel_9']['manifest']['loader_environment']['QT_QPA_PLATFORM'] = 'offscreen'
        with self.assertRaisesRegex(ValueError, 'recorded_null_qt_profile'):
            loader.CapturedLoaderScope(self.x['context'], controls)


if __name__ == '__main__':raise SystemExit('Use the bounded server15 reader')
