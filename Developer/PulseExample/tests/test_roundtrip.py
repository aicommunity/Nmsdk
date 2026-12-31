"""Negative controls use only fixture copies and synthetic output rows."""

from pathlib import Path
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET

from roundtrip import inspect, read_signal


class Rejections(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name) / 'Example01'
        shutil.copytree(Path(__file__).resolve().parents[1] / 'Example01', self.root)

    def test_bad_width(self):
        for name in ('Model_00.xml', 'Parameters_00.xml'):
            path = self.root / name
            doc = ET.parse(path)
            doc.find('.//Stimulus/Parameters/PeriodTicks').text = '2'
            doc.write(path, encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'WidthTicks outside period'):
            inspect(self.root)

    def test_changed_parameter_in_only_one_file(self):
        path = self.root / 'Parameters_00.xml'
        doc = ET.parse(path)
        doc.find('.//Stimulus/Parameters/Amplitude').text = '0.5'
        doc.write(path, encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Parameters_00.xml'):
            inspect(self.root)

    def test_bad_port(self):
        path = self.root / 'Model_00.xml'
        doc = ET.parse(path)
        doc.find('.//Connector').set('Name', 'Input')
        doc.write(path, encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'connection'):
            inspect(self.root)

    def test_signal(self):
        log = self.root / 'StatisticLog'
        log.mkdir()
        target = log / 'Stimulus.Output.txt'
        correct = [f'{t} {t / 1000} {0.75 if (t - 2) % 8 < 3 else 0}' for t in range(24)]
        target.write_text('\n'.join(correct), encoding='ascii')
        self.assertEqual(len(read_signal(self.root)), 24)
        for label, rows in (
            ('truncated', correct[:-1]),
            ('extra pulse sample', [*correct[:5], '5 0.005 0.75', *correct[6:]]),
            ('wrong clock', ['0 0.001 0', *correct[1:]]),
            ('invalid output', [*correct[:3], '3 0.003 nan', *correct[4:]]),
            ('duplicate row', [correct[0], *correct[:-1]]),
        ):
            with self.subTest(case=label):
                target.write_text('\n'.join(rows), encoding='ascii')
                with self.assertRaises(ValueError):
                    read_signal(self.root)


if __name__ == '__main__':
    unittest.main()
