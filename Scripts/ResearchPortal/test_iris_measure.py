"""Fault controls for the independent reader, using synthetic exports of the checked reference."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

import iris_measure as measurement
import iris_protocol as iris


def write(path, obj):
    path.write_text(json.dumps(obj), encoding="utf-8")


class IrisMeasurement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = iris.verify(iris.PROFILE, iris.CATALOG, iris.ARCHIVE, iris.CONTROL)
        cls.archive = json.loads(iris.ARCHIVE.read_bytes())["authorRecords"]
        cls.saved = json.loads(iris.CONTROL.read_bytes())

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def console(self, ending="\n"):
        project = self.root / "Iris2022"
        project.mkdir()
        for name in iris.FILES:
            (project / name).write_bytes((iris.PROFILE/name).read_bytes())
        for name, row in zip(measurement.NAMES, self.archive):
            dims = "\t".join(map(str, row["D"]+row["S"]))+"\t"
            text = ending.join([measurement.HEADER, dims, measurement.RESPONSES, *row["bits"], ""])
            (project / name).write_bytes(text.encode("utf-8"))
        return project

    def gui(self):
        points = [dict(name="primary", stage=0, state="paused", checks=0, history=1, primaryIterations=1),
                  dict(name="first-answer", stage=0, state="paused", checks=1, history=27, primaryIterations=22,
                       firstBit=0)]
        observations = []
        for n, step in enumerate(self.saved["stages"], 1):
            bits = list(map(int, step["bits"]))
            values = dict(errors=step["fp"]+step["fn"], fp=step["fp"], fn=step["fn"])
            observations.append(dict(epoch=n, D=step["D"], S=step["S"], bits=bits,
                                     **{"51": bits[50], "61": bits[60]}, **values))
            points.append(dict(name=f"stage{n:02}", stage=n, state="paused" if n < 14 else "complete",
                               checks=150*n, history=22+5*n, primaryIterations=22,
                               response51=bits[50], response61=bits[60], **values))
        points[-1].update(modelSeconds=1460.975, trainingSeconds=61.318)
        detail = dict(checkpoints=points, version=1, profile="Iris2022", compatibility=2,
                      protocol=4, runId="20261231-000000-001")
        write(self.root/"progress.json", detail)
        write(self.root/"observed.json", observations)
        write(self.root/"training.json", self.saved["training"])
        return detail, observations

    def test_equal_records_from_different_formats(self):
        self.gui()
        cli = measurement.console(self.console("\r\n"), self.reference)
        gui = measurement.gui(self.root, self.reference)
        self.assertEqual(cli["recordsSha256"], gui["recordsSha256"])
        self.assertEqual(gui["pauses"], 15)
        self.assertEqual(gui["trainingSteps"], 92)

    def test_incomplete_or_corrupt_output(self):
        folder = self.console()
        file = folder / measurement.NAMES[1]
        data = file.read_bytes()
        for replacement in (data[:-1], data[:-2], data+b"1\n", data[:-2]+b"2\n",
                            data.replace(b"\t", b" ", 1), data[1:], data.replace(b"\n", b"\n\n", 1)):
            file.write_bytes(replacement)
            with self.assertRaises(ValueError):
                measurement.console(folder, self.reference)
        file.write_bytes(data)
        (folder/"output_data15.txt").write_bytes(data)
        with self.assertRaisesRegex(ValueError, "unexpected output"):
            measurement.console(folder, self.reference)

    def test_swap_same_class_retains_total(self):
        rows = deepcopy(self.archive)
        bits = list(rows[3]["bits"])
        a, b = bits.index("1", 50, 100), bits.index("0", 50, 100)
        bits[a], bits[b] = bits[b], bits[a]
        rows[3]["bits"] = "".join(bits)
        with self.assertRaisesRegex(ValueError, f"stage 4: bits {min(a,b)+1} "):
            measurement.compare(rows, self.reference)

    def test_single_dendrite_or_synapse(self):
        for key in ("D", "S"):
            rows = deepcopy(self.archive)
            rows[6][key][4] += 1
            with self.assertRaisesRegex(ValueError, f"stage 7: {key} 5 "):
                measurement.compare(rows, self.reference)

    def test_pauses_and_clock(self):
        detail, _ = self.gui()
        for idx, key, new in ((0, "primaryIterations", 22), (1, "firstBit", 1), (6, "state", "running"),
                              (10, "response51", 1), (15, "modelSeconds", 1462), (15, "checks", 2099)):
            data = deepcopy(detail)
            data["checkpoints"][idx][key] = new
            write(self.root/"progress.json", data)
            with self.assertRaises(ValueError):
                measurement.gui(self.root, self.reference)

    def test_history_interior_and_invalid_bits(self):
        _, observations = self.gui()
        observations[1]["bits"][0] = False
        write(self.root/"observed.json", observations)
        with self.assertRaisesRegex(ValueError, "invalid response"):
            measurement.gui(self.root, self.reference)
        self.gui()
        rows = deepcopy(self.saved["training"])
        rows[31]["S"][2] += 1
        write(self.root/"training.json", rows)
        with self.assertRaisesRegex(ValueError, "GUI step 32"):
            measurement.gui(self.root, self.reference)

    def dispatched(self):
        self.root /= "11111111-1111-4111-8111-111111111111"
        self.root.mkdir()
        project = self.console()
        base = measurement.console(project, self.reference)
        job = dict(command=dict(action="irisStart", command=self.root.name, queue="a"*64, after=""),
                   createdMs="1798859772613", version=1, seconds=1462,
                   actor="browser", profileSha256=iris.PROFILE_SHA, inputs=base["inputs"], engineSha256="b"*64)
        return job, base

    def save_dispatch(self, job, base):
        write(self.root/"request.json", job)
        sha = iris.digest((self.root/"request.json").read_bytes())
        write(self.root/"started.json", dict(requestSha256=sha))
        receipt = dict(version=1, id=self.root.name, state="completed", partial=0, files=base["outputs"],
                       stages=self.archive, requestSha256=sha)
        write(self.root/"receipt.json", receipt)
        return receipt

    def test_incomplete_dispatch_metadata_with_matching_digests(self):
        job, base = self.dispatched()
        previous = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        job["command"]["after"] = previous
        self.save_dispatch(job, base)
        self.assertEqual(measurement.dispatcher(self.root, self.reference)["runId"], self.root.name)
        for key, value in (("after", None), ("after", self.root.name), ("after", previous.upper()),
                           ("after", "00000000-0000-0000-0000-000000000000"), ("queue", 2),
                           ("createdMs", None), ("createdMs", "0"), ("createdMs", str(2**63)),
                           ("extra", True), ("engineSha256", False)):
            with self.subTest(key=key, value=value):
                changed = deepcopy(job)
                target = changed["command"] if key in ("after", "queue") else changed
                if value is None:
                    del target[key]
                else:
                    target[key] = value
                self.save_dispatch(changed, base)
                with self.assertRaises(ValueError):
                    measurement.dispatcher(self.root, self.reference)

    def test_detached_request_and_receipt(self):
        job, base = self.dispatched()
        receipt = self.save_dispatch(job, base)
        self.assertEqual(measurement.dispatcher(self.root, self.reference)["actor"], "browser")
        write(self.root/"started.json", dict(requestSha256=receipt["requestSha256"], extra=True))
        with self.assertRaisesRegex(ValueError, "start"):
            measurement.dispatcher(self.root, self.reference)
        self.save_dispatch(job, base)
        for mutation in (dict(id="different"), dict(requestSha256="c"*64), dict(files={}),
                         dict(state="cancelled"), dict(partial=1), dict(extra=True), dict(stages=None)):
            write(self.root/"receipt.json", dict(receipt, **mutation))
            with self.assertRaisesRegex(ValueError, "receipt"):
                measurement.dispatcher(self.root, self.reference)


if __name__ == "__main__":
    unittest.main()
