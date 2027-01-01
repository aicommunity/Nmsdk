"""Independent offline checks of the two-host acceptance records."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
import unittest

from accept_network import private_ip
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
