"""All 64 synthetic Cal combinations. No queue, Native or Test access."""
from itertools import product
import unittest

from audit_selection import CHANNELS, TOLERANCES, decide, job


class Selection(unittest.TestCase):
    def test_all_combinations(self):
        for bits in product([False, True], repeat=6):
            with self.subTest(bits=bits):
                data = {}
                for index, key in enumerate(product(CHANNELS,TOLERANCES)):
                    data[key] = dict(Cal_passed=bits[index], threshold=index+1. if bits[index] else None,
                                     threshold_status='confirmed' if bits[index] else 'nonseparable',
                                     selected_model_path=str(index), selected_model_sha256=str(index),
                                     selected_model_revision=str(index))
                choices, admitted = decide(data)
                expected = []
                for i, top in enumerate(CHANNELS):
                    f, f1, f5 = bits[3*i:3*i+3]
                    chosen = 'F1' if f1 else 'F5' if f5 else None
                    self.assertEqual(choices[i], dict(topology=top, variant=chosen))
                    if chosen:
                        expected.append(3*i+(1 if f1 else 2))
                        if f:
                            expected.append(3*i)
                self.assertLessEqual(len(admitted),4)
                self.assertEqual([a['model_sha256'] for a in admitted], list(map(str,expected)))
                for a, index in zip(admitted,expected):
                    top, variant = list(product(CHANNELS,TOLERANCES))[index]
                    self.assertEqual(a['job'],job('test',top,variant))
                    self.assertEqual(a['source_Cal_job'],job('cal',top,variant))
                    self.assertEqual(a['threshold'],index+1.)

    def test_missing_threshold(self):
        data = {key:dict(Cal_passed=True,threshold=None,threshold_status='confirmed')
                for key in product(CHANNELS,TOLERANCES)}
        with self.assertRaises(ValueError):
            decide(data)


if __name__=='__main__':
    unittest.main()
