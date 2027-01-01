"""Recreate approved inputs and command lineage independently of the server."""
import base64
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from uuid import UUID

from network_inspect import CLASSES, NAMES, check, digest, project_id, require, sha
import network_shared as shared
from network_shared import snapshot_bytes
from test_network_selection import DOC, PROJECT, VARIANTS, fingerprint


def variant_bytes(ns, nested=False):
    items = {}
    for name in NAMES:
        body = (PROJECT / name).read_bytes().replace(b"\r\n", b"\n")
        if name in ("Model_00.xml", "Parameters_00.xml"):
            head, tail = body.split(b'<CSNM Class="NArticleNeuron">')
            neuron, rest = tail.split(b"</CSNM>")
            before = b'<Ns Type="i" PType="257" IoType="17">1</Ns>'
            require(neuron.count(before) == 1 and head.count(before) == 1, "Changed article model")
            change = before.replace(b">1<", f">{ns}<".encode())
            body = head + b'<CSNM Class="NArticleNeuron">' + neuron.replace(before, change) + b"</CSNM>" + rest
        items[name] = body
    if nested:
        paths = {}
        for field, name in (("Model", "Data/Model_00.xml"), ("Parameters", "Data/Parameters_00.xml"),
                            ("Interface", "View/Interface.xml")):
            short = name.split("/")[1]
            tag = f"<{field}FileName>{short}</{field}FileName>".encode()
            require(items["project.ini"].count(tag) == 1, "Missing Fig5 reference: " + short)
            items["project.ini"] = items["project.ini"].replace(tag, tag.replace(short.encode(), name.encode()))
            paths[short] = name
        # The input manifest keeps the order of the five logical files.
        return {paths.get(name, name): body for name, body in items.items()}
    return items


def variant(ns, nested=False):
    return [dict(path=name, bytes=len(body), sha256=sha256(body).hexdigest())
            for name, body in variant_bytes(ns, nested).items()]


