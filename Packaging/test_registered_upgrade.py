"""Verify the saved Windows upgrade trial without installing or starting anything."""
import hashlib
import json
from pathlib import Path
import unittest


def report(name):
    folder = Path(__file__).resolve().parents[1] / "Docs" / "ResearchPortal"
    return json.loads((folder / (name + ".json")).read_bytes())


def digest(data):
    return hashlib.sha256(data).hexdigest()


class RegisteredUpgrade(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trial = report("RegisteredUpgrade")
        cls.old = report("InstalledLauncher")["os"]["windows"]
        cls.new = report("CoherentBuild")["systems"]["windows"]

    def test_scope_and_project_transfer(self):
        d = self.trial
        self.assertEqual(d["schema"], 1)
        self.assertEqual(d["legacy"], dict(
            name="Neuro Modeler", hive="HKLM", view=32, version="1.2.2.0",
            registrationUnchanged=True, programsUnchanged=True, sourceUnchanged=True,
            backupUnchanged=True, layout=[6, 8], imported=12, openedOriginal=False,
            oldApplicationRun=False))
        self.assertEqual([x["files"] for x in d["source"]], [2616, 2634])
        for key in ("cleanSystem", "independentReview", "releaseAuthorized"):
            self.assertIs(d[key], False)
        self.assertEqual([x["label"] for x in d["configs"]],
                         ["04-before-1", "04-before-2", "09-after-1", "09-after-2"])
        for config in d["configs"]:
            self.assertTrue(config["valid"])
            self.assertEqual((config["code"], config["errors"], config["warnings"]),
                             (2, 0, ["Description.rtf"]))

    def test_switches_match_both_full_editions(self):
        d = self.trial
        pins = [self.old["media"]["Full"]["layout"], self.new["componentLayout"]]
        active = [self.old["cases"]["Windows"]["Full"]["activation"],
                  "86026da57abaa498314fba7a6204647ac2af00b758e3425fe716d5ed24fa7a46d"]
        versions = ["0.0.0.20", "0.0.0.21"]
        choices = "designer,console,examples,course,publications,control,compute,developer"

        def verify(row, index, op, status, previous):
            self.assertTrue(row["ok"] and row["testPackage"] and row["developer"] and row["portal"])
            self.assertEqual((row["operation"], row["status"], row["previous"], row["version"]),
                             (op, status, versions[previous], versions[index]))
            self.assertEqual((row["pin"], row["activation"]), (pins[index], active[index]))
            self.assertEqual(row["target"], "win-x64-qt5")
            self.assertEqual(row["mode"], "full" if op == "update" else "installed")
            self.assertEqual((row["installed"], row["requested"], row["automatic"]),
                             (choices, choices, ""))
            self.assertEqual((row["files"], row["downloadBytes"]), (self.new["componentFiles"], 0))

        verify(d["previous"], 0, "check", "done", 0)
        self.assertEqual([a["name"] for a in d["actions"]], ["08-update", "11-back", "13-return"])
        for i, action in enumerate(d["actions"]):
            target = 1 - i % 2
            op = "update" if target else "rollback"
            preview, apply, check = action["operations"]
            verify(preview, target, op, "plan", 1-target)
            verify(apply, target, op, "done", 1-target)
            verify(check, target, "check", "done", target)
            self.assertEqual(preview["fileBytes"], apply["fileBytes"])
            self.assertEqual(apply["fileBytes"], check["fileBytes"])
            prefix = f"NeuroModeler current 1\n{active[target]}\n{active[1-target]}\n".encode()
            self.assertEqual(action["protected"]["marker"],
                             digest(prefix + digest(prefix).encode() + b"\n"))
            self.assertEqual(action["protected"]["counts"],
                             dict(Workspace=0, Profile=33 if i == 0 else 39, Results=4))
        self.assertEqual(d["actions"][1]["protected"]["protected"],
                         d["actions"][2]["protected"]["protected"])

    def test_history_and_refusal_while_in_use(self):
        self.assertEqual(self.trial["busy"], {"code": 75, "error": "busy"})
        self.assertEqual(self.trial["historyValues"], [2, 5])
        rows = self.trial["course"]
        self.assertEqual([r["step"] for r in rows], ["01", "02", "03", "04"])
        self.assertTrue(rows[0]["unsavedWhileBusy"])
        self.assertEqual(len({(r["browser"], r["value"]) for r in rows}), 1)
        for row in rows:
            self.assertRegex(row["value"], r"^[0-9a-f]{64}$")
            self.assertEqual((row["count"], row["course"], row["errors"]), (2, True, []))

    def test_same_samples_on_different_binaries(self):
        before, after = self.trial["measurements"]
        projects = {"LIF-Neuron": (32, 26), "SpikingNeuron": (193, 93)}
        self.assertEqual(set(before), set(projects))
        self.assertEqual(set(after), set(projects))
        console = self.new["programs"]["Bin/Platform/Win/NeuroModelerConsole.exe"]
        for name, (channels, varying) in projects.items():
            first, last = before[name], after[name]
            self.assertEqual((first["version"], last["version"]), ("0.0.0.9", "0.0.0.21"))
            self.assertNotEqual(first["exe"], console)
            self.assertEqual(last["exe"], console)
            for key in ("trace", "metadata"):
                self.assertRegex(first[key], r"^[0-9a-f]{64}$")
                self.assertEqual(first[key], last[key])
            for row in (first, last):
                self.assertEqual((row["ticks"], row["hz"], row["channels"], row["varying"]),
                                 (800, 2000, channels, varying))

    def test_personal_copy_and_cross_platform_recovery(self):
        root = Path(__file__).resolve().parents[1]
        sources = self.trial["launcherSourceLf"]
        self.assertEqual(set(sources), {"Packaging/Installer/Payload.cpp",
                                        "Packaging/Launcher/tests/launch.py"})
        for key, stamp in sources.items():
            self.assertEqual(digest((root / key).read_bytes().replace(b"\r\n", b"\n")), stamp, key)
        tests = self.trial["launcherTests"]
        for key, target, qt in [("windows", "win-x64-qt5", "5.15.2"),
                                ("linux", "linux-x64-qt6", "6.2.4")]:
            row = tests[key]
            self.assertEqual((row["target"], row["qt"], row["synthetic"]), (target, qt, True))
            self.assertEqual(row["checkCount"], 24)
            self.assertEqual(len(set(row["checks"])), row["checkCount"])
            self.assertIn("relocation rejects stale settings and preserves data with a fresh Runtime",
                          row["checks"])
        result = self.trial["relocation"]
        self.assertEqual(result["02-before-1"]["returncode"], 65)
        moved, original = result["15-moved"], result["16-original"]
        self.assertEqual((moved["returncode"], original["returncode"]), (65, 0))
        self.assertEqual(moved["exe"], original["exe"])
        self.assertEqual(moved["exe"], tests["windows"]["binaries"]["NeuroModelerLauncher.exe"])
        message = (b"NeuroModelerLauncher: Runtime INI differs from the expected settings for this "
                   b"data path. If moving data, keep the backup and copy personal data without "
                   b"Runtime to a new --data directory.\r\n")
        self.assertEqual(moved["err"], digest(message))
        self.assertEqual(moved["out"], digest(b""))


if __name__ == "__main__":
    unittest.main()
