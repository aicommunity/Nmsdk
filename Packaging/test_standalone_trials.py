"""Replay checks for the two private standalone trials. No setup or network access."""
import json
from pathlib import Path
import tempfile
import unittest

from accept_standalone import measured_output
from layout import digest, document, sha
import standalone

DOCS = Path(__file__).resolve().parents[1]/"Docs"/"ResearchPortal"
ROW = json.loads((DOCS/"StandaloneEvidence.json").read_bytes())
SIGNAL = "ab589ba1f938f4393b8def99c46b6e0f7b78277222372545a49e087562bfc5a0"
PROBE = "dc9d430ffe4dc61d299829a073bb8b5fdf6218d879272cefbcfea228610d750a"


class StandaloneTrials(unittest.TestCase):
    def test_partial_media(self):
        self.assertTrue(ROW["localTest"])
        for flag in ("cleanSystem", "accepted", "releaseAuthorized"):
            self.assertIs(ROW[flag], False)
        self.assertEqual(set(ROW["packages"]), {"windows","linux"})
        self.assertEqual(ROW["packages"]["windows"]["parts"]["examples"],
                         ROW["packages"]["linux"]["parts"]["examples"])
        for os, pack in ROW["packages"].items():
            self.assertEqual(standalone.FULL[pack["fullSha256"]],
                             (pack["target"], pack["version"], pack["sourceLayoutSha256"]))
            self.assertTrue(pack["localTest"] and pack["partial"] and not pack["inspectOnly"])
            self.assertIs(pack["releaseAuthorized"], False)
            self.assertEqual(pack["musclesLF"], standalone.MUSCLE_PIN)
            self.assertEqual(pack["examples"], dict(included=340, historical=379, missing=["MC0-RCN"]))
            self.assertEqual(set(pack["parts"]), set(standalone.PARTS))
            self.assertEqual(pack["counts"]["examples"],1974)
            self.assertEqual(sum(pack["counts"].values()), 2409 if os=="windows" else 2453)
            for name,part in pack["parts"].items():
                self.assertEqual(part["path"], "payload/"+name+".zip")
                self.assertTrue(sha(part["sha256"]) and part["size"]>0)

    def test_install_run_check_remove(self):
        excluded = ["portal","dispatcher","compute","developer-gui","developer-console","developer-compute"]
        calls = ([("verify",0),("install",0)] + [("excluded-"+name,65) for name in excluded] +
                 [(op,0) for op in ("check00","run00","check01","run01","check","remove")])
        for os,pack in ROW["packages"].items():
            trial = ROW["trials"][os]
            run = trial["report"]
            self.assertEqual(digest(document(run)), trial["verifiedSha256"])
            self.assertEqual((run["target"],run["version"],run["archive"],run["layout"],run["setup"]),
                             (pack["target"],pack["version"],pack["Standalone"]["sha256"],
                              pack["layoutSha256"],pack["setup"]["sha256"]))
            self.assertEqual(run["projects"],pack["examples"]["included"])
            self.assertEqual(run["files"],sum(pack["counts"].values()))
            self.assertEqual(run["removed"],run["files"])
            self.assertTrue(run["preserved"] and not run["releaseAuthorized"] and not run["cleanSystem"])
            self.assertEqual([(k,code) for k,code,out,err in run["calls"] if sha(out) and sha(err)],calls)
            self.assertEqual(run["runs"]["00"],dict(pause=True,start=True,rows=0))
            signal = run["runs"]["01"]
            self.assertEqual((signal["rows"],signal["maxError"],signal["packed"]),(800,0,SIGNAL))
        self.assertEqual(ROW["trials"]["windows"]["report"]["runs"],ROW["trials"]["linux"]["report"]["runs"])

    def test_original_and_diagnostic_recordings(self):
        reference = json.loads((DOCS/"NetworkTrials.json").read_bytes())["nestedFig5"]
        for os in ROW["packages"]:
            check = ROW["muscles"][os]
            self.assertEqual(check["console"],reference[os]["binaries"]["console"])
            self.assertTrue(sha(check["reviewSha256"]))
            self.assertEqual(len(check["cases"]),8)
            series = []
            for name,row in check["cases"].items():
                self.assertEqual(row["code"],0)
                self.assertEqual(row["edges"],1 if name.startswith("00-") else 2)
                self.assertEqual(row["skipInterface"],int(name.endswith(("-save","-roundtrip"))))
                if name.startswith("00-") or name.endswith("-check"):
                    self.assertNotIn("series",row)
                else:
                    pin = SIGNAL if name.startswith("01-") else PROBE
                    self.assertEqual(row["series"],dict(rows=800,maxError=0,packed=pin))
                    series.append(pin)
            self.assertCountEqual(series,[PROBE,SIGNAL,SIGNAL])

    def test_corrected_profile_on_windows(self):
        proof = ROW["profileWindows"]
        earlier = ROW["initial"]["windows"]
        self.assertEqual(proof["version"],"0.0.0.16")
        self.assertTrue(sha(proof["reviewSha256"]))
        self.assertEqual((proof["importsChecked"],sum(proof["warnings"].values())),(40,90))
        self.assertTrue(proof["testOnly"] and not proof["distributionAuthorized"])
        self.assertEqual(proof["sourceChanges"],["App/LauncherProfile.h"])
        header=(DOCS.parents[1]/"App"/"LauncherProfile.h").read_bytes().replace(b"\r\n",b"\n")
        self.assertEqual(proof["header"],digest(header))
        self.assertEqual(proof["control"],earlier["control"])
        self.assertEqual(proof["guiPlugin"],earlier["externalDiagnosticPlugin"])
        self.assertEqual(proof["setup"],earlier["setup"])
        self.assertEqual(proof["earlier"],ROW["packages"]["windows"]["layoutSha256"])
        self.assertNotEqual(proof["earlier"],proof["layout"])
        self.assertEqual(set(proof["programs"]),{"NeuroModeler.exe","NeuroModelerConsole.exe"})
        self.assertTrue(all(sha(x) for x in [*proof["programs"].values(),proof["evidence"],
                                            proof["raw"],proof["sourceInventory"],proof["proof"]]))
        self.assertEqual((proof["publicInputs"],proof["exactSupport"],proof["programFiles"]),(395,46,443))
        self.assertEqual(proof["exactMirror"],proof["programFiles"]+4)
        self.assertEqual(proof["mirrorVerifiedAfterLaunches"],4)
        self.assertTrue(proof["oneDataDirectory"] and proof["isolatedSettings"] and proof["appRemoved"])
        self.assertEqual((proof["postRemovalData"],proof["postRemovalProjects"]),(455,29))
        expected = {"verify","install-plan","install-yes","check-before","gui","console","test-config",
                    "plain-config","check-after","remove-yes"}
        self.assertEqual(set(proof["operations"]),expected)
        self.assertTrue(all(r["exitCode"]==0 for r in proof["operations"].values()))
        self.assertTrue(proof["identicalOutputs"])
        for name,columns in (("PGenerator",3),("CSNM",5),("IaF",5)):
            signal=proof["series"][name]
            self.assertEqual(signal["rows"],3200)
            self.assertEqual(signal["maxAbsoluteErrors"],[0]*columns)
            self.assertEqual(signal["sha256"],earlier["guiDiagnostic"][name+".Output.txt"]["sha256"])
        self.assertEqual(proof["profileFiles"],dict(cache=1,logs=4,histories=2))
        self.assertEqual(proof["runtime"]["count"],proof["exactMirror"])
        self.assertTrue(proof["runtime"]["emptyRTlibs"] and sha(proof["runtime"]["treeSha256"]))

    def test_bad_trace(self):
        with tempfile.TemporaryDirectory() as work:
            p = Path(work)/"trace.txt"
            p.write_bytes(b"0 0\n"*799)
            with self.assertRaisesRegex(ValueError,"count"):
                measured_output(p,8)
            p.write_bytes(b"0 1.3850108584851307e-05\n"+b"1 0\n"*799)
            with self.assertRaisesRegex(ValueError,"tick 1$"):
                measured_output(p,8)

    def test_wizard_and_initial_limits(self):
        for os in ROW["packages"]:
            test = ROW["wizard"][os]["standalone"]
            self.assertTrue(test["fixture"] and test["wizard"])
            self.assertEqual((test["accepted"],test["rejected"]),(7,15))
            self.assertEqual(test["target"],ROW["packages"][os]["target"])
            first = ROW["initial"][os]
            self.assertEqual(first["projects"],338)
            self.assertNotEqual(first["archive"],ROW["trials"][os]["report"]["archive"])
        win,lin = ROW["initial"]["windows"],ROW["initial"]["linux"]
        self.assertFalse(win["ordinaryProfile"] or win["consoleCalculated"])
        self.assertEqual([win["exits"][k] for k in ("gui-native","gui-offscreen","console")],[2,0,65])
        self.assertEqual(len(win["addedFiles"]),3)
        self.assertTrue(win["installationRemoved"] and win["projectsPreserved"] and lin["privateDataPreserved"])
        self.assertEqual(lin["signals"]["trace"],lin["signals"]["reference"])
        self.assertEqual(lin["signals"]["trace"],win["control"])
        self.assertEqual(lin["signals"]["rows"],3200)
        self.assertEqual(len(win["guiDiagnostic"]),3)
        for series in win["guiDiagnostic"].values():
            self.assertEqual(series["rows"],3200)
            self.assertEqual(max(series["maxError"]),0)


if __name__=="__main__":
    unittest.main()
