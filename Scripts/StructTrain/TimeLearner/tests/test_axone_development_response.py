import unittest

from ..axone_development_response import ARCHIVE_SHA256, predict


class DevelopmentResponseTest(unittest.TestCase):
    def test_return_timing_and_history(self):
        normal = predict((20, 100, 270, 520), archive_sha256=ARCHIVE_SHA256)
        shortened = predict((20, 85, 270, 520), archive_sha256=ARCHIVE_SHA256)
        self.assertEqual(normal.terminals[3], (128, 152, 231, 253, 382, 406, 628, 652))
        self.assertEqual(shortened.terminals[3], (128, 152, 224, 252, 380, 403, 628, 652))
        for prediction, tick, value in ((normal, 653, .057772476),
                                        (shortened, 651, .056415968090495594)):
            for edges, delta in zip(prediction.terminals, (500, 397, 246, 0)):
                self.assertEqual(edges, tuple(t + delta for t in prediction.terminals[3]))
            self.assertEqual(len(prediction.somas), 4)
            self.assertEqual(len(prediction.mean), 30001)
            self.assertEqual(prediction.mean.index(max(prediction.mean)), tick)
            self.assertAlmostEqual(prediction.mean[tick], value, places=8)

    def test_reject_foreign_profile(self):
        with self.assertRaisesRegex(ValueError, "profile"):
            predict((20, 100, 270, 520), archive_sha256="0" * 64)

    def test_reject_malformed_packet(self):
        for row in (None, (), (20, 100, 270), (20, 100, 270, 520, 600),
                    (20., 100, 270, 520), (20, True, 270, 520),
                    (19, 100, 270, 520), (20, 100, 270, 521),
                    (20, 59, 270, 520), (20, 270, 100, 520)):
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, "ticks"):
                predict(row, archive_sha256=ARCHIVE_SHA256)
