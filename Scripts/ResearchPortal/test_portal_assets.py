"""Separate the reviewed stage 11 snapshot from checks on the current build."""
import unittest

import portal_assets as assets
from test_manual_evidence import check_sha


class PortalAssets(unittest.TestCase):
    def test_current(self):
        files, data, raw = assets.sources(assets.ROOT)
        self.assertEqual(len(files), len(assets.WEB) + len(assets.IMAGES))
        self.assertEqual(set(data), assets.DATA)
        self.assertEqual(len(raw), 3200*9*8)
        self.assertEqual(len(set(assets.negatives())), 14)

    def test_publication_review(self):
        doc = assets.ROOT/"Docs/ResearchPortal"
        evidence = assets.decode((doc/"PortalAssetEvidence.json").read_bytes())
        self.assertEqual((evidence["scope"], evidence["status"]), ("11.03", "passed"))
        editorial = evidence["editorial"]
        check_sha(editorial["script"])
        check_sha(editorial["reviewHash"])
        self.assertEqual(editorial["items"], ["05.02", "28.08", "30.04", "30.06", "30.08"])
        for k, n in {"archives":29, "frontSeries":65, "curvePoints":34, "rows":307695}.items():
            self.assertEqual(editorial["preIntegration"][k], n)
        record = evidence["regression"]
        self.assertEqual((len(set(record["tests"])), record["python"]), (27,447))
        self.assertIn("ResearchPortal.PublishedAssets",record["tests"])
        check_sha(record["logSha256"])
        data = evidence["inputs"]
        check_sha(data["review"])
        self.assertEqual(len(set(data["negative"])), 14)
        self.assertEqual((data["embedded"], data["illustrations"], data["fig5Samples"], data["irisStages"]),
                         (30,10,28800,14))
        expected = assets.decode((doc/"PilotData.json").read_bytes())["files"]
        self.assertEqual(data["data"], expected)
        hosts = evidence["hosts"]
        self.assertEqual(set(hosts), {"local", "W08", "W15", "L11", "L12"})
        self.assertEqual(len({h["manifest"] for k,h in hosts.items() if k != "local"}), 1)
        for key, host in hosts.items():
            check_sha(host["exe"])
            if key != "local":
                self.assertEqual(host["files"], 103)
                for name in ("manifest","archive","table","result"):
                    check_sha(host[name])
            if key.startswith("W"):
                check_sha(host["buildLog"])
            for name, found in (("default",32), ("workspace",33)):
                result = host[name]
                self.assertEqual((result["found"], result["checked"]), (found, 33))
                check_sha(result["fingerprint"])
                check_sha(result["fig5"])
            self.assertEqual(host["default"]["fig5"], host["workspace"]["fig5"])
            self.assertNotEqual(host["default"]["fingerprint"], host["workspace"]["fingerprint"])
        chrome = hosts["W08"]["chromium"]
        self.assertEqual(chrome["answers"], {width: {"ok":49, "retry":98} for width in ("320","1280")})
        self.assertEqual(chrome["rejected"], ["source","duplicate","range","missing"])
        check_sha(chrome["report"])


if __name__ == "__main__":
    unittest.main()
