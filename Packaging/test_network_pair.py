"""Independent offline checks of the two-host acceptance records."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from accept_build_network import private_copy
from accept_network import api, private_ip
from coordinate_network import read_frame, validate
from layout import digest, document, load, sha

DOC = Path(__file__).resolve().parents[1]/"Docs/ResearchPortal"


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