def verify(proof):
    require(proof["checks"] == ["10.02"] and proof["status"] == "passed", "Scope changed")
    runs, receipts, submissions = set(), set(), set()
    project = project_id(PROJECT)
    snapshots = {n: variant(n) for n in (2, 3)}
    cases = proof["cases"]
    hosts = {"local": "5.15.2", "W15": "5.15.2", "L11": "5.15.3", "L12": "6.2.4"}
    require(set(cases) == set(hosts), "Missing environment")
    for host, group in cases.items():
        linux = host.startswith("L")
        methods = {"http"}
        if host != "W15":
            methods.update(["chromium", "firefox"])
        if linux:
            methods.add("lan")
        require(set(group) == methods, "Missing channel")
        for method, case in group.items():
            remote = method == "lan"
            browser = method in ("chromium", "firefox")
            machine = host[1:] if remote else "31"
            fingerprint(case["logSha256"])
            require(case["status"] == "passed", "Failed trial")
            binaries = case["binaries"]
            for key in ("compute", "dispatcher", "console", "portal"):
                fingerprint(binaries[key])
                if key in ("console", "compute"):
                    require(binaries[key] == group["http"]["binaries"][key], "Machine changed")
                if remote and key in ("dispatcher", "portal"):
                    require(binaries[key] == cases["local"]["chromium"]["binaries"][key], "Wrong LAN client")
            profile = digest(dict(version=1, engineSha256=binaries["console"], qt=hosts[host],
                                  platform="Linux" if linux else "Windows", classes={name: True for name in CLASSES}))
            if remote:
                require(len(case["profiles"]) == 2, "Two inspections expected")
                for report, member in zip(case["profiles"], ("151", "152")):
                    check(report, "win", binaries["console"], project, member=member, machine=machine, archived=True)
                    require(report["profileSha256"] == profile, "Wrong registry")
            rows = {r["id"]: r for r in case["runs"]}
            require(len(rows) == len(case["runs"]) == 4 and set(rows) == set(case["files"]), "Missing history")
            originals = {r["owner"]: r for r in rows.values() if not r["parentRun"]}
            require({owner: r["ns"] for owner, r in originals.items()} == {"151": 2, "152": 3}, "Missing originals")
            require({(r["owner"], r["ns"]) for r in rows.values()} ==
                    {(m, n) for m in ("151", "152") for n in (2, 3)}, "Incomplete repeats")
            commands = case.get("commands", [])
            if browser:
                require(case["browser"] == method and len(commands) == 5, "Wrong browser")
                require([cmd["action"] for cmd in commands] ==
                        ["projectStart", "projectResume", "projectStart", "projectStart", "projectStart"] and
                        commands[1]["id"] == originals["151"]["id"] and commands[1]["owner"] == "151", "Extra writes")
                require(len({UUID(c["command"]) for c in commands}) == 5, "Duplicate browser UUID")
                require(len(case["shots"]) == 4, "Missing viewports")
                for name, value in case["shots"].items():
                    require(name.startswith(method + "-shared-"), "Wrong screenshot")
                    fingerprint(value)
                c = case["comparison"]
                require(c["tick"] == 856 and c["timeMs"] == (c["tick"]+1)/8 and
                        (c["first"], c["second"]) == (VARIANTS["two"], VARIANTS["three"]), "Wrong window")
                delta = c["maximum"]
            else:
                require(case["rejectedOtherControls"] == 3 and
                        case["hashes"] == {"2": VARIANTS["two"], "3": VARIANTS["three"]}, "Permission or signal")
                delta = case["difference"]
            require(abs(delta-VARIANTS["difference"]) < 1e-14, "Potential difference changed")
            for key, row in rows.items():
                owner, ns = row["owner"], row["ns"]
                parent = row["parentRun"]
                if parent:
                    ancestor = originals[row["parentOwner"]]
                    require(row["parentOwner"] != owner and ancestor["id"] == parent and ancestor["ns"] == ns and
                            row["parentReceiptSha256"] == ancestor["receiptSha256"], "Wrong source")
                else:
                    require(row["parentOwner"] == row["parentReceiptSha256"] == "", "Unexpected source")
                require(row["state"] == "completed" and row["ticks"] == 3200 and row["desired"] == "run",
                        "Unfinished run")
                require(key not in runs and row["receiptSha256"] not in receipts, "Reused result")
                runs.add(key)
                receipts.add(row["receiptSha256"])
                hashes = case["files"][key]
                for h in hashes.values():
                    fingerprint(h)
                require(row["receiptSha256"] == hashes["receipt.json"], "Receipt mismatch")
                expected = snapshots[ns]
                require(all(hashes["snapshot/"+f["path"]] == f["sha256"] for f in expected), "Wrong model change")
                source = dict(amplitude=1, ns=ns, profileSha256=profile, projectSha256=project, revision=key)
                manifest = dict(version=3, files=expected, source=source)
                require(digest(manifest) == hashes["inputs.json"], "Unrelated input manifest")
                params = {name: row[name] for name in ("ns", "parentOwner", "parentRun", "parentReceiptSha256")}
                params["paused"] = owner == "151" and not parent
                if browser:
                    binding = digest(dict(project=project, profile=profile, machine=machine, member=owner, server="win"))
                    require(sum(all(cmd.get(k) == v for k, v in params.items()) and cmd["binding"] == binding
                                for cmd in commands) == 1, "Browser posted the wrong variant")
                if remote:
                    record = case["metadata"][key]
                    require(all(digest(record[f]) == hashes[f] for f in
                                ("request.json", "receipt.json", "submission.json", "inputs.json")), "Metadata changed")
                    request, receipt = record["request.json"], record["receipt.json"]
                    experiment = "project:variant:Fig5Segments"
                    require(request["initial"] == dict(experiment=experiment, source=source, engineSha256=binaries["console"],
                                                      snapshotSha256=digest(manifest)), "Wrong initial state")
                    cmd = record["submission.json"]["submission"]["command"]
                    require(str(UUID(cmd)) == cmd and cmd not in submissions, "Nonunique start")
                    submissions.add(cmd)
                    require(record["submission.json"] == dict(id=key, version=1, requestSha256=digest(request),
                            submission=dict(action="submit", experiment=experiment, command=cmd, **params)), "Wrong start")
                    identity = request["run"]
                    require(identity == dict(execution="background", initiatedBy="browser", instanceId=identity["instanceId"],
                                             machineId=machine, mode="fixed", ownerId=owner, projectId="5",
                                             revision=key, runId=key), "Unrelated owner")
                    require(request["channels"] == [dict(channelId="1", controls=[], frequencyHz=8000, targetTicks="3200")]
                            and request["changes"] == [] and request["changeCount"] == "0", "Measurement conditions")
                    result = receipt["result"]
                    fingerprint(result["artifactSha256"])
                    require(receipt == dict(request, result=dict(outcome="completed", runId=key,
                            channels=[dict(channelId="1", completedTicks="3200")],
                            artifactSha256=result["artifactSha256"])), "Unrelated result")
    require(len(receipts) == len(runs) == 48 and len(submissions) == 8, "Missing trials")
    require(sha(DOC/"Images/SharedProject.png") ==
            cases["local"]["chromium"]["shots"]["chromium-shared-pair-1280.png"], "Illustration changed")
    regression = proof["regression"]
    fingerprint(regression["logSha256"])
    require(regression["python"] == 301 and len(set(regression["tests"])) == 41 and
            all("ResearchPortal.Network."+t in regression["tests"] for t in
                ("Shared", "SharedBrowsers", "Selection", "Browsers", "Transport")), "Coverage changed")


