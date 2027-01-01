"""Small offline checks for the two Designer Watch tests."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'Scripts/StructuralTraining'))
try:
    import example_plots as plots
finally:
    sys.path.pop(0)


class ExamplePlots(unittest.TestCase):
    def setUp(self):
        self.axes = dict(xMin=0, xMax=0.2, yMin=-0.125, yMax=1.25)
        self.binding = plots.CABLE[0][0]
        self.line = dict(source=self.binding[0], property=self.binding[1], row=0, column=0)

    def read(self, samples):
        return plots.trace(self.axes, dict(self.line, samples=samples), self.binding, 8000, 3, 0)

    def test_duplicates_need_equal_time_and_value(self):
        a, b, c = (0, 0), (1/8000, 1), (2/8000, 1)
        self.assertEqual(self.read([a, b, b, c]), [0, 1, 1])
        self.assertEqual(self.read([a, a, b, c, c]), [0, 1, 1])
        for bad in ([a, b, (1/8000, 0), c], [a, b], [a, c], [a, b, a, c],
                    [a, b, (2/8000, float('nan'))], [a, b, (2/8000, 2)]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.read(bad)

    def test_saved_addresses_and_crop(self):
        samples = [(0, 0), (1/8000, 1.13), (2/8000, 0)]
        self.line['source'] = 'NTrial.LTZone'
        with self.assertRaisesRegex(ValueError, 'binding'):
            self.read(samples)
        self.line['source'] = self.binding[0]
        self.axes['yMax'] = 0.085
        with self.assertRaisesRegex(ValueError, 'clipped'):
            self.read(samples)

    def test_input_and_response(self):
        archive = plots.cable_archive()
        self.assertEqual(sum(archive['PGenerator.Output']), 16)
        for group, peak in zip(plots.CABLE, (854, 853)):
            left, right = [archive[name+'.'+prop] for name, prop, _ in group]
            self.assertEqual(left, right)
            self.assertEqual(left.index(max(left)), peak)
            self.assertAlmostEqual(max(left), 1.131650492179603, places=10)


if __name__ == '__main__':
    unittest.main()
