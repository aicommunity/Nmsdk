"""Offline tests of the Fig5 ZIP and receipt checks. No browser, Designer or network."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import stat
from struct import pack
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import call, patch
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

import returned_project as returned
from test_network_shared import DOC, variant_bytes


def archive(contents, *, order=None, kind=stat.S_IFREG, method=ZIP_STORED):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as out:
        for name in sorted(contents) if order is None else order:
            item = ZipInfo(name)
            item.create_system = 3
            item.external_attr = ((kind if name == "project.ini" else stat.S_IFREG) | 0o600) << 16
            out.writestr(item, contents[name], compress_type=method)
    return buffer.getvalue()


class ProjectArchive(unittest.TestCase):
    def test_exact_editions(self):
        for ns in (2, 3):
            for layout in ("files", "nested"):
                raw = variant_bytes(ns, nested=layout == "nested")
                body = archive(raw)
                self.assertEqual(returned.unpack(body, ns, layout), raw)
                for other in (5-ns, float(ns), True, 4):
                    with self.subTest(ns=other, layout=layout), self.assertRaises(ValueError):
                        returned.unpack(body, other, layout)
                for wrong in ("files" if layout == "nested" else "nested", "auto"):
                    with self.assertRaises(ValueError):
                        returned.unpack(body, ns, wrong)

    def test_only_ordered_names(self):
        raw = variant_bytes(2, nested=True)
        name = "Data/Model_00.xml"
        for other in ("Model_00.xml", "data/Model_00.xml", "../"+name, "/"+name, "Data\\Model_00.xml"):
            altered = dict(raw)
            altered[other] = altered.pop(name)
            with self.subTest(name=other), self.assertRaisesRegex(ValueError, "ZIP paths"):
                returned.unpack(archive(altered), 2, "nested")
        for body in (archive(raw, order=reversed(sorted(raw))), archive(raw, order=sorted(raw)[:-1]),
                     archive({**raw, "Data/other.xml": b"extra"})):
            with self.assertRaisesRegex(ValueError, "ZIP paths"):
                returned.unpack(body, 2, "nested")

    def test_member_and_archive_limits(self):
        raw = variant_bytes(3)
        for body in (archive(raw, kind=stat.S_IFLNK), archive(raw, kind=stat.S_IFDIR),
                     archive(raw, method=ZIP_DEFLATED), archive({**raw, "project.ini": b""}),
                     archive({**raw, "project.ini": b"x"*32768})):
            with self.assertRaisesRegex(ValueError, "ZIP item"):
                returned.unpack(body, 3, "files")
        with self.assertRaisesRegex(ValueError, "ZIP size"):
            returned.unpack(bytes(128*1024), 3, "files")

    def test_names_alone_do_not_approve_contents(self):
        raw = variant_bytes(2, nested=True)
        other = variant_bytes(3, nested=True)
        for name in raw:
            wrong = other[name] if other[name] != raw[name] else raw[name] + b"\n"
            if name == "project.ini":
                wrong = variant_bytes(2)[name]
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "File set"):
                returned.unpack(archive({**raw, name: wrong}), 2, "nested")


class ReturnedEvidence(unittest.TestCase):
    def setUp(self):
        # Use the recorded run and parent identities, but synthetic downloads and trace bytes.
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.source = self.root / "chromium.json"
        self.gui = self.root / "image"
        self.gui.write_bytes(b"fixture")
        rows = json.loads((DOC / "SharedProjectChecks.json").read_bytes())["cases"]["L11"]["http"]["runs"]
        rows.sort(key=lambda r: not r["parentRun"])
        self.report = dict(runs=rows, browser="chromium", status="passed", downloads=[], files={})
        self.traces = {ns: bytes([ns])*(3200*9*8) for ns in (2, 3)}
        pins = patch.object(returned, "TRACES", {n: sha256(b).hexdigest() for n, b in self.traces.items()})
        pins.start()
        self.addCleanup(pins.stop)
        self.expected = []
        for row in rows:
            ns, run, owner = row["ns"], row["id"], row["owner"]
            nested = not row["parentRun"]
            raw = variant_bytes(ns, nested=nested)
            body = archive(raw)
            name = f"Fig5-Ns{ns}-{run}.zip"
            saved = {"snapshot/"+n: sha256(data).hexdigest() for n, data in raw.items()}
            saved["receipt.json"] = row["receiptSha256"]
            self.report["files"][run] = saved
            for reader in (owner, "152" if owner == "151" else "151"):
                path = self.root / "chromium" / reader
                path.mkdir(parents=True, exist_ok=True)
                (path / name).write_bytes(body)
                if nested:
                    (path / ("trace-"+run+".bin")).write_bytes(self.traces[ns])
                self.report["downloads"].append(dict(id=run, owner=owner, reader=reader, name=name,
                    layout="nested" if nested else "files", ns=ns, names=sorted(raw),
                    receiptSha256=row["receiptSha256"], archiveSha256=sha256(body).hexdigest(),
                    filesSha256=returned.snapshot_digest(raw)))
            self.expected.append(call(self.gui, raw, self.traces[ns]))

    def verify(self, report):
        self.source.write_bytes(json.dumps(report).encode())
        return returned.verify("chromium", self.root, self.gui)

    def test_both_readers_and_primary_trace(self):
        with patch.object(returned, "run_designer", return_value={}) as run:
            result = self.verify(self.report)
        self.assertEqual(run.call_args_list, self.expected)
        self.assertEqual(len(result["runs"]), 4)
        self.assertTrue(all(x["owner"] != x["reader"] for x in result["runs"]))
        self.assertIs(result["human"], False)

    def test_compare_designer_outputs(self):
        # Substitute only the private executable and its process. Exercise real copying and readback.
        data = variant_bytes(2, nested=True)
        trace = b"".join(pack("<9d", i/8000, (i+1)/8000, *([0.]*7)) for i in range(3200))

        def simulate(command, *, env, **kwargs):
            home = Path(env["NMSDK_PORTAL_TEST_HOME"])
            project = command[command.index("--config")+1].parent
            self.assertEqual(project.parent, home)
            self.assertEqual({n: (project/n).read_bytes() for n in data}, data)
            (home/"ui-test.ini").touch()
            log = project/"StatisticLog"
            log.mkdir()
            for name in ("CSNM", "IaF", "PGenerator"):
                signals = "0" if name == "PGenerator" else "0 0 0"
                lines = [f"{i} {i/8000} {signals}" for i in range(3200)]
                (log/(name+".Output.txt")).write_bytes("\n".join(lines).encode())
            return SimpleNamespace(returncode=0, stdout=b"fixture")

        with patch.object(returned, "private_runtime", return_value=self.gui), \
                patch.object(returned.subprocess, "run", side_effect=simulate):
            result = returned.run_designer(self.gui, data, trace)
            self.assertEqual(result["trace"], sha256(trace).hexdigest())
            self.assertEqual(result["errors"], [0.]*9)
            self.assertTrue(result["unchanged"])
            with self.assertRaisesRegex(ValueError, "3199, column 8"):
                returned.run_designer(self.gui, data, trace[:-8] + pack("<d", 1.))

    def test_reject_mismatch_before_launch(self):
        for fault in ("parentReceiptSha256", "ticks", "reader", "layout", "archiveSha256",
                      "receiptSha256", "filesSha256", "ownerFiles", "serverReceipt", "snapshot", "trace"):
            report = deepcopy(self.report)
            row, download = report["runs"][0], report["downloads"][1]
            if fault == "parentReceiptSha256":
                row[fault] = row["receiptSha256"]
            elif fault == "ticks":
                row[fault] -= 1
            elif fault == "reader":
                download[fault] = row["owner"]
            elif fault == "layout":
                download[fault] = "nested"
            elif fault == "ownerFiles":
                report["downloads"][0]["filesSha256"] = "a"*64
            elif fault == "serverReceipt":
                report["files"][row["id"]]["receipt.json"] = "b"*64
            elif fault == "snapshot":
                report["files"][row["id"]]["snapshot/project.ini"] = "a"*64
            elif fault == "trace":
                path = self.root / "chromium" / download["reader"] / ("trace-"+row["parentRun"]+".bin")
                path.write_bytes(self.traces[5-row["ns"]])
            else:
                download[fault] = "b"*64
            with self.subTest(fault=fault), patch.object(returned, "run_designer") as run:
                with self.assertRaises(ValueError):
                    self.verify(report)
                run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