class SnapshotReadback(unittest.TestCase):
    def test_nested_variants(self):
        link = dict(server="win", binding="e"*64)
        for ns in (2, 3):
            address = dict(owner="151", id="31", ns=ns, receiptSha256="a"*64)
            row = dict(address, state="completed", ticks=3200)

            def receive(contents):
                files = {name: base64.b64encode(body).decode() for name, body in contents.items()}
                reply = dict(link, **address, ok=True, files=files, filesSha256=digest(files))
                return snapshot_bytes(reply, link, row)

            raw = variant_bytes(ns, nested=True)
            self.assertEqual(receive(raw), raw)
            self.assertEqual(sorted(raw), list(shared.NESTED_NAMES))
            self.assertEqual([x["path"] for x in variant(ns, nested=True)],
                             ["View/Interface.xml", "Data/Model_00.xml", "Data/Parameters_00.xml",
                              "README.md", "project.ini"])
            for name in ("Data/Model_00.xml", "Data/Parameters_00.xml", "View/Interface.xml"):
                short = name.split("/")[1]
                for bad in (short, "../"+name, name.replace("/", "\\"), name.lower()):
                    changed = dict(raw)
                    changed[bad] = changed.pop(name)
                    with self.subTest(path=bad), self.assertRaises(ValueError):
                        receive(changed)
                    changed = dict(raw)
                    changed["project.ini"] = raw["project.ini"].replace(name.encode(), bad.encode())
                    with self.subTest(reference=bad), self.assertRaises(ValueError):
                        receive(changed)
            for changed in (variant_bytes(5-ns, nested=True), {**raw, "Model_00.xml": raw["Data/Model_00.xml"]},
                            {**raw, "project.ini": raw["project.ini"].replace(b"\n", b"\r\n")}):
                with self.assertRaises(ValueError):
                    receive(changed)
            with self.assertRaisesRegex(ValueError, "Trace does not belong"):
                shared.check_copy(None, raw, bytes(3200*9*8))

    def test_stored_snapshots(self):
        row = dict(id="31", owner="151", ns=3, parentOwner="", parentRun="", parentReceiptSha256="")
        for nested in (False, True):
            with TemporaryDirectory() as tmp:
                root = Path(tmp)
                folder = shared.run_dir(root, row)
                raw = variant_bytes(row["ns"], nested)
                for name, data in raw.items():
                    path = folder / "snapshot" / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
                for name in ("inputs.json", "request.json", "receipt.json"):
                    (folder/name).write_bytes(b"{}")
                row["receiptSha256"] = sha(folder/"receipt.json")
                command = {k: row[k] for k in ("parentOwner", "parentRun", "parentReceiptSha256", "ns")}
                if nested:
                    command["filesSha256"] = shared.NESTED_SNAPSHOTS[row["ns"]]
                record = dict(id=row["id"], submission=command, requestSha256=sha(folder/"request.json"))
                (folder/"submission.json").write_bytes(json.dumps(record).encode())
                evidence = shared.files(root, row)
                self.assertEqual(len(evidence), 9)
                for name, data in raw.items():
                    self.assertEqual(evidence["snapshot/"+name], sha256(data).hexdigest())
                command["filesSha256"] = shared.NESTED_SNAPSHOTS[2]
                (folder/"submission.json").write_bytes(json.dumps(record).encode())
                with self.assertRaisesRegex(ValueError, "Wrong submission"):
                    shared.files(root, row)
                (folder/"snapshot/project.ini").write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "Unexpected saved"):
                    shared.files(root, row)

    def test_exact_variants(self):
        link = dict(server="win", binding="e"*64)
        for ns in (2, 3):
            row = dict(owner="151", id="31", ns=ns, receiptSha256="a"*64, state="completed", ticks=3200)
            raw = variant_bytes(ns)
            files = {name: base64.b64encode(body).decode() for name, body in raw.items()}
            expected = dict(link, ok=True, owner="151", id="31", ns=ns, receiptSha256="a"*64,
                            files=files, filesSha256=digest(files))
            self.assertEqual(snapshot_bytes(expected, link, row), raw)
            for field, value in (("binding", "0"*64), ("server", "other"), ("owner", "152"), ("id", "32"),
                                 ("ok", 1), ("ns", 5-ns), ("ns", float(ns)), ("receiptSha256", "b"*64),
                                 ("filesSha256", "0"*64), ("extra", False)):
                with self.subTest(ns=ns, field=field), self.assertRaises(ValueError):
                    snapshot_bytes(dict(expected, **{field: value}), link, row)
            other = variant_bytes(5-ns)
            for fault in ("mixed", "other", "path", "lineEndings", "extra"):
                altered = dict(raw)
                if fault == "mixed":
                    altered["Parameters_00.xml"] = other["Parameters_00.xml"]
                elif fault == "other":
                    altered = other
                elif fault == "path":
                    altered["../project.ini"] = altered.pop("project.ini")
                elif fault == "lineEndings":
                    altered["README.md"] = raw["README.md"].replace(b"\n", b"\r\n")
                else:
                    altered["old.Output.txt"] = b"old"
                changed = {name: base64.b64encode(body).decode() for name, body in altered.items()}
                with self.subTest(ns=ns, fault=fault), self.assertRaises(ValueError):
                    snapshot_bytes(dict(expected, files=changed, filesSha256=digest(changed)), link, row)


