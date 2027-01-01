"""Verify the boundary between the shared payloads and Developer without installations."""
import unittest
from unittest.mock import patch

import component_payloads as stage
from layout import digest


class SharedPayloads(unittest.TestCase):
    def test_require_build_report_and_marker(self):
        blob = b'NMSDK.DISTRIBUTION.v1|NeuroModelerPortal|modular|0.0.0.21|' + b'c' * 64 + b'|\0'
        report = dict(snapshot='c' * 64, version='0.0.0.21', images={
            'modular/NeuroModelerPortal': dict(bytes=len(blob), sha256=digest(blob))})
        stage.stamp(blob, 'NeuroModelerPortal', 'modular', report)
        with self.assertRaisesRegex(ValueError, 'Wrong executable'):
            stage.stamp(blob + b'!', 'NeuroModelerPortal', 'modular', report)
        with self.assertRaisesRegex(ValueError, 'identity mismatch'):
            stage.stamp(blob, 'NeuroModelerPortal', 'modular', dict(report, snapshot='a' * 64))

    def test_no_implicit_developer_reuse(self):
        original = {key: dict(part=key, size=1, sha256=digest(b'x'), executable=False)
                    for key in (*stage.PARTS, 'developer')}
        fresh = {key: b'new' for key in stage.PARTS}
        with patch.object(stage, 'check_examples') as check:
            output = stage.catalog(fresh, original)
            check.assert_called_once_with(output)
        self.assertEqual(len(output), 11)
        self.assertNotIn('developer', output)
        self.assertEqual(output['console']['sha256'], digest(b'new'))
        with self.assertRaisesRegex(ValueError, 'component inventory'):
            stage.catalog(dict(fresh, developer=b'x'), original)
        del fresh['services']
        with self.assertRaisesRegex(ValueError, 'component inventory'):
            stage.catalog(fresh, original)
