"""Controls for the historical-order comparison and the exercise explanations."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

import iris_measure as measurement
import iris_order as order
import iris_protocol as iris


class Order(unittest.TestCase):
    def setUp(self):
        self.runs = iris.read_json(order.RUNS, "controls")
        self.archive = iris.read_json(iris.ARCHIVE, "archive")["authorRecords"]

    def test_control(self):
        result = order.verify()
        self.assertFalse(result["newRun"])
        self.assertEqual(result["errors"][-1], 43)
        self.assertEqual(result["changes"][-2:], [[14, 62, 0, 1], [14, 96, 1, 0]])
        self.assertEqual((result["equalStructure"], result["equalResponses"]), (140, 2095))

    def test_not_just_totals(self):
        row = self.runs["order150"]["sequence"]["stages"][-1]
        row["bits"] = self.archive[-1]["bits"]
        with self.assertRaisesRegex(ValueError, "individual responses"):
            order.control_rows(self.runs, self.archive)

    def test_distinguish_profile_and_trace(self):
        with self.assertRaisesRegex(ValueError, "mode 1"):
            order.check_profile(iris.PROFILE)
        for key in ("order150", "all150"):
            runs = deepcopy(self.runs)
            runs[key]["sequence"]["stages"][7]["graph"][8] += 1
            with self.assertRaisesRegex(ValueError, "structure"):
                order.control_rows(runs, self.archive)

    def test_real_format_without_solver(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for k in iris.FILES:
                (folder/k).write_bytes((order.ORDER/k).read_bytes())
            controls = self.runs["order150"]["sequence"]["stages"]
            for name, row in zip(measurement.NAMES, controls):
                counts = "\t".join(map(str, row["graph"]))+"\t"
                text = "\n".join([measurement.HEADER, counts, measurement.RESPONSES, *row["bits"], ""])
                (folder/name).write_bytes(text.encode())
            result = order.verify(folder)
            self.assertEqual(len(result["outputs"]), 14)
            self.assertTrue(result["outputsVerified"])
            self.assertFalse(result["newRun"])
            file = folder / "output_data14.txt"
            data = file.read_bytes().splitlines()
            data[3+61], data[3+95] = data[3+95], data[3+61]
            file.write_bytes(b"\n".join(data)+b"\n")
            with self.assertRaisesRegex(ValueError, "stage 14"):
                order.verify(folder)

    def test_error_turnover(self):
        def changed(before, after):
            fixed, new = [], []
            for n, (a, b) in enumerate(zip(self.archive[before-1]["bits"], self.archive[after-1]["bits"]), 1):
                if a != b:
                    (fixed if int(b) == int(51 <= n <= 100) else new).append(n)
            return fixed, new
        self.assertEqual(changed(4, 5), ([54, 94, 134], [57, 73, 78]))
        fixed, new = changed(6, 14)
        self.assertEqual((len(fixed), len(new)), (5, 40))
        self.assertEqual(sum(51 <= i <= 100 for i in fixed), 2)
        self.assertEqual(sum(51 <= i <= 100 for i in new), 12)


if __name__ == "__main__":
    unittest.main()
