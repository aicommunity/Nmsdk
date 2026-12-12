"""Streaming PostTune maxima preserve validation and first-plateau semantics."""
import math
import struct
import unittest
from ..posttune_transaction_evidence import _sample_peak


class RecordingPeaksTest(unittest.TestCase):
    def test_single_pass_peak_crosses_chunk_boundaries(self):
        def rows():
            for chunk in ((1., 4.), (4., 2.), (3.,)):
                for value in chunk:
                    yield dict(lt_potential=value, soma=[value]*17)
        self.assertEqual(_sample_peak(dict(samples=rows()), 'ltzone'), (4., 5))
        self.assertEqual(_sample_peak(dict(samples=rows()), 'soma_sum'), (68., 5))

    def test_equal_lt_values_retain_first_signed_zero(self):
        for first in (-0., 0.):
            peak, count = _sample_peak(dict(samples=iter([dict(lt_potential=first), dict(lt_potential=-first)])), 'ltzone')
            self.assertEqual(struct.pack('<d', peak), struct.pack('<d', first))
            self.assertEqual(count, 2)

    def test_empty_or_invalid_values_never_make_a_peak(self):
        for rows, metric in (([], 'ltzone'), ([dict(lt_potential=None)], 'ltzone'),
                             ([dict(lt_potential=math.inf)], 'ltzone'), ([dict(soma=[math.nan])], 'soma_sum')):
            with self.subTest(metric=metric, rows=rows), self.assertRaises(ValueError):
                _sample_peak(dict(samples=iter(rows)), metric)
