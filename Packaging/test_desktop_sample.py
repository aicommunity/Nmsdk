"""Verify the documented small sample without running an application."""
from pathlib import Path
import re
import tempfile
import unittest

import check_desktop_sample as sample


class DesktopSample(unittest.TestCase):
    def test_exact_documented_selection(self):
        guide = Path(__file__).resolve().parents[1] / 'Docs/ResearchPortal/InstallationChecks.md'
        selected = re.findall(r'`(Configs/[^`]+/[Pp]roject.ini)`', guide.read_text(encoding='utf-8'))
        self.assertEqual(tuple('Bin/' + name for name in selected), sample.PROJECTS)
        self.assertEqual(len(set(sample.PROJECTS)), 7)

    def test_wrong_archive(self):
        with tempfile.TemporaryDirectory() as name:
            archive = Path(name)/'standalone'
            archive.write_bytes(b'old')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                sample.intake(archive, sample.digest(b'new'))

    def test_valid_console_diagnostics(self):
        body = b'  Errors: 0\r\n  Warnings: 1\r\nConfiguration is VALID\r\n'
        self.assertEqual(sample.parse(body)['warnings'], 1)
        for invalid in (body + body, body.replace(b'VALID', b'INVALID'),
                        body.replace(b'Errors: 0', b'Errors: 1'), b'Configuration is VALID'):
            with self.assertRaises(ValueError):
                sample.parse(invalid)
