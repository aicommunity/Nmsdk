"""Independent offline checks of the two-host acceptance records."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from accept_build_network import private_copy
from accept_network import api, private_ip, returned_copy, shared, transfer_mode
from coordinate_network import coordinate, read_frame, validate
from layout import digest, document, load, sha
from test_network_shared import variant_bytes

DOC = Path(__file__).resolve().parents[1]/"Docs/ResearchPortal"


def calculation(trace):
    return dict(rows=3200, columns=9, trace=trace, maxError=0., errors=[0.]*9, unchanged=True,
                outputs={name+".Output.txt":digest(name.encode()) for name in ("CSNM","IaF","PGenerator")})


def nested_fixture(record):
    """Synthetic controller frames only. Reconstruct the five inputs from the published project."""
    reports = deepcopy(record["reports"])
    user, site = reports["client"], reports["serve"]
    copy = variant_bytes(2, nested=True)
    user["checked"] = True
    user["calculation"] = calculation(user["trace"])
    user["received"] = {name:digest(data) for name,data in copy.items()}
    user["filesSha256"] = site["filesSha256"] = shared.snapshot_digest(copy)
    files = site["files"]
    for name in api.NAMES:
        del files["snapshot/"+name]
    entries = []
    for name in api.NAMES:
        path, = [p for p in copy if Path(p).name==name]
        files["snapshot/"+path] = digest(copy[path])
        entries.append(dict(path=path, bytes=len(copy[path]), sha256=digest(copy[path])))
    source = dict(ns=2, layout="nested", revision=user["id"], amplitude=1,
                  profileSha256=user["profile"], projectSha256=user["project"])
    files["inputs.json"] = api.digest(dict(version=4, files=entries, source=source))
    origin = dict(action="submit", experiment="project:variant:Fig5Segments", ns=2, command=user["command"],
                  filesSha256=user["filesSha256"], paused=True, parentOwner="", parentRun="", parentReceiptSha256="")
    files["submission.json"] = api.digest(dict(id=user["id"], submission=origin, version=1,
                                               requestSha256=files["request.json"]))
    return reports


class SharedRestart(unittest.TestCase):
    def test_full25_hosts(self):
        linux = load(DOC/"SharedDisk25.json")
        win = load(DOC/"SharedWindows25.json")
        self.assertEqual(win["nodes"], {"server":"8", "151":"15", "152":"12"})
        self.assertEqual(linux["nodes"], {"server":"11", "151":"8", "152":"12"})
        self.assertEqual(win["source"], linux["source"])
        self.assertEqual(win["info"]["server"], linux["info"]["151"])
        self.assertEqual(linux["info"]["server"], win["info"]["152"])
        for owner in ("151", "152"):
            self.assertEqual(win["info"][owner], linux["info"][owner])
            self.assertEqual(win["reports"][owner]["offline"], "server_timeout")
            self.assertEqual(win["reports"][owner]["repeat"], linux["reports"][owner]["repeat"])
            for trial in (win, linux):
                reports = trial["reports"]
                user = reports[owner]
                self.assertEqual(user["restored"], {k: reports[k]["initial"] for k in ("151","152")})
                self.assertEqual(user["rows"], reports["server"]["rows"])
                row = user["rows"][owner]
                self.assertEqual((row["id"], row["state"], row["ticks"]),
                                 (user["initial"]["id"], "completed", 3200))
                self.assertEqual(user["repeat"]["errors"], [0.0]*9)
                self.assertEqual(user["repeat"]["rows"], 3200)

    def test_two_remote_owners(self):
        record = load(DOC/"SharedRestart.json")
        self.assertEqual(record["nodes"], {"server":"11", "151":"8", "152":"12"})
        self.assertTrue(record["direct"])
        self.assertFalse(record["releaseAuthorized"] or record["cleanSystem"])
        server = record["reports"]["server"]
        self.assertEqual(set(server["rows"]), {"151", "152"})
        self.assertNotEqual(server["markers"]["151"]["started"], server["markers"]["152"]["started"])
        self.assertNotEqual(server["rows"]["151"]["receiptSha256"], server["rows"]["152"]["receiptSha256"])
        for owner, system, ns, peer in (("151","Windows",2,"152"), ("152","Linux",3,"151")):
            prior = load(DOC/("PublicReview"+system+".json"))
            self.assertEqual(record["source"], prior["source"]["sha256"])
            self.assertEqual(record["version"], prior["source"]["version"])
            self.assertEqual(record["info"][owner], prior["direct"]["info"]["client"])
            self.assertEqual(record["info"]["server"], prior["direct"]["info"]["serve"])
            user = record["reports"][owner]
            self.assertEqual(user["owner"], owner)
            self.assertEqual(user["rows"], server["rows"])
            self.assertEqual(user["restored"], {k:record["reports"][k]["initial"] for k in (owner,peer)})
            final = server["rows"][owner]
            self.assertEqual((final["owner"], final["ns"], final["state"], final["ticks"]),
                             (owner, ns, "completed", 3200))
            self.assertEqual(user["initial"], dict(final, desired="pause", state="paused", ticks=0, receiptSha256=""))
            saved = server["files"][owner]
            self.assertEqual(final["receiptSha256"], saved["receipt.json"])
            for name in ("request.json", "inputs.json", "submission.json"):
                self.assertEqual(saved[name], server["markers"][owner][name])
            model = variant_bytes(ns, nested=True)
            self.assertEqual({k:v for k,v in saved.items() if k.startswith("snapshot/")},
                             {"snapshot/"+k:digest(v) for k,v in model.items()})
            remote = record["reports"][peer]
            self.assertEqual(remote["peerSnapshot"], shared.snapshot_digest(model))
            repeat = remote["repeat"]
            self.assertEqual((repeat["trace"], repeat["rows"], repeat["columns"]), (shared.TRACES[ns], 3200, 9))
            self.assertEqual(repeat["errors"], [0.]*9)
            self.assertTrue(repeat["unchanged"])
            self.assertAlmostEqual(user["difference"], .004500769517913637, delta=1e-14)


class Pairs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = load(DOC/"NetworkTrials.json")
        cls.media = load(DOC/"DeliveryEvidence.json")

    def test_trial_controls(self):
        for addr in ("127.0.0.1", "0.0.0.0", "224.0.0.1", "192.0.2.1", "::1", "host"):
            with self.assertRaises(ValueError):
                private_ip(addr)
        self.assertEqual(private_ip("10.0.1.1"), "10.0.1.1")
        for raw in (b"", b"x"*32768+b"\n", b'{"step":"ready","key":"PRIVATE KEY"}\n',
                    b'{"step":"ready"}', b'{"step":"paused"}\n'):
            with self.assertRaises(ValueError):
                read_frame(SimpleNamespace(stdout=BytesIO(raw)), "ready", 5)
        self.assertEqual(read_frame(SimpleNamespace(stdout=BytesIO(b'{"step":"ready"}\n')), "ready", 5),
                         {"step":"ready"})

    def test_reconnect_after_service_restart(self):
        self.assertFalse(self.evidence["accepted"])
        self.assertFalse(self.evidence["releaseAuthorized"])
        pairs = self.evidence["serviceRecovery"]
        self.assertTrue({"L11-L12", "W08-L12"}.issubset(pairs))
        for route, record in pairs.items():
            self.assertTrue(record["direct"])
            self.assertFalse(record["cleanSystem"])
            self.assertFalse(record["releaseAuthorized"])
            validate(record["info"], record["reports"])
            client, server = route.split("-")
            self.assertEqual((record["client"], record["server"]), (str(int(client[1:])), str(int(server[1:]))))
            for role, host in (("client",client), ("serve",server)):
                info = record["info"][role]
                if info["version"] == "0.0.0.3":
                    m = self.media["packages"][host][info["version"]]
                    self.assertEqual(info["layoutSha256"],m["layoutSha256"])
                    self.assertEqual(info["archive"],m["Full"]["sha256"])
                else:
                    self.assertEqual(info["version"], "0.0.0.6")
                    m = self.media["repeat"]["W08" if host.startswith("W") else host]
                    self.assertEqual(info["archive"],m["archive"])
                    self.assertEqual(info["files"],m["base-check"])
                    self.assertEqual(info["layoutSha256"],m["pair"]["layoutSha256"])
            self.assertNotIn(route, self.evidence["open"])
            self.assertNotIn(b"PRIVATE KEY",document(record))
        self.assertTrue(all(sha(v[k]) for v in self.evidence["timeouts"].values() for k in ("client","server")))

    def test_client_replacement(self):
        r = self.evidence["clientRecovery"]
        self.assertEqual(r["direction"],"L11-L12")
        self.assertTrue(r["credentialsChanged"] and r["disconnected"]==dict(portalStopped=True,dispatcherStopped=True))
        self.assertEqual((r["unique"],r["ticks"],r["values"],r["rejected"]), (8,3200,9,8))
        self.assertEqual(len(set(r["experiment"] + r["local"])),8)
        self.assertIn(r["lookup"],r["experiment"])
        self.assertAlmostEqual(r["difference"],.00450076951791,delta=1e-14)
        self.assertEqual(r["hashes"], {"2":"4ae0aae86e4acb5244ce8b69def03608ef7f4659ab8bf3238ac1b9574b0a5f4e",
                                      "3":"08e67e530272d6be02201eccbd5b97e1043adaef58bb16b6df43906df99b8dcb"})
        for key in ("worker","report","verified"):
            self.assertTrue(sha(r[key]))
        for role, host in (("client","L11"),("server","L12")):
            item = self.media["packages"][host][r["version"]]
            self.assertEqual(r["inputs"][role]["archive"],item["Full"]["sha256"])
            self.assertEqual(r["inputs"][role]["layout"],item["layoutSha256"])

    def test_isolated_program_files(self):
        names = ("console","portal","compute","dispatcher")
        with TemporaryDirectory(prefix="nm-build-copy-") as tmp:
            root = Path(tmp)
            source = root/"programs"
            (source/"Fig5").mkdir(parents=True)
            spec = SimpleNamespace(project=source/"Fig5",openssl=root/"openssl",
                                   **{n:source/(n+".exe") for n in names})
            entries = {}
            for file in [*(getattr(spec,n) for n in names), *(spec.project/n for n in api.NAMES),source/"run.dll"]:
                data = file.name.encode()
                file.write_bytes(data)
                entries[file.relative_to(source).as_posix()] = digest(data)
            (source/"old.projecthist").write_bytes(b"untouched")
            inventory = root/"manifest.json"
            inventory.write_bytes(document(entries))
            copied = private_copy(spec,root/"temp",inventory,digest(document(entries)))
            self.assertEqual(copied.console,root/"temp/console.exe")
            self.assertFalse((copied.console.parent/"old.projecthist").exists())
            self.assertEqual((copied.project/"project.ini").read_bytes(),b"project.ini")
            self.assertEqual(copied.openssl,spec.openssl)
            with self.assertRaises(ValueError):
                private_copy(spec,root/"other",inventory,"1"*64)
            for i, bad in enumerate(({n:v for n,v in entries.items() if n!="console.exe"},
                                     dict(entries, **{"run.dll":"0"*64}),
                                     dict(entries, **{"RUN.dll":"0"*64}),
                                     dict(entries, **{"../other.dll":"0"*64}))):
                inventory.write_bytes(document(bad))
                with self.subTest(case=i), self.assertRaises(ValueError):
                    private_copy(spec,root/f"bad{i}",inventory,digest(document(bad)))
            self.assertEqual((source/"old.projecthist").read_bytes(),b"untouched")

    def test_windows_changed_model(self):
        record = self.evidence["changedFig5"]
        windows = record["windows"]
        self.assertFalse(windows["installerUsed"] or windows["releaseAuthorized"])
        self.assertEqual((windows["sourceFiles"],windows["modules"],windows["totalFiles"]),(4306,22,37))
        self.assertEqual((windows["qt"],windows["compiler"]),("5.15.2","14.44.35207"))
        self.assertEqual(windows["policyLF"],record["profile"])
        self.assertEqual(windows["buildImages"],windows["images"])
        self.assertEqual((windows["beforeFiles"],windows["afterFiles"]),(40,40))
        self.assertTrue(sha(windows["before"]) and windows["before"]==windows["after"])
        self.assertEqual(windows["extra"],{"history":1,"logs":2})
        for item in ("report","source","header","manifest","evidence","networkTests"):
            self.assertTrue(sha(windows[item]))
        self.assertEqual(windows["passed"],10)
        pair = record["direct"]["W08-L11"]
        first = windows["firstRun"]
        validate(first["info"],first["reports"],build_only=True,transfer=True)
        self.assertNotEqual(first["reports"]["client"]["id"], pair["reports"]["client"]["id"])
        self.assertNotIn("privateImage",first["info"]["client"])
        for route, row in record["direct"].items():
            if route.startswith("W08-"):
                client = row["info"]["client"]
                self.assertEqual(client["privateImage"], windows["manifest"])
                self.assertEqual({"NeuroModeler"+name.capitalize()+".exe":h for name,h in
                                  client["binaries"].items()},windows["images"])
                self.assertEqual(client["binaries"],first["info"]["client"]["binaries"])

    def test_returned_fig5(self):
        record = self.evidence["changedFig5"]
        self.assertTrue(record["automated"])
        for flag in ("releaseAuthorized","accepted","manual","cleanSystem"):
            self.assertIs(record[flag],False)
        self.assertEqual(record["linux"]["profileTests"],6)
        self.assertEqual(set(record["local"]), {"L12","chromiumTransfer","firefoxTransfer",
                                                "chromiumRecovery","firefoxRecovery"})
        for key, trial in record["local"].items():
            self.assertTrue(sha(trial["report"]))
            self.assertTrue(all(sha(x) for x in trial["binaries"].values()))
            rows = trial["runs"]
            self.assertEqual(len(rows),4)
            self.assertEqual(len({r[1] for r in rows}),4)
            self.assertEqual(len({r[3] for r in rows}),4)
            self.assertEqual({(r[0],r[2]) for r in rows},{(o,n) for o in ("151","152") for n in (2,3)})
            self.assertEqual(sorted(r[2] for r in rows if r[5]),[2,3])
            for owner, run, ns, receipt, reader, checked in rows:
                self.assertEqual({owner,reader},{"151","152"})
                self.assertTrue(sha(receipt) and run.isdecimal())
            if key.endswith("Transfer"):
                self.assertEqual((trial["archives"],trial["widths"]),(8,[320,1280]))
                c = trial["comparison"]
                self.assertEqual((c["tick"],c["timeMs"]),(856,107.125))
                self.assertAlmostEqual(c["maximum"],.00450076951791,delta=1e-14)
                self.assertEqual([c["first"],c["second"]],[record["local"]["L12"]["traces"][n] for n in ("2","3")])
            if key.endswith("Recovery"):
                self.assertEqual(trial["recovery"],["response","request"])
        self.assertTrue({"L12-L11","W08-L11","W08-L12"}.issubset(record["direct"]))
        for route, pair in record["direct"].items():
            self.assertTrue(sha(pair["report"]) and pair["direct"])
            self.assertFalse(pair["cleanSystem"] or pair["releaseAuthorized"])
            self.assertEqual({k:v["version"] for k,v in pair["info"].items()},
                             {"client":"0.0.0.14","serve":"0.0.0.14"})
            self.assertEqual((pair["client"],pair["server"]),tuple(str(int(h[1:])) for h in route.split("-")))
            self.assertEqual(pair["info"]["serve"]["binaries"],record["local"]["L12"]["binaries"])
            validate(pair["info"],pair["reports"],build_only=True,transfer=True)
            with self.assertRaises(ValueError):
                validate(pair["info"],pair["reports"],transfer=True)
        for tag, issue in record["issues"].items():
            self.assertTrue(sha(issue["client"]) and sha(issue["server"]))
            self.assertIn(issue["reason"],("import","timeout"))

    def test_reject_incomplete_transfer(self):
        p = self.evidence["changedFig5"]["direct"]["L12-L11"]
        for fault in ("download","receipt","server","files","profile","check","mode"):
            bad = deepcopy(p)
            a, b = bad["reports"]["client"], bad["reports"]["serve"]
            if fault == "download":
                a["received"].pop("Parameters_00.xml")
            if fault == "receipt":
                a["receipt"] = a["repeat"]["receipt"]
            if fault == "server":
                b["filesSha256"] = "0"*64
            if fault == "files":
                b["files"]["snapshot/Model_00.xml"] = "1"*64
            if fault == "profile":
                bad["info"]["client"]["binaries"]["dispatcher"] = "2"*64
            if fault == "check":
                a["checked"] = False
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                validate(bad["info"],bad["reports"],build_only=True,transfer=fault!="mode")

    def test_returned_copy_mode(self):
        self.assertIsNone(transfer_mode(SimpleNamespace(transfer=False)))
        self.assertEqual(transfer_mode(SimpleNamespace(transfer=True)), "files")
        for flag in (False, True):
            self.assertEqual(transfer_mode(SimpleNamespace(transfer=flag, nested=True)), "nested")
        actor = Mock()
        row = dict(ticks=3200)
        copy, trace = variant_bytes(2, nested=True), b"stand-in trace"
        self.assertEqual(shared.snapshot_digest(copy), shared.NESTED_SNAPSHOTS[2])
        with patch.dict(shared.TRACES, {2:digest(trace)}), patch.object(shared,"check_copy") as check:
            actor.snapshot.return_value = copy
            check.return_value = calculation(digest(trace))
            ack = returned_copy(actor,row,trace,"nested")
            check.assert_called_once_with(actor.s,copy,trace)
            self.assertEqual(ack["calculation"], check.return_value)
            check.return_value["trace"] = digest(b"other")
            with self.assertRaises(ValueError):
                returned_copy(actor,row,trace,"nested")
            check.reset_mock()
            actor.snapshot.return_value = variant_bytes(2)
            with self.assertRaises(ValueError):
                returned_copy(actor,row,trace,"nested")
            self.assertNotIn("calculation",returned_copy(actor,row,trace,"files"))
            check.assert_called_once_with(actor.s,actor.snapshot.return_value)

    def test_returned_designer_archives(self):
        record = self.evidence["nestedFig5"]
        self.assertEqual(set(record["local"]), {"chromium", "firefox"})
        self.assertTrue(record["automated"])
        self.assertFalse(any(record[k] for k in ("accepted","manual","releaseAuthorized","cleanSystem")))
        for key in ("policyLF","portalReview","suite","harness"):
            self.assertTrue(sha(record[key]))
        for browser, details in record["local"].items():
            self.assertTrue(details["offscreen"])
            self.assertTrue(all(sha(details[key]) for key in ("report","web","designer")))
            self.assertEqual(set(details["screens"]), {browser+"-shared-"+name+".png" for name in
                             ("paused-320","pair-320","reentry-1280","pair-1280")})
            self.assertTrue(all(map(sha, details["screens"].values())))
            compare = details["comparison"]
            self.assertEqual((compare["first"],compare["second"]), (shared.TRACES[2],shared.TRACES[3]))
            self.assertEqual((compare["tick"],compare["timeMs"]), (856,107.125))
            self.assertAlmostEqual(compare["maximum"],0.004500769517913637,delta=1e-14)
            by_id = {r["id"]:r for r in details["runs"]}
            self.assertEqual(len(details["runs"]), 4)
            self.assertEqual(len(by_id), 4)
            self.assertEqual({(r["ns"],r["layout"]) for r in by_id.values()},
                             {(n,k) for k in ("nested","files") for n in (2,3)})
            for r in by_id.values():
                nested = r["layout"]=="nested"
                self.assertEqual({r["owner"],r["reader"]}, {"151","152"})
                self.assertEqual(r["downloads"], {k:r["archive"] for k in ("151","152")})
                self.assertTrue(sha(r["archive"]) and sha(r["receipt"]))
                self.assertEqual(r["filesSha256"], shared.snapshot_digest(variant_bytes(r["ns"],nested=nested)))
                self.assertEqual(r["console"], nested)
                if nested:
                    self.assertEqual((r["parent"],r["parentReceipt"]), ("",""))
                else:
                    parent = by_id[r["parent"]]
                    self.assertEqual((parent["layout"],parent["owner"],parent["receipt"],parent["ns"]),
                                     ("nested",r["reader"],r["parentReceipt"],r["ns"]))
                    self.assertEqual(parent["outputs"], r["outputs"])
                self.assertEqual(r["trace"], shared.TRACES[r["ns"]])
                self.assertEqual((r["exit"],r["rows"],r["columns"],r["maxError"]), (0,3200,9,0.))
                self.assertTrue(r["unchanged"])
                self.assertEqual(r["errors"], [0.]*9)
                self.assertEqual(set(r["outputs"]),set(calculation(r["trace"])["outputs"]))
                self.assertTrue(all(map(sha, r["outputs"].values())))

    def test_same_source_network_build(self):
        record = load(DOC/"NetworkBuild.json")
        source = record["source"]
        self.assertEqual(source["sha256"], "adb4dc8993a7691b816af0e97f89734af8e69d1e533454c97542014cbe98deb1")
        self.assertEqual(source["base"], "fd1413128057424919583ef649816e48718a0993")
        self.assertEqual((source["version"], source["count"]), ("0.0.0.22", 4355))
        self.check_same_source_network_build(record)

    def test_candidate_network_build(self):
        record = load(DOC/"CandidateBuild.json")
        source = record["source"]
        self.assertEqual(source["sha256"], "9166c16f72a14bdcd17b7d782fa93bad702de36dc9f8ae1f718f18aba5799af2")
        self.assertEqual(source["base"], "a0a86ea2579f4a8c667ea7292ad6807e1a396c18")
        self.assertEqual(source["submodules"]["Rdk"], "22c4efb35ca293632cd2d0012a023d6fe3c7949b")
        self.assertEqual((source["version"], source["count"]), ("0.0.0.23", 4355))
        self.check_same_source_network_build(record)

    def check_same_source_network_build(self, record):
        source = record["source"]
        self.assertEqual(record["scope"], "build-test")
        self.assertFalse(record["releaseAuthorized"])
        previous = load(DOC/"CoherentBuild.json")["systems"]
        systems = record["systems"]
        self.assertEqual(set(systems), {"windows", "linux"})
        for name, system in systems.items():
            identity = system["identity"]
            self.assertEqual((identity["system"], identity["version"], identity["snapshot"]),
                             (name, source["version"], source["sha256"]))
            self.assertEqual(system["librariesFromFull"], previous[name]["components"]["Full"]["sha256"])
            self.assertEqual(len(identity["images"]), 14)
            self.assertEqual(system["tests"], {p:["Paths","Portal","Registry","Rejections","Resources","Stdp"]
                                               for p in ("standard","developer")})
        self.assertEqual(set(record["direct"]), {"L11-L12", "W08-L12"})
        runs = set()
        designer = {item["platform"]:item["logs"] for item in load(DOC/"PauseResume.json")}
        for route, pair in record["direct"].items():
            self.assertEqual((pair["client"], pair["server"]), tuple(str(int(v[1:])) for v in route.split("-")))
            self.assertTrue(pair["direct"])
            self.assertFalse(pair["cleanSystem"] or pair["releaseAuthorized"])
            self.assertEqual(pair["snapshot"], source["sha256"])
            for role, host in zip(("client","serve"), route.split("-")):
                system = systems["windows" if host=="W08" else "linux"]
                info = pair["info"][role]
                self.assertEqual(info["version"], source["version"])
                images = system["identity"]["images"]
                self.assertEqual(info["binaries"], {key:images["standard/NeuroModeler"+key.title()]["sha256"]
                                                    for key in ("compute","console","dispatcher","portal")})
                if host=="W08":
                    self.assertEqual(info["privateImage"], system["manifest"])
            validate(pair["info"], pair["reports"], build_only=True, transfer=True, nested=True)
            platform = "win32" if route.startswith("W") else "linux"
            calculation = pair["reports"]["client"]["calculation"]
            for field in ("trace", "outputs"):
                self.assertEqual(calculation[field], designer[platform][field])
            runs.add(pair["reports"]["client"]["workspace"])
        self.assertEqual(len(runs), 2)

    def test_nested_direct_records(self):
        record = self.evidence["nestedFig5"]
        self.assertEqual(set(record["direct"]), {"L12-L11","L11-L12","W08-L11","W08-L12"})
        linux = record["linux"]
        self.assertEqual(len(linux["tests"]), 6)
        for route, pair in record["direct"].items():
            self.assertTrue(pair["direct"])
            self.assertFalse(pair["cleanSystem"] or pair["releaseAuthorized"])
            self.assertEqual(pair["report"], digest(document({k:v for k,v in pair.items() if k!="report"})))
            self.assertEqual((pair["client"],pair["server"]),tuple(str(int(h[1:])) for h in route.split("-")))
            for role, host in zip(("client","serve"), route.split("-")):
                system = record["windows"] if host=="W08" else linux
                info = pair["info"][role]
                self.assertEqual(info["version"],"0.0.0.15")
                self.assertEqual((info["binaries"],info["inputsSha256"]), (system["binaries"],system["inputs"]))
                if host=="W08":
                    self.assertEqual(info["privateImage"],system["manifest"])
            validate(pair["info"],pair["reports"],build_only=True,nested=True)
            with self.assertRaises(ValueError):
                validate(pair["info"],pair["reports"],build_only=True,transfer=True)

    def test_nested_pair(self):
        for build, pair in ((True,self.evidence["changedFig5"]["direct"]["W08-L11"]),
                            (False,self.evidence["serviceRecovery"]["W08-L12"])):
            reports = nested_fixture(pair)
            def worker(role, steps):
                frames = [dict(step="installed",role=role,info=pair["info"][role]),
                          *(dict(step=s) for s in steps),
                          dict(step="done",role=role,report=reports[role],released=True)]
                return SimpleNamespace(stdin=BytesIO(),stdout=BytesIO(b"".join(map(document,frames))),wait=lambda timeout:0)
            result = coordinate(worker("serve",("ready","offline","resume")),
                                worker("client",("request","paused","disconnected","completed")),
                                build_only=build, nested=True)
            self.assertEqual(result["reports"], reports)
            validate(pair["info"], reports, build_only=build, transfer=True, nested=True)
            with self.assertRaises(ValueError):
                validate(pair["info"], reports, build_only=build, transfer=True)

    def test_reject_nested_mismatch(self):
        pair = self.evidence["changedFig5"]["direct"]["L12-L11"]
        good = nested_fixture(pair)
        for fault in ("ini", "flatten", "layout", "extra", "inputs.json", "submission.json",
                      "trace", "errors", "maxError", "outputs", "rows", "columns", "unchanged",
                      "calculation", "receipt", "repeat"):
            bad = deepcopy(good)
            user, site = bad["client"], bad["serve"]
            if fault == "ini":
                user["received"]["project.ini"] = site["files"]["snapshot/project.ini"] = digest(b"wrong")
            elif fault == "flatten":
                site["files"]["snapshot/Interface.xml"] = site["files"].pop("snapshot/View/Interface.xml")
            elif fault == "layout":
                user["filesSha256"] = site["filesSha256"] = shared.SNAPSHOTS[2]
            elif fault == "extra":
                user["received"]["Data/other"] = digest(b"extra")
            elif fault.endswith(".json"):
                site["files"][fault] = pair["reports"]["serve"]["files"][fault]
            elif fault == "repeat":
                user["repeat"]["trace"] = digest(b"different")
            elif fault == "receipt":
                user["receipt"] = digest(b"unrelated")
            elif fault == "calculation":
                del user[fault]
            else:
                user["calculation"][fault] = {"trace":digest(b"wrong"), "errors":[0.]*8+[1e-16],
                    "maxError":False, "outputs":{}, "rows":3199, "columns":8, "unchanged":False}[fault]
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                validate(pair["info"], bad, build_only=True, nested=True)

    def test_reject_incomplete_evidence(self):
        item = self.evidence["serviceRecovery"]["W08-L12"]
        run = item["reports"]["client"]
        bad = [("client.ticks",3199), ("client.columns",8), ("client.repeat.trace",digest(b"changed")),
               ("serve.workerPreserved",False), ("serve.marker",""), ("serve.files.request.json",None),
               ("client.unavailable",False), ("client.commandsReused",False), ("client.resume",run["command"]),
               ("client.repeat.id",run["id"]), ("client.repeat.workspace",run["workspace"]),
               ("client.repeat.receipt",run["receipt"]), ("client.serverEngine",digest(b"wrong"))]
        for field, value in bad:
            with self.subTest(field=field):
                reports = deepcopy(item["reports"])
                keys = field.split(".",2)
                section = reports[keys[0]] if len(keys)==2 else reports[keys[0]][keys[1]]
                section[keys[-1]] = value
                with self.assertRaises(ValueError):
                    validate(item["info"],reports)


if __name__ == "__main__":
    unittest.main()
