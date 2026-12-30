"""Negative controls for the headless Fig5 calculation check."""
import math
from pathlib import Path
import tempfile
import unittest

from smoke import check_project, check_signal, reference, runtime_logs, check_runtime


class Fig5Check(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.digest = reference(Path(__file__).resolve().parents[2])
        cls.lines = [f"{i} {row[0]} {row[2]} {row[3]} {row[4]}\n"
                     for i, row in enumerate(cls.rows)]

    def test_control(self):
        self.assertEqual(self.digest, "a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e")
        self.assertEqual(len(check_signal("CSNM", self.lines, self.rows)), 3200)

    def test_wrong_signal(self):
        with self.assertRaisesRegex(ValueError, "field"):
            check_signal("IaF", self.lines, self.rows)

    def test_end_of_tick_instead_of_start(self):
        wrong = self.lines.copy()
        wrong[0] = wrong[0].replace("0 0.0 ", "0 0.000125 ")
        with self.assertRaisesRegex(ValueError, "tick 0 field 1"):
            check_signal("CSNM", wrong, self.rows)

    def test_repeated_row(self):
        with self.assertRaisesRegex(ValueError, "tick 1 field 0"):
            check_signal("CSNM", [self.lines[0], *self.lines], self.rows)

    def test_missing_last_row(self):
        with self.assertRaisesRegex(ValueError, "3199 ticks"):
            check_signal("CSNM", self.lines[:-1], self.rows)

    def test_nonfinite(self):
        for value in (math.inf, math.nan):
            with self.assertRaisesRegex(ValueError, "invalid row"):
                check_signal("CSNM", [f"0 0 {value} 0 0"], self.rows)

    def test_runtime_logs(self):
        with tempfile.TemporaryDirectory() as work:
            runtime = Path(work)
            logs = runtime / "EventsLog"
            logs.mkdir()
            path = logs / "run.log"
            path.write_bytes(b"old waiting timed out\n")
            before = runtime_logs(runtime)
            check_runtime(runtime, before)
            with path.open("ab") as stream:
                stream.write(b"WAITING TIMED OUT")
            with self.assertRaisesRegex(ValueError, "internal timeout"):
                check_runtime(runtime, before)
            path.write_bytes(b"new waiting timed out")
            with self.assertRaisesRegex(ValueError, "internal timeout"):
                check_runtime(runtime, before)

    def test_saved_duplicate_trace(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            for name in ("before", "after"):
                folder = root / name
                folder.mkdir()
                (folder / "PGenerator.Output.txt").touch()
            with self.assertRaisesRegex(ValueError, "a single new"):
                check_project(root, root / "log", self.rows)


if __name__ == "__main__":
    unittest.main()