class SignalReadback(unittest.TestCase):
    def test_all_columns(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            reference = bytearray()
            signals = {name: [] for name in ("IaF", "PGenerator", "CSNM")}
            for i in range(3200):
                t = i / 8000
                csnm = (-1/17, int(i == 817), 0.00001 if i == 817 else -1.)
                iaf = (-1/19, int(i == 820), 0.00002 if i == 820 else -1.)
                pulse = (int(800 <= i < 808 or 2400 <= i < 2408),)
                reference.extend(struct.pack("<9d", t, (i+1)/8000, *csnm, *iaf, *pulse))
                for name, values in (("IaF", iaf), ("PGenerator", pulse), ("CSNM", csnm)):
                    signals[name].append(" ".join(map(str, (i, t, *values))))
            for name, lines in signals.items():
                (folder/(name+".Output.txt")).write_bytes("\n".join(lines).encode())
            report = shared.check_signals(folder, reference)
            self.assertEqual((report["rows"], report["columns"], report["maxError"]), (3200, 9, 0.))
            self.assertEqual(report["trace"], sha256(reference).hexdigest())
            self.assertEqual(report["errors"], [0.]*9)
            for column in range(9):
                wrong = bytearray(reference)
                struct.pack_into("<d", wrong, 8*column, 0.5)
                with self.subTest(column=column), self.assertRaisesRegex(ValueError, f"column {column}:"):
                    shared.check_signals(folder, wrong)
            for name, lines in signals.items():
                path = folder/(name+".Output.txt")
                original = path.read_bytes()
                for wrong in (lines[1:], [lines[1]]+lines[1:], [lines[0].replace("0.0", "nan")]+lines[1:],
                              [lines[0]+" 0"]+lines[1:]):
                    path.write_bytes("\n".join(wrong).encode())
                    with self.assertRaises(ValueError):
                        shared.check_signals(folder, reference)
                path.write_bytes(original)


class SharedMeasurements(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((DOC / "SharedProjectChecks.json").read_bytes())

    def test_receipts(self):
        verify(self.data)

    def test_reject_inconsistent_history(self):
        for fault in ("owner", "manifest", "unlinked", "controls", "early", "time"):
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                copy = deepcopy(self.data)
                lan = copy["cases"]["L11"]["lan"]
                row = next(r for r in lan["runs"] if r["parentRun"])
                if fault == "owner":
                    lan["metadata"][row["id"]]["request.json"]["run"]["ownerId"] = row["parentOwner"]
                if fault == "manifest":
                    lan["files"][row["id"]]["inputs.json"] = "0"*64
                if fault == "unlinked":
                    row["parentReceiptSha256"] = row["receiptSha256"]
                if fault == "controls":
                    lan["rejectedOtherControls"] -= 1
                if fault == "early":
                    row["ticks"] -= 1
                if fault == "time":
                    copy["cases"]["local"]["firefox"]["comparison"]["timeMs"] -= .125
                verify(copy)
