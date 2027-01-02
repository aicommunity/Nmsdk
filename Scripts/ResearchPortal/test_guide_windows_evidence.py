"""Clean offscreen Windows builds of the completed native help changes."""
import json
import unittest

from inventory import json_object
from test_manual_evidence import DOC, check_sha


class FinalGuideBuilds(unittest.TestCase):
    def test_windows_rebuilds(self):
        data = json.loads((DOC/"GuideWindowsEvidence.json").read_bytes(), object_pairs_hook=json_object)
        sources = data["sources"]
        self.assertEqual(sources["reference"], "cd331b805d8d52ca1709cedd9a036bb99c45658d")
        self.assertEqual((sources["checked"], sources["inputs"], sources["exact"], sources["endings"],
                          sources["unmatched"]), (3442, 3442, 1966, 1476, []))
        check_sha(sources["archive"])
        hosts = data["hosts"]
        self.assertEqual(set(hosts), {"W08", "W15"})
        for key, host in hosts.items():
            self.assertEqual((host["gui"], host["qt"], host["networkOption"], host["priorBinaries"]),
                             ("offscreen", "5.15.2", False, []))
            self.assertEqual(len(host["executables"]), 8)
            for value in [host["summary"], host["archive"], host["table"], *host["executables"].values()]:
                check_sha(value)
            checks = host["checks"]
            self.assertEqual(checks["diagram"], {"en": 27, "ru": 27, "qt": host["qt"]})
            self.assertEqual((host["artifacts"], host["images"]), (122, 42) if key == "W08" else (112, 38))
            self.assertIs(checks["tools"]["unchangedRegistry"], True)
            self.assertEqual(checks["tools"]["projectFiles"], 0)
            self.assertIs(checks["other"]["classFilesWritten"], False)
            self.assertIs(checks["other"]["unchangedProjectDuringF1"], True)
            self.assertEqual(checks["startup"]["exe"], host["executables"]["NeuroModeler.exe"])
            for name, count in (("Portal", 7), ("Dispatcher", 11)):
                service = checks["startup"]["services"][name]
                self.assertEqual(service, dict(exe=host["executables"]["NeuroModeler" + name + ".exe"],
                                               keys=count, queries=4))
            for lang in ("ru", "en"):
                self.assertEqual(checks["tools"][lang], dict(actions=39, f1=65, modal=10, releasedChartMenus=11))
                self.assertEqual(checks["other"][lang], dict(f1=58, disabled=2, disabledHighlighted=0,
                                 favoritesReleased=True, menus=4, modalEditors=5, releasedManuals=6, unchangedLinks=True))
                start = checks["startup"]["desktop"][lang]
                self.assertEqual(start, hosts["W08"]["checks"]["startup"]["desktop"]["ru"])
                self.assertEqual(start["ticks"], {"CSNM": 3200, "IaF": 3200, "PGenerator": 3200})
                self.assertEqual((start["queries"], start["keys"]), (4, 15))
                for name, count, shots in [("design", 390, 2), ("gui", 158, 7), ("window", 220, 3), ("component", 63, 7)]:
                    result = checks[name][lang]
                    self.assertEqual((result["checks"], result["screens"]), (count, shots))
                    check_sha(result["logSha256"])
                run = checks["console"][lang]
                self.assertEqual(run, hosts["W08"]["checks"]["console"]["ru"])
                self.assertEqual((run["ticks"], run["events"]),
                                 (3200, {"CSNM": [817, 2417], "IaF": [820, 2420], "PGenerator": []}))
            self.assertEqual("chromium" in checks, key == "W08")
        browser = hosts["W08"]["checks"]["chromium"]
        self.assertEqual((browser["status"], browser["guideSha256"]), ("passed", "c4ad45928e68c045c6aca0b0c06ca4e85d53f177d118ebf3bd8a9a914fad72ab"))
        self.assertEqual((browser["headings"], len(browser["figures"]), browser["uniqueKeys"]), (395, 10, 45))
