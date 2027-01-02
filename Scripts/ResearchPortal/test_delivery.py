"""Cross-check the archived trials. These checks do not install software or grant release approval."""
from hashlib import sha256
from math import exp
import json
import struct
import unittest
import zlib

from inventory import json_object
from test_manual_evidence import DOC, check_sha

TARGETS = {"Win": ("win-x64-qt5", 2413, 2490), "L11": ("linux-x64-qt5", 2404, 2472),
           "L12": ("linux-x64-qt6", 2410, 2484)}
VERSIONS = ("0.0.0.1", "0.0.0.2", "0.0.0.3")


def pointer(slots):
    header = ("NeuroModeler current 1\n" + "\n".join(slots) + "\n").encode()
    return sha256(header + sha256(header).hexdigest().encode() + b"\n").hexdigest()


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((DOC / "DeliveryEvidence.json").read_bytes(), object_pairs_hook=json_object)

    def test_build_paths(self):
        p = self.data["publicPaths"]
        self.assertEqual((p["version"], p["config"], p["reference"]), ("0.0.0.9", "Release", "0.0.0.7"))
        check_sha(p["check"])
        for key in ("thirdPartyReviewed", "debugRecordsReviewed", "stageAccepted", "releaseAuthorized"):
            self.assertIs(p[key], False)
        self.assertEqual(set(p["prior"]), {"Win", "L12"})
        self.assertEqual(set(p["current"]), {"Win", "L12", "L12Base"})
        self.assertEqual(p["sharedAssets"], 2350)
        self.assertEqual(p["repeat"]["updatedChecks"], 9)
        self.assertEqual(p["repeat"]["changesInAuditedFiles"], 0)
        for group in (p["repeat"]["tests"], p["policy"]):
            self.assertEqual(len(set(group.values())), 2)
            for value in group.values():
                check_sha(value)
        reports = set()
        for version in ("prior", "current"):
            for name, row in p[version].items():
                check_sha(row["report"])
                self.assertNotIn(row["report"], reports)
                reports.add(row["report"])
                self.assertEqual(row["profile"], "standard" if name == "L12Base" else "developer")
                self.assertEqual(row["counts"]["image"], 6 if name == "L12Base" else 7)
                self.assertEqual(row["counts"]["library"], 16 if name == "Win" else 13)
                self.assertGreater(row["counts"]["object"], 700)
                self.assertTrue({"build", "source"}.issubset(row["roots"]))
                self.assertIs(row["clean"], version == "current")
                if version == "prior":
                    self.assertEqual(row["flagged"], dict(object=733, library=13, image=3)
                                     if name == "Win" else dict(object=34, library=2, image=3))
                    self.assertEqual(row["roots"], p["current"][name]["roots"])
                else:
                    check_sha(row["ctest"])
                    self.assertEqual(row["passed"], 6)
                    self.assertEqual(row["flagged"], {})

    def test_graphical_session_and_shutdown(self):
        desktop = self.data["desktop"]
        self.assertEqual(desktop["host"], "L11")
        self.assertEqual(desktop["version"], VERSIONS[2])
        self.assertEqual(desktop["archive"], self.data["packages"]["L11"][VERSIONS[2]]["Full"]["sha256"])
        self.assertEqual(desktop["humanObservations"], 0)
        for key in ("offscreen", "nativeWayland", "xvfb", "calculationChecked", "cleanSystemProven", "releaseAuthorized"):
            self.assertIs(desktop[key], False)
        for key in ("report", "measurements", "abnormalExitEvidence", "diagnosticScreenshot"):
            check_sha(desktop[key])
        small, large = desktop["scenarios"]
        for row in (small, large):
            self.assertEqual(row["renderer"], "Qt5 xcb via Xwayland")
            self.assertEqual((row["setupExit"], row["fig5Exit"]), (0, 0))
            self.assertEqual((row["linkedFiles"], row["projectFiles"], row["screenshots"]), (2404, 5, 11))
            self.assertEqual((row["outerRightGap"], row["leftMargin"]), (32, 204))
            for key in ("statusSha256", "hashesSha256", "designer", "fig5"):
                check_sha(row[key])
        self.assertEqual((small["screen"], small["cropped"], small["visibleToEdge"]), ([1600, 1000], True, 58))
        self.assertEqual((large["screen"], large["cropped"]), ([1920, 1080], False))
        self.assertNotEqual(small["fig5"], large["fig5"])
        fix = self.data["shutdown"]
        self.assertEqual(fix["log"], desktop["abnormalExitEvidence"])
        self.assertNotEqual(fix["source"], fix["prior"])
        self.assertIs(fix["forcedDisplayLossRetested"], False)
        self.assertIs(fix["installedInTestMedia"], False)
        linked = fix["linked"]
        for value in (fix["source"], fix["prior"], fix["isolated"], linked["linuxTests"], linked["windowsTests"]):
            check_sha(value)
        self.assertEqual(linked["modes"], ["shutdown", "detach", "return", "exit"])
        self.assertEqual(linked["before"], [0, 0, 42, 42])
        self.assertEqual(linked["after"], [0] * 4)
        self.assertEqual((linked["linuxFeedback"], linked["windowsFeedback"]), (4, 4))
        self.assertIs(linked["windowsExitTest"], False)

    def test_matrix_resize(self):
        row = self.data["matrixResize"]
        for name in ("source", "prior", "oldLog", "newLog", "standalone", "windows", "linux"):
            check_sha(row[name])
        self.assertNotEqual(row["prior"], row["source"])
        self.assertEqual(len(set(row["affectedUnits"])), 4)
        self.assertEqual((row["oldWarnings"], row["newWarnings"]), (5, 0))
        self.assertEqual(row["types"], ["double", "float", "int"])
        n = row["maxDimension"] + 1
        self.assertEqual(n, 9)
        self.assertEqual(row["shapes"], 2 * len(row["types"]) * n**4)
        self.assertEqual(row["cells"], 2 * len(row["types"]) * n**2 * sum(range(n))**2)
        self.assertEqual(row["widenings"], len(row["types"]) * (n-2)**2 * sum(range(n-1)))
        self.assertIs(row["ubsanPassed"], True)
        self.assertIs(row["largeSizesTested"], False)
        self.assertIs(row["installedInTestMedia"], False)

    def test_repacked_full(self):
        r = self.data["repacked"]
        self.assertEqual((r["version"], r["host"]), (self.data["publicPaths"]["version"], "L12"))
        self.assertEqual(len(set(r["builds"])), 2)
        for key in ("plan", "snapshot", "assets", "verify", "layout", "setup", "report", "externalPlugin"):
            check_sha(r[key])
        for item in r["builds"]:
            check_sha(item)
        for part in (r["Lite"], r["Full"], *r["parts"].values()):
            check_sha(part["sha256"])
            self.assertGreater(part["size"], 0)
        base, dev = r["parts"]["base"], r["parts"]["developer"]
        self.assertEqual(dev["requiresBase"], base["sha256"])
        self.assertGreater(r["Full"]["size"], base["size"] + dev["size"])
        self.assertLess(r["Lite"]["size"], base["size"])
        self.assertEqual(r["filesInstalled"], [2464, 2594])
        self.assertEqual(r["files"], r["filesInstalled"][1] + 1)
        steps = "verify install-plan install-yes base-check initial Fig5 Iris2022 calculate developer-plan " \
                "developer-yes developer-check registered missing pulse gui developer-gui reopen remove-plan remove-yes"
        self.assertEqual(r["checks"], [dict(name=s, code=int(s == "missing")) for s in steps.split()])
        self.assertEqual(r["control"], self.data["reference"])
        self.assertEqual(r["outputs"], self.data["installed"]["L12"]["outputs"])
        self.assertEqual(r["signals"], dict(CSNM=3200, IaF=3200, PGenerator=3200))
        self.assertEqual(r["exampleTicks"], 24)
        for key in ("reopened", "removed"):
            self.assertIs(r[key], True)
        for key in ("liteInstalled", "irisCalculated", "releaseAuthorized", "cleanSystemProven"):
            self.assertIs(r[key], False)

    def test_preflight(self):
        r = self.data["preflight"]
        trials = self.data["relink"]
        self.assertEqual(r["version"], trials["version"])
        for flag in ("released", "kitsCopied", "productsRun", "samplesRun"):
            self.assertIs(r[flag], False)
        w, linux = r["Win"], r["Linux"]
        for key in ("recipe", "msvc", "sdk"):
            self.assertEqual(w[key], trials["Win"][key])
        self.assertEqual(w["matched"], {"tools": 4, "system": 13})
        self.assertEqual((w["includeDirs"], w["includes"], w["tests"]), (6, 298, 5))
        for key in ("manifest", "producer"):
            self.assertEqual(linux[key], trials["Linux"][key])
        profile = DOC.parents[1] / "Packaging/Relink/Linux/Toolchain07.json"
        raw = profile.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), linux["profile"])
        spec = json.loads(raw, object_pairs_hook=json_object)
        self.assertEqual(spec["producerSha256"], linux["producer"])
        self.assertEqual(spec["manifest"], linux["manifest"])
        self.assertEqual(linux["headers"], len(spec["headers"]))
        self.assertEqual((spec["systemCount"], spec["systemHeaders"]), (369, linux["headerDigest"]))
        a, b = linux["hosts"]["L11"], linux["hosts"]["L12"]
        for row in (w, a, b):
            for key in ("report", "inspect", "probe"):
                check_sha(row[key])
        self.assertEqual((a["includes"], a["tests"]), (228, 3))
        self.assertEqual({k:v for k,v in a.items() if k != "report"},
                         {k:v for k,v in b.items() if k != "report"})

    def test_second_windows(self):
        data = self.data
        w = data["secondWindows"]
        self.assertEqual((w["host"], w["qt"], w["version"]), ("W08", "5.15.2", data["publicPaths"]["version"]))
        self.assertEqual((w["records"], w["passed"]), (17, 6))
        self.assertIs(w["installed"], False)
        self.assertIs(w["releaseAuthorized"], False)
        paths = w["paths"]
        self.assertIs(paths["clean"], True)
        self.assertEqual(paths["flagged"], {})
        self.assertEqual(paths["counts"], data["publicPaths"]["current"]["Win"]["counts"])
        symbols = w["symbols"]
        self.assertEqual(symbols["programs"]["pdb"], {"absent": 7})
        for role, count in (("runtimeDlls", 74), ("portalDlls", 5)):
            self.assertEqual(symbols[role]["pdb"]["absolute"], count)
            self.assertEqual(sum(symbols[role]["pdb"].values()), symbols[role]["files"])
        probe = w["preflight"]
        for value in (w["summary"], w["ctest"], probe["summary"], probe["report"]):
            check_sha(value)
        self.assertEqual(probe["required"], data["preflight"]["Win"]["msvc"])
        self.assertEqual(probe["recipe"], data["preflight"]["Win"]["recipe"])
        self.assertEqual(probe["version"], data["preflight"]["version"])
        self.assertNotEqual(probe["found"], probe["required"])
        self.assertEqual((probe["exit"], probe["status"]), (1, "refused"))
        self.assertEqual(probe["matched"], {"tools": 2, "system": 13})
        self.assertEqual(sorted(probe["different"]), ["cl.exe", "link.exe"])
        self.assertIs(probe["compiled"], False)
        self.assertIs(probe["started"], False)

    def test_single_archive(self):
        r, prior = self.data["singleArchive"], self.data["portable"]
        self.assertEqual((r["version"], r["core"], r["host"]), (prior["version"], prior["core"], "L12"))
        self.assertEqual(r["full"], prior["approved"]["Full.zip"])
        self.assertEqual(r["layout"], prior["approved"]["layout.json"])
        self.assertEqual(r["start"], prior["full"]["wrapper"])
        profile = DOC.parents[1] / "Packaging/LinuxFull/Profile04.json"
        self.assertEqual(sha256(profile.read_bytes()).hexdigest(), r["profile"])
        spec = json.loads(profile.read_bytes(), object_pairs_hook=json_object)
        self.assertEqual(r["libraries"], len(spec["libraries"]))
        self.assertEqual(r["medium"], len(spec["media"]) + r["libraries"] + 1)
        self.assertEqual(r["medium"], 36)
        self.assertEqual(r["rejected"], [4, 4])
        check_sha(r["trials"])
        check_sha(r["report"])
        steps = "isolation pin corrupt direct help verify plan refused install check-base version-base copy-Fig5 " \
                "run-Fig5 post-base developer check-developer version-developer copy-Example01 run-Example01 " \
                "post-developer rollback remove"
        refusals = dict(corrupt=65, direct=127, refused=64)
        self.assertEqual(r["codes"], {key:refusals.get(key, 0) for key in steps.split()})
        for key in ("ticks", "outputs", "files", "removed"):
            self.assertEqual(r[key], prior["full"][key])
        self.assertEqual(sum(r["files"]), r["removed"])
        self.assertIs(r["desktopVerified"], False)
        self.assertIs(r["releaseAuthorized"], False)

    def test_linux_wizard_targets(self):
        w = self.data["wizardTargets"]
        check_sha(w["source"])
        self.assertIs(w["syntheticMedia"], True)
        self.assertIs(w["offscreen"], True)
        self.assertIs(w["oldMediaChanged"], False)
        for host, version in (("L11", "5.15.3"), ("L12", "6.2.4")):
            row = w["hosts"][host]
            self.assertEqual((row["qt"], row["selected"]), (version, TARGETS[host][0]))
            for key in ("manualSwitch", "returned"):
                self.assertIs(row[key], True)
            check_sha(row["setup"])
            check_sha(row["ctest"])

    def test_root_diagram(self):
        fit = self.data["diagramFit"]
        self.assertEqual((fit["host"], fit["version"]), ("L12", "0.0.0.10"))
        self.assertEqual((fit["matrixWarnings"], fit["profilePassed"]), (0, 6))
        for key in ("gui", "report", "archive", "images", "profile", "build"):
            check_sha(fit[key])
        for key in ("installed", "human", "nativeWayland"):
            self.assertIs(fit[key], False)
        self.assertEqual(set(fit["tests"]), {"Win", "L12"})
        for test in fit["tests"].values():
            check_sha(test["ctest"])
            self.assertEqual((test["observations"], test["processes"], test["files"]), (17, 2, 5))
            self.assertEqual(test["viewports"][1:], [1103, 1423, 1103])
            self.assertTrue(0 < test["scales"][0] < 1)
            self.assertEqual(test["scales"][1:], [1, 1, 1])
            self.assertEqual(test["manual"], [1.7, 1.7, 1, 1])
            self.assertTrue(all(0 <= delta <= 2.1 for delta in test["drift"]))
        self.assertEqual(len(fit["screens"]), 2)
        for old, row in zip(self.data["desktop"]["scenarios"], fit["screens"]):
            self.assertEqual(row["size"], old["screen"])
            self.assertEqual(row["window"], [row["size"][0] - 64, row["size"][1] - 60])
            self.assertEqual((row["exit"], row["styles"]), (0, 6))
            for key in ("status", "measurements", "frame"):
                check_sha(row[key])
            self.assertEqual(set(row["extraQt"]), {"libQt6Charts.so.6", "libQt6Core5Compat.so.6"})
            for h in row["extraQt"].values():
                check_sha(h)
            self.assertEqual(row["borders"], [174]*8)
            self.assertEqual(row["frame"], row["back"])
            initial, wide, small, back = row["scales"]
            self.assertTrue(0 < initial < small < wide == back == 1)
            a, b, c, d = row["centerX"]
            self.assertEqual((b-a, c-b, d-c), (420, 0, 420))
            self.assertTrue(464 < a-90 and d+90 < 464 + old["viewportWidth"])

    def test_desktop_full(self):
        import runpy
        r = self.data["desktopFull"]
        console = self.data["singleArchive"]
        for field in ("version", "host", "core", "layout"):
            self.assertEqual(console[field], r[field])
        self.assertEqual((r["display"], r["releaseAuthorized"]), ("Xwayland", False))
        tools = runpy.run_path(str(DOC.parents[1] / "Packaging/LinuxFull/prepare.py"))
        p, refs, _ = tools["recipe"]()
        desktop, files, script, _ = tools["desktop_recipe"](p, refs)
        self.assertEqual((tools["DESKTOP"], desktop["layout"], sha256(script).hexdigest()),
                         (r["profile"], r["layout"], r["start"]))
        self.assertEqual(len(files), r["total"])
        self.assertEqual(len(files), console["medium"] + r["libraries"] + 2)
        self.assertEqual(len(desktop["libraries"]), r["libraries"])
        self.assertEqual(sum(row["size"] for row in desktop["libraries"].values()), r["addedBytes"])
        self.assertEqual((r["total"], r["libraries"], r["addedBytes"]), (57, 19, 1475040))
        self.assertEqual((r["consoleRejected"], r["preparationRejected"]), (4, 10))
        self.assertEqual(set(r["inputs"]), {"Interface.xml", "Model_00.xml", "Parameters_00.xml",
                                           "README.md", "project.ini"})
        for value in (r["checks"], *r["verified"].values(), *r["inputs"].values()):
            check_sha(value)
        self.assertEqual([a["case"] for a in r["trials"]], ["case05", "case06", "case01"])
        for i, a in enumerate(r["trials"]):
            self.assertEqual(a["checked"], [2464] * 3)
            self.assertEqual(a["fontWarning"], [i == 0] * 2)
            self.assertGreaterEqual(a["frameCount"], 11)
            self.assertIs(a["releaseAuthorized"], False)
            check_sha(a["report"])
            check_sha(a["trial"])
        self.assertEqual(r["trials"][-1]["rejected"], {"argument": 64, "mode": 64, "display": 65,
                                                       "layout": 65, "loader": 65, "plugin": 65})

    def test_initial_size(self):
        d = self.data["initialSize"]
        self.assertNotEqual(d["rdkMerge"], self.data["diagramFit"]["rdkMerge"])
        self.assertRegex(d["rdkMerge"], "^[0-9a-f]{40}$")
        self.assertEqual(d["watchBounds"], [[110, 80, 1452, 724]] * 2)
        for val in (d["checks"], d["watch"], d["portable"]["sha256"]):
            check_sha(val)
        self.assertEqual((d["conditions"], d["human"]), (12, 0))
        c = d["cases"]
        self.assertEqual((len(c), d["portable"]["processes"]), (16, 16))
        self.assertEqual(sum(len(x["geometry"]) for x in c.values()), 20)
        for key in ("manualReopened", "savedGeometry", "legacyGeometry", "resetSame",
                    "smallScreenSame", "unchangedProjects"):
            self.assertIs(d["portable"][key], True)
        for key in ("large", "wide", "reserved"):
            width, height = c[key]["area"]
            self.assertGreaterEqual(width, 1600)
            self.assertEqual(c[key]["geometry"][0][2:], [1536, min(940, height - 60)])
            self.assertEqual(c[key]["scale"], 1)
        for key in ("small", "border", "dock", "previous", "previous-wide", "previous-small"):
            self.assertEqual(c[key]["geometry"][0][2:], [864, 548])
        for key in ("saved", "legacy", "previous-saved"):
            self.assertEqual(c[key]["geometry"][0], [172, 103, 1037, 656])
        self.assertEqual(c["manual"]["geometry"][1:] + c["repeat"]["geometry"],
                         [[127, 81, 1126, 719]] * 3)
        self.assertEqual(c["reset"]["geometry"][-1], c["previous-reset"]["geometry"][-1])
        for key, qt in (("Win", "5.15.2"), ("L12", "6.2.4")):
            h = d["hosts"][key]
            self.assertEqual((h["qt"], h["observations"], h["processes"]), (qt, 17, 2))
            check_sha(h["tests"])
            check_sha(h["build"])
        b = d["publicBuild"]
        self.assertEqual((b["version"], b["profilePassed"], b["testsPassed"]), ("0.0.0.11", 6, 3))
        for key in ("archive", "gui", "build", "profile", "tests"):
            check_sha(b[key])

    def test_desktop_update(self):
        r = self.data["desktopUpdate"]
        old, new = "0.0.0.4", "0.0.0.6"
        self.assertEqual((r["source"], r["display"], r["releaseAuthorized"]), ("Full", "Xwayland", False))
        self.assertEqual((r["libraries"], r["libraryBytes"]), (50, 65157320))
        self.assertEqual(r["setup"], self.data["portable"]["approved"]["NeuroModelerSetup"])
        self.assertEqual(r["versions"][old]["layout"], self.data["desktopFull"]["layout"])
        self.assertEqual(r["versions"][old]["full"], self.data["singleArchive"]["full"])
        repeat = self.data["repeat"][r["host"]]
        self.assertEqual(r["versions"][new]["full"], repeat["archive"])
        self.assertEqual(r["versions"][new]["layout"], repeat["pair"]["layoutSha256"])
        check_sha(r["verified"])
        check_sha(r["signals"])
        for edition, calls, checks, personal in (("base", 25, 15, 37), ("developer", 31, 17, 61)):
            row = r["cases"][edition]
            self.assertEqual(row["activeHistory"], [old, new, old, new])
            self.assertEqual((row["calls"], row["installerCalls"], row["busy"]), (calls, checks, 75))
            self.assertTrue(row["automated"])
            self.assertEqual(row["preserved"], personal)
            self.assertEqual(len(set(row["rejected"])), 9)
            # Both trials first installed the original base. The update retained the active edition.
            files = [r["versions"][old]["base"]]
            if edition == "developer":
                files.extend(v["base"] + v["developer"] for v in r["versions"].values())
            else:
                files.append(r["versions"][new]["base"])
            self.assertEqual(row["removed"], sum(files))
            self.assertEqual(len(set(row["gui"].values())), 2)
            for value in (row["report"], row["trial"], row["released"], *row["gui"].values()):
                check_sha(value)
            self.assertEqual(row["control"], self.data["reference"])
            self.assertEqual(row["repetitions"], 4)
            ticks = dict(repeat["signals"])
            if edition == "developer":
                ticks["Stimulus"] = repeat["developerTicks"]
            self.assertEqual(row["traceFiles"], len(ticks) * row["repetitions"])
            self.assertEqual(row["channels"], {k: {"ticks": n, "sha": repeat["outputs"][k]}
                                                for k, n in ticks.items()})

    def test_windows_full_vc143(self):
        r = self.data["windowsFull09"]
        linux = self.data["repacked"]
        dev = self.data["secondWindows"]
        self.assertEqual((r["host"], r["version"], r["scope"]), ("W08", "0.0.0.9", "local-test"))
        self.assertEqual(r["pair"]["version"], linux["version"])
        self.assertEqual((r["pair"]["target"], r["pair"]["layoutSha256"]), (TARGETS["Win"][0], r["layout"]))
        self.assertEqual(r["paths"]["developer"]["counts"], dev["paths"]["counts"])
        self.assertEqual(r["paths"]["standard"]["counts"], {"image": 6, "library": 16, "object": 728})
        self.assertEqual((r["profilePassed"], r["sourceCount"], r["snapshot"]["files"]), (6,4305,4305))
        self.assertEqual((r["runtimeFiles"], r["images"], r["system"], r["applicationPrograms"]), (101,102,43,8))
        for key in ("compare", "test", "plan", "verified", "layout", "archive", "programs", "windows",
                    "closure", "lock", "shape", "sourceLock", "evidence"):
            check_sha(r[key])
        check_sha(r["lite"]["sha256"])
        for entry in r["paths"].values():
            check_sha(entry["sha256"])
        vc = (DOC.parents[1] / "Packaging/VC143.json").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(r["vc143"], sha256(vc).hexdigest())
        self.assertEqual((r["files"],r["filesAndBytes"]["base"][0],r["filesAndBytes"]["developer"][0]),
                         (2493,2413,2492))
        self.assertEqual(r["removed"], sum(item[0] for item in r["filesAndBytes"].values()))
        self.assertEqual(r["commands"],linux["checks"])
        self.assertEqual(r["fullSteps"],len(r["commands"]))
        self.assertEqual(r["linux"],linux["report"])
        self.assertEqual(r["control"], self.data["reference"])
        self.assertEqual(r["signals"], linux["signals"])
        self.assertEqual(r["exampleTicks"], 24)
        expected = dict(r["signals"],Stimulus=24)
        self.assertEqual(len(r["preserved"]),len(expected))
        for name, count in expected.items():
            row = r["data"][name+".Output.txt"]
            self.assertEqual((row["rows"], row["linuxAndNormalizedWindows"]), (count,linux["outputs"][name]))
            self.assertIn(row["windowsConsoleAndGui"], r["preserved"].values())
        self.assertEqual([r["shapeSteps"][n] for n in ("original","changed","restored")], [0,8,0])
        for key in ("liteInstalled", "irisCalculated", "cleanSystemProven", "distributionAuthorized",
                    "fullComponentBuild"):
            self.assertIs(r[key], False)
        for key in ("compilerPreinstalled","courseRestored","reopened","offscreen"):
            self.assertIs(r[key], True)

    def test_watch_navigation(self):
        r = self.data["watchNavigation"]
        self.assertIs(r["automated"], True)
        self.assertIs(r["manual"], False)
        self.assertIs(r["clean"], False)
        for key in ("base", "rdk", "bin"):
            self.assertRegex(r[key], r"^[0-9a-f]{40}$")
        a, b = r["original"], r["x11"]
        self.assertEqual((a["version"], a["keyboardReturns"], b["host"]), ("0.0.0.11", 3, "L12"))
        self.assertEqual([x["screen"] for x in a["sessions"]], [[1600, 1000], [1920, 1080]])
        self.assertEqual([x["language"] for x in b["sessions"]], ["en", "ru"])
        for src, run in zip(a["sessions"], b["sessions"]):
            self.assertEqual((src["initialNodesVisible"], src["afterWatchClosed"]), (0, 4))
            self.assertEqual((src["margins"]["marginLeft"], src["margins"]["marginRight"]), (40, 41))
            self.assertEqual(run["screen"], "x".join(map(str, src["screen"])))
            self.assertEqual((run["watch"], run["scale"]), ([110, 80, 1452, 724], 1))
            self.assertEqual((run["switches"], len(set(run["watchXIDs"])), run["exitCode"]), (5, 3, 0))
            check_sha(src["firstImage"])
            for key in ("watchPixelSha256", "report", "manifest"):
                check_sha(run[key])
        w, l, g = r["windows"], r["linux"], r["guide"]
        self.assertEqual((w["qt"], w["passed"], w["browsers"]), (5, 10, ["chromium", "firefox"]))
        self.assertEqual(w["resources"], {"default": 40, "workspace": 40})
        self.assertEqual((l["qt"], l["passed"], l["profilePassed"], l["version"]), (6, 5, 6, "0.0.0.13"))
        self.assertEqual((g["pages"], g["sections"], g["figures"], g["bindings"]), (36, 395, 10, 244))
        self.assertEqual(g["sha256"], "dc5d82f28ee99c7f637c94cf71a0f92774db6395feb2c98291a8d358cc9d4c52")
        for group, keys in [(a, "report keyboard"), (b, "gui report"), (w, "ctest portal http"),
                            (l, "gui build ctest profile"), (g, "profile review audit")]:
            for key in keys.split():
                check_sha(group[key])

    def test_watch_help(self):
        r = self.data["watchNavigation"]
        h = r["contextHelp"]
        check_sha(h["report"])
        self.assertEqual(h["gui"], r["x11"]["gui"])
        self.assertEqual([(t["language"], t["selected"], t["firstHeading"]) for t in h["sessions"]],
                         [("ru","К Проектировщику","Создание вкладки наблюдения"),
                          ("en","Back to Designer","Creating a Watch Tab")])
        for item in h["sessions"]:
            self.assertEqual((item["topic"],item["unchangedFiles"],item["exitCode"]),
                             ("watch-window.html#tabs",5,0))
            for key in ("f1Active","watchRegainedFocus","f6Active"):
                self.assertIs(item[key], True)
            for key in ("menuSha256","guideImageSha256"):
                check_sha(item[key])
            check_sha(item["page"]["pin"])

    def test_windows_relink_transfer(self):
        r = self.data["windowsRelink09"]
        folder = DOC.parents[1] / "Packaging/Relink/Windows09"
        self.assertEqual((r["release"], r["producerHost"], r["consumerHost"]), ("0.0.0.9","W08","Win"))
        self.assertEqual(r["layout"], self.data["windowsFull09"]["layout"])
        self.assertEqual((r["kitFiles"],r["kitBytes"],r["runs"],r["checkedSamples"]), (374,2542619315,11,144))
        self.assertTrue(r["internalTestOnly"] and r["controlMatchesOriginal"])
        for flag in ("cleanSystemProven","distributionAuthorized","handsOn"):
            self.assertIs(r[flag],False)
        self.assertEqual(set(r["profile"]), {"kit.py","recipe.json","preflight.py","rebuild.py"})
        for name,value in r["profile"].items():
            self.assertEqual(sha256((folder/name).read_bytes()).hexdigest(),value)
        self.assertEqual(r["profile"]["recipe.json"],r["approval"])
        self.assertEqual(r["profile"]["rebuild.py"],r["driver"])
        recipe = json.loads((folder/"recipe.json").read_bytes(), object_pairs_hook=json_object)
        self.assertEqual((recipe["producer"]["msvc"],recipe["msvc"],recipe["sdk"]),
                         ("14.44.35207","14.52.37025","10.0.26100.0"))
        self.assertEqual((r["producer"],r["consumer"],r["sdk"]),
                         (recipe["producer"]["msvc"],recipe["msvc"],recipe["sdk"]))
        self.assertEqual(len(recipe["dependencies"]),373)
        for key in ("runtime","transfer","summary"):
            check_sha(r[key])
        self.assertEqual(len(r["pathFindings"]),6)
        for variant, level in (("control",.75),("half",.375)):
            check_sha(r["result"][variant])
            self.assertEqual(r["samples"][variant]["level"],level)
            self.assertEqual(set(r["builds"][variant]),set(recipe["targets"]))
            for app,row in r["builds"][variant].items():
                check_sha(row["binary"])
                check_sha(row["object"])
                self.assertEqual(row["inputs"],len(recipe["targets"][app]["inputs"]))
                self.assertIn(f"{variant}/build/{app}/Factory.cpp.obj",r["pathFindings"])
        self.assertNotEqual(r["samples"]["control"]["lf"],r["samples"]["half"]["lf"])

    def test_wayland_help_focus(self):
        r = self.data["wayland"]
        self.assertEqual((r["host"], r["qt"], r["screen"], r["physicalScale"]),
                         ("L12", "6.2.4", [1920, 1080], 1))
        self.assertTrue(r["native"] and r["automated"])
        self.assertFalse(r["physicalScreen"] or r["human"] or r["clean"] or r["accepted"])
        self.assertRegex(r["rdk"], r"^[0-9a-f]{40}$")
        a, b = r["original"], r["paired"]
        for group, fixed in ((a, False), (b, True), (r["geometry"], True), (r["current"], True)):
            for field in ("report", "manifest", "gui", "patch"):
                check_sha(group[field])
            self.assertEqual([x["scalePercent"] for x in group["sessions"]][:2], [100, 125])
            for s in group["sessions"]:
                self.assertEqual((s["guideParent"], s["buttonsRequiredAfterHelp"]),
                                 ("watch" if fixed else "designer", not fixed))
                self.assertIs(s["watchRestoredAfterHelp"], fixed)
                self.assertIs(s["firstF6AfterHelp"], fixed)
                self.assertEqual((s["exitCode"], s["projectFilesPreserved"]), (0, 5))
                for k in ("protocol", "manifest", "summary", "closedHelp", "finalImage"):
                    check_sha(s[k])
        for before, after in zip(a["sessions"], b["sessions"]):
            self.assertEqual((before["watch"], before["designer"]), (after["watch"], after["designer"]))
            self.assertEqual((before["geometryWarnings"], after["geometryWarnings"]), (1, 1))
        self.assertEqual(len({r[k]["gui"] for k in ("original", "paired", "geometry", "current")}), 4)
        self.assertEqual(r["sameFramesBelowPanel"], 12)
        check_sha(r["pixels"])
        for group in (r["geometry"], r["current"]):
            self.assertTrue(all(x["geometryWarnings"] == 0 for x in group["sessions"]))
        self.assertEqual([(x["designer"], x["watch"]) for x in b["sessions"]],
                         [(x["designer"], x["watch"]) for x in r["geometry"]["sessions"]])
        self.assertEqual(len(r["inputHashes"]), 4)
        for h in r["inputHashes"].values():
            check_sha(h)

    def test_scaled_designer(self):
        r = self.data["wayland"]
        first, current = r["original"]["sessions"], r["current"]["sessions"]
        self.assertEqual(first[0]["designer"], current[0]["designer"])
        self.assertGreater(current[1]["designer"][0], first[1]["designer"][0])
        self.assertEqual(first[1]["watch"], current[1]["watch"])
        self.assertEqual(r["initialSizeCases"], 20)
        self.assertEqual(r["windows"]["tests"], 10)
        for key in ("build", "ctest", "assets"):
            check_sha(r["windows"][key])
        self.assertEqual([x["scalePercent"] for x in current], [100, 125, 150])
        self.assertEqual(r["requested"], [[1542, 973], [1845, 1038], [1830, 1023]])
        bounds = r["blueBounds"]["rows"]
        self.assertEqual([(x["width"], x["height"]) for x in bounds],
                         [(1022, 236), (1022, 236), (490, 113), (1278, 294), (590, 136), (1203, 277)])
        for i, row in enumerate(bounds):
            left, top, right, bottom = row["bounds"]
            check_sha(row["frameHash"])
            self.assertEqual((row["width"], row["height"]), (right-left+1, bottom-top+1))
            if i % 2:
                self.assertEqual(row["frameHash"], current[i // 2]["finalImage"])
        w = r["windows"]["isolated"]
        self.assertEqual(w["runs"], 36)
        for key in ("trial", "control", "revised", "verified"):
            check_sha(w[key])
        self.assertNotEqual(w["control"], w["revised"])
        cases = {x["key"]: x for x in w["actual"]}
        for key in ("below", "saved", "legacy", "manual", "repeat", "reset"):
            self.assertEqual(cases["old-" + key]["window"], cases["new-" + key]["window"])
        self.assertEqual(cases["new-repeat"]["window"], [127, 81, 1126, 719])
        for scale, size in ((125, [1472, 764]), (150, [1216, 620])):
            after = cases["new-factor" + str(scale)]
            before = cases["old-factor" + str(scale)]
            self.assertEqual((before["scale"], after["scale"]), (scale / 100, scale / 100))
            self.assertEqual(after["window"][2:], size)
            self.assertGreater(after["zoom"], before["zoom"])

    def test_installed_sdk(self):
        proof = self.data["installedSdk"]
        for field in ("cleanSystem", "releaseAuthorized", "humanTrial"):
            self.assertIs(proof[field], False)
        for field in ("compilerPreinstalled", "externalOffscreen"):
            self.assertIs(proof[field], True)
        check_sha(proof["recovery"])
        for os, target, version, base, total, members, reused, blocks, size in (
            ("Win", "win-x64-qt5", "0.0.0.9", 2413, 2503, 373, 58, 7, 2542609055),
            ("Linux", "linux-x64-qt6", "0.0.0.7", 2464, 2599, 361, 86, 1, 234636876)
        ):
            row = proof[os]
            self.assertEqual((row["base"], row["total"], row["runs"], row["samples"]), (base, total, 11, 144))
            self.assertEqual(row["fileCount"], 135 if os == "Win" else 129)
            self.assertEqual(set(row["builds"]), {"control", "half"})
            for value in [row["summary"], row["manifest"], row["runtime"], *row["builds"].values()]:
                check_sha(value)
            media = proof["media"][os]
            self.assertTrue(media["localTest"])
            self.assertFalse(media["releaseAuthorized"])
            self.assertEqual((media["target"], media["version"]), (target, version))
            self.assertEqual((media["members"], media["fromInstallation"], media["blocks"], media["unpackedBytes"]),
                             (members, reused, blocks, size))
            self.assertNotEqual(media["originalLayout"], media["layoutSha256"])
            if os == "Win":
                self.assertEqual(media["originalLayout"], self.data["windowsRelink09"]["layout"])
            repeat = proof["repack"]["Packed" + os]
            self.assertEqual(set(repeat), {"layout.json", "Full.zip", "Lite.zip", "base.zip", "developer.zip"})
            self.assertEqual(repeat["layout.json"][1], media["layoutSha256"])
            for part in ("Full", "Lite", "base", "developer"):
                entry = media[part] if part in media else media["parts"][part]
                check_sha(entry["sha256"])
                self.assertEqual(repeat[part + ".zip"], [entry["size"], entry["sha256"]])
            self.assertEqual(media["parts"]["developer"]["requiresBase"], media["parts"]["base"]["sha256"])
            self.assertGreater(media["Full"]["size"], media["Lite"]["size"] +
                               sum(item["size"] for item in media["parts"].values()))

    def test_setup_platform_switching(self):
        item = self.data["linuxHostSetup"]
        self.assertFalse(any(item[k] for k in ("releaseAuthorized", "cleanSystem", "physicalScreen", "externalHttps")))
        self.assertEqual(item["invalid"], {"value": 7, "rc": 1})
        # The older host media keep their own source pins. Component selection
        # changed Linux.cpp, so require a separate replay on the current code.
        replay = json.loads((DOC / "ComponentEvidence.json").read_bytes(),
                            object_pairs_hook=json_object)["linuxHostReplay"]
        self.assertEqual(replay["previousSources"], item["sources"])
        self.assertEqual(set(replay["sources"]), set(item["sources"]))
        self.assertEqual(replay["invalid"], item["invalid"])
        self.assertEqual(set(replay["ui"]), set(item["ui"]))
        for path, digest in replay["sources"].items():
            self.assertIn(path, ("Packaging/Installer/Wizard.cmake", "Packaging/Installer/Wizard/Linux.cpp"))
            raw = (DOC.parents[1] / path).read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(sha256(raw).hexdigest(), digest)
        self.assertEqual(len(item["sources"]), 2)
        for label, sequence in (("Default", [5, 6, 5]), ("Qt5", [6, 5, 6]), ("Qt6", [6, 5, 6])):
            trial = item["ui"][label]
            current = replay["ui"][label]
            self.assertEqual(current["sequence"], sequence)
            self.assertEqual((current["checked"], current["test"]), (17, "InstallCore.Wizard"))
            self.assertEqual(current["hostQt"], 6 if label=="Qt6" else 5)
            self.assertEqual(current["result"], trial["result"])
            check_sha(current["log"])
            self.assertEqual(trial["sequence"], sequence)
            self.assertEqual((trial["test"], trial["checked"]), ("InstallCore.Wizard", 17))
            check_sha(trial["log"])
            check_sha(trial["result"])
        self.assertEqual(item["ui"]["Qt5"]["result"], item["ui"]["Qt6"]["result"])
        self.assertNotEqual(item["ui"]["Default"]["result"], item["ui"]["Qt6"]["result"])

    def test_standalone_lite_linux(self):
        item = self.data["linuxHostSetup"]
        reference = self.data["installedSdk"]["media"]["Linux"]
        self.assertEqual(item["target"], reference["target"])
        self.assertEqual(item["parts"], reference["parts"])
        check_sha(item["pairLog"])
        self.assertEqual(len({reference["layoutSha256"], item["Console"]["layoutSha256"],
                              item["Wizard"]["layoutSha256"]}), 3)
        for label, variant in (("Console", "console"), ("Wizard", "wizard-qt5")):
            row = item[label]
            self.assertEqual(row["installer"]["variant"], variant)
            for k in ("summary", "trace", "layoutSha256", "launcherPair"):
                check_sha(row[k])
            for k in ("Lite", "Full", "installer"):
                self.assertGreater(row[k]["size"], 0)
                check_sha(row[k]["sha256"])
            self.assertEqual(row["files"], [2464, 2599, 2464])
            self.assertTrue(row["standalone"] and row["loopback"] and row["programUnchanged"])
            self.assertEqual(row["supportFromBase"], {})
            self.assertEqual(row["roles"], ["console", "developer-console", "console"])
            self.assertEqual(row["exit"], [0, 0, 0])
            self.assertEqual(row["versions"], ["NeuroModelerConsole 0.0.0.7"] * 3)
            self.assertEqual(bool(row["setupQt"]), label == "Wizard")
            self.assertTrue(all(name.startswith("libQt5") for name in row["setupQt"]))
            self.assertEqual(row["operations"], self.data["installedSdk"]["LiteLinux"]["operations"])

    def test_offline_full_linux(self):
        trial = self.data["linuxHostFull"]
        media = self.data["linuxHostSetup"]
        self.assertEqual((trial["host"], trial["os"], trial["version"], trial["interface"]),
                         ("L11", "Ubuntu 22.04.5 LTS", "0.0.0.7", "cli"))
        self.assertEqual(trial["target"], media["target"])
        for field in ("cleanSystem", "network", "physicalScreen", "releaseAuthorized"):
            self.assertIs(trial[field], False)
        self.assertEqual(trial["librarySource"], "Runtime")
        self.assertEqual(set(trial["qt6"]), {"libQt6Core.so.6", "libQt6SerialPort.so.6"})
        for h in trial["qt6"].values():
            check_sha(h)
        expected = dict.fromkeys(("verify", "plan", "install", "baseCheck", "developer", "developerCheck",
                                  "rollback", "rollbackCheck", "finalCheck", "remove"), 0)
        expected["unconfirmed"] = 64
        reports = {trial["summary"]}
        self.assertEqual(set(trial["editions"]), {"Console", "Wizard"})
        for label, row in trial["editions"].items():
            original = media[label]
            self.assertEqual((row["full"], row["layout"], row["setup"], row["setupQt"]),
                             (original["Full"]["sha256"], original["layoutSha256"],
                              original["installer"]["sha256"], original["setupQt"]))
            self.assertEqual(row["operations"], expected)
            self.assertEqual(row["downloadBytes"], 0)
            for name in ("roles", "versions", "files"):
                self.assertEqual(row[name], original[name])
            self.assertEqual(row["exit"], [0] * 9)
            self.assertEqual(row["traces"], [trial["fig5"]["trace"]] * 3)
            base, developer, rollback = row["consoles"]
            self.assertEqual(base, rollback)
            self.assertNotEqual(base, developer)
            self.assertEqual(row["consoles"], trial["editions"]["Console"]["consoles"])
            for h in (base, developer):
                check_sha(h)
            for field in ("firstCheckAndRemoval", "personalDataPreserved", "projectsPreserved",
                          "programUnchanged", "mediaUnchanged"):
                self.assertIs(row[field], True)
            self.assertEqual((row["removed"], row["retained"]), (sum(row["files"][:2]), 0))
            for field in ("verified", "commands", "audit", "interrupted"):
                self.assertNotIn(row[field], reports)
                reports.add(row[field])
        for h in reports:
            check_sha(h)
        self.assertEqual(trial["calculated"], sum(len(r["traces"]) for r in trial["editions"].values()))

    def test_offline_full_fig5(self):
        trial = self.data["linuxHostFull"]["fig5"]
        archive = (DOC.parents[1] / "Bin/Configs/NeuronLab/References/Fig5.dat").read_bytes()
        self.assertEqual(sha256(archive).hexdigest(), trial["referenceFile"])
        raw = zlib.decompress(archive[4:])
        self.assertEqual(sha256(raw).hexdigest(), self.data["reference"])
        self.assertEqual((trial["rows"], trial["columns"], trial["hz"]), (3200, 9, 8000))
        self.assertEqual((len(raw), int.from_bytes(archive[:4], "big")), (3200 * 72,) * 2)
        rows = list(struct.iter_unpack("<9d", raw))
        self.assertEqual(trial["recorded"], [0, 2, 3, 4, 5, 6, 7, 8])
        self.assertEqual(trial["csnm"], [i for i, row in enumerate(rows) if row[3]])
        self.assertEqual(trial["iaf"], [i for i, row in enumerate(rows) if row[6]])
        # Reconstruct the Linux Recorder files at their actual decimal precision.
        outputs = {}
        for name, first, last in (("CSNM", 2, 5), ("IaF", 5, 8), ("PGenerator", 8, 9)):
            text = "".join(f"{i:08d} {row[0]:.17g} \t" + "".join(f"{v:.17g}\t\t" for v in row[first:last])
                           + "\n" for i, row in enumerate(rows))
            outputs[name] = sha256(text.encode("ascii")).hexdigest()
            self.assertEqual(outputs[name], self.data["endings"][name]["raw"])
        self.assertEqual(outputs, trial["outputs"])
        # t1 is absent in all three text files. Check each way of recovering it.
        hz = trial["hz"]
        calculated, archived = sha256(), sha256()
        differences = {}
        for tick, (t0, t1, *values) in enumerate(rows):
            self.assertEqual(t0, tick / hz)
            self.assertEqual(t1, t0 + 1 / hz)
            end = (tick + 1) / hz
            if t1 != end:
                differences[tick] = abs(t1 - end)
            calculated.update(struct.pack("<9d", t0, end, *values))
            archived.update(struct.pack("<9d", t0, t0 + 1 / hz, *values))
        self.assertEqual(trial["differences"], [0, len(differences)] + [0] * 7)
        self.assertEqual(trial["firstClockDifference"], min(differences))
        self.assertEqual(trial["maxError"], max(differences.values()))
        self.assertEqual(trial["trace"], calculated.hexdigest())
        self.assertEqual(trial["archiveClockTrace"], archived.hexdigest())
        self.assertEqual(trial["archiveClockTrace"], self.data["reference"])

    def test_lite_linux_setup_dependencies(self):
        row = self.data["installedSdk"]["LiteLinux"]
        self.assertIs(row["standalone"], False)
        self.assertIs(row["loopback"], True)
        self.assertEqual((row["exit"], row["diagnostic"]), (127, "libQt6Widgets.so.6"))
        self.assertEqual(set(row["supplied"]), {"libQt6Core.so.6", "libQt6DBus.so.6", "libQt6Gui.so.6",
                                               "libQt6Widgets.so.6", "libb2.so.1"})
        for value in [row["first"], row["summary"], row["trace"], *row["supplied"].values()]:
            check_sha(value)
        self.assertEqual(row["files"], [2464, 2599, 2464])
        expected = dict.fromkeys(("plan", "base", "baseRead", "developer", "all", "previous",
                                  "developerRead", "rollbackRead", "allRemoved"), 0)
        expected.update(noConfirmation=64, length=65, corrupt=65, unknownRoot=69, missingIssuer=69,
                        hostname=69, removedRoot=69)
        self.assertEqual(row["operations"], expected)

    def test_trial_media(self):
        d = self.data
        self.assertEqual(d["scope"], ["14.01", "14.02", "14.03"])
        self.assertEqual(d["status"], "in-progress")
        for key in ("stageAccepted", "releaseAuthorized", "expertApproval"):
            self.assertIs(d[key], False)
        self.assertEqual(d["humanObservations"], 0)
        self.assertEqual(d["reference"], "a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e")
        packs = d["packages"]
        self.assertEqual(set(packs), set(TARGETS))
        ids = set()
        for series in packs.values():
            self.assertEqual(set(series), set(VERSIONS))
            for m in series.values():
                for h in (m["verified"], m["layoutSha256"], m["base"], m["developer"],
                          m["Full"]["sha256"], m["Lite"]["sha256"]):
                    check_sha(h)
                    self.assertNotIn(h, ids)
                    ids.add(h)
                self.assertGreater(m["Full"]["size"], m["Lite"]["size"])
                self.assertGreater(m["Lite"]["size"], 0)

    def test_installed_images(self):
        d = self.data
        self.assertEqual(set(d["installed"]), {"W08", "W15", *TARGETS})
        self.assertEqual(set(d["endings"]), {"Stimulus", "PGenerator", "CSNM", "IaF"})
        for host, r in d["installed"].items():
            remote = host in ("W08", "W15")
            platform = "Win" if remote else host
            version = VERSIONS[0 if remote else 2]
            target, base, addon = TARGETS[platform]
            pack = d["packages"][platform][version]
            p = r["pair"]
            self.assertEqual((p["version"], p["scope"], p["target"]), (version, "local-test", target))
            self.assertEqual(p["layoutSha256"], pack["layoutSha256"])
            self.assertEqual(r["archive"], pack["Full"]["sha256"])
            self.assertEqual((r["base-check"], r["developer-check"]), (base, addon))
            self.assertEqual(p.get("embedded", False), not remote)
            self.assertEqual("launcher" in p, remote)
            check_sha(p["setupSha256"])
            check_sha(r["report"])
            self.assertIs(r["removed"], True)
            self.assertEqual(r["signals"], dict(PGenerator=3200, CSNM=3200, IaF=3200))
            self.assertEqual(r["developerTicks"], 24)
            fmt = "crlf" if platform == "Win" else "raw"
            self.assertEqual(r["outputs"], {k:v[fmt] for k,v in d["endings"].items()})
            gui = platform != "Win"
            self.assertIs(r["designerReopened"], gui)
            self.assertEqual(r["calls"], 19 if gui else 16)
            if gui:
                check_sha(r["externalOffscreen"])

    def test_active_version_after_each_attempt(self):
        d = self.data
        self.assertEqual(set(d["upgrades"]), {"W08", "L12", "Win"})
        for host, r in d["upgrades"].items():
            check_sha(r["report"])
            platform = "Win" if host == "W08" else host
            _, base, addon = TARGETS[platform]
            old, new = VERSIONS[1:] if host == "Win" else VERSIONS[:2]
            a, b = r["media"]
            for media, version in ((a, old), (b, new)):
                m = d["packages"][platform][version]
                self.assertEqual(media["version"], version)
                self.assertEqual(media["mediaSha256"], m["Full"]["sha256"])
                self.assertEqual(media["layoutSha256"], m["layoutSha256"])
            original = a["layoutSha256"] + "b"
            first, second = a["layoutSha256"] + "d", b["layoutSha256"] + "d"
            current, previous = [second, first, original], [first, second, original]
            names = ["initial", "extend", "rejected", "upgrade", "back", "again"]
            self.assertEqual([s["name"] for s in r["states"]], names)
            states = [[original], [first, original], [first, original], current, previous, current]
            for state, order in zip(r["states"], states):
                self.assertEqual(state["currentSha256"], pointer(order))
                self.assertEqual(state["version"], new if order[0] == second else old)
                self.assertIs(state["developer"], order[0] != original)
                self.assertEqual(state["files"], base if order[0] == original else addon)
            self.assertEqual(r["attempts"], [dict(label=k, error=e, currentSha256=pointer(states[1]))
                                             for k,e in (("truncated", "changed"), ("blocked", "busy"))])
            self.assertEqual(r["refusals"], dict(truncated=65, blocked=75))
            self.assertIs(r["activeAfterRefusal"], True)
            self.assertEqual([r[k] for k in ("calls", "cutBytes", "retained", "removed")],
                             [41, 1, 33, base + 2 * addon])
            self.assertEqual(r["series"], ["before", "new", "restored", "returned"])
            self.assertEqual(r["rows"], [3200] * 4)
            self.assertEqual(r["pulseTicks"], [24] * 4)

    def test_reopening_does_not_repeat_experiment(self):
        d = self.data
        self.assertEqual(set(d["browser"]), {"Win", "L12"})
        for platform, r in d["browser"].items():
            p = d["installed"][platform]["pair"]
            self.assertEqual([r[k] for k in ("version", "setup", "pin")],
                             [p[k] for k in ("version", "setupSha256", "layoutSha256")])
            self.assertEqual(r["posts"], [["submit", "resume"], []])
            self.assertIs(r["paused"], True)
            self.assertIs(r["stopped"], True)
            self.assertEqual(r["workerExit"], 0 if platform == "Win" else None)
            for k in ("firstAnswer", "receipt", "report", "bundle", "finalQueue", "snapshot"):
                check_sha(r[k])
            self.assertEqual(r["firstAnswer"], r["secondAnswer"])
            self.assertEqual((r["ticks"], r["columns"], r["traceBytes"]), (3200, 9, 3200*9*8))
            self.assertEqual(r["maxAbs"], [0., 2.0**-54] + [0.] * 7)
            self.assertEqual(r["peakTicks"], [913, 924])
            self.assertEqual(r["peakMs"], [(i+1)/8 for i in r["peakTicks"]])
            self.assertEqual(r["trace"], "11c241ac9a77db662b52a97567887f9e600edad032de2a85b508b11292f5f17e")
        self.assertNotEqual(d["browser"]["Win"]["receipt"], d["browser"]["L12"]["receipt"])

    def test_shape_build_scope(self):
        examples = self.data["example"]
        self.assertEqual(set(examples), set(TARGETS))
        for key, row in examples.items():
            self.assertEqual(row["source"], examples["Win"]["source"])
            self.assertIs(row["networkIsolated"], key != "Win")
            self.assertIs(row["compilerPreinstalled"], True)
            check_sha(row["log"])
            self.assertEqual([row[k] for k in ("files", "signals", "samples", "invalid", "large")],
                             [18, 2720, 97, 14, 7])

    def test_private_course_build(self):
        r = self.data["privateBuild"]
        for flag in ("mediaOnly", "offlineTransfer", "userTrial"):
            self.assertIs(r[flag], False)
        self.assertEqual(set(r["hosts"]), {"Win", "L12"})
        for key, counts in [("Win", ("0.0.0.6", 325, 98, 3)), ("L12", ("0.0.0.4", 322, 92, 6))]:
            h = r["hosts"][key]
            self.assertEqual(tuple(h[k] for k in ("version", "classes", "headers", "changedReportsRejected")), counts)
            self.assertEqual((h["calls"], h["standardExit"]), (11, 1))
            self.assertIs(h["compilerPreinstalled"], True)
            self.assertIs(h["networkIsolated"], key == "L12")
            check_sha(h["report"])
            check_sha(h["bundle"])
        self.assertEqual(r["hosts"]["Win"]["linkInputs"], dict(bytes=2445452863, count=213))
        self.assertEqual([r["hosts"]["L12"][k]["count"] for k in ("objects", "archives")], [166, 11])
        self.assertEqual(r["amplitude"], 0.75)
        self.assertEqual(r["modes"], ["save", "console", "gui"])
        self.assertEqual(set(r["variants"]), {"control", "half"})
        self.assertEqual(r["matchedRows"], len(r["variants"]) * len(r["modes"]) * 24)
        self.assertEqual(len({v["headerLf"] for v in r["variants"].values()}), 2)
        for key, gain in (("control", 1), ("half", 0.5)):
            v = r["variants"][key]
            check_sha(v["headerLf"])
            high = [i for i in range(24) if 2 <= i % 8 < 5]
            level = gain * r["amplitude"]
            self.assertEqual((v["ticks"], v["high"], v["level"]), (24, high, level))
            lines = "".join(f"{i:08} {i/1000:.17g} \t{level if i in high else 0:g}\t\t\n"
                            for i in range(24)).encode("ascii")
            self.assertEqual(v["linuxSha256"], sha256(lines).hexdigest())
            self.assertEqual(v["windowsSha256"], sha256(lines.replace(b"\n", b"\r\n")).hexdigest())

    def test_pair_resume_offsets(self):
        r = self.data["resume"]
        ref = self.data["factory"]["hosts"]["L12"]
        self.assertEqual((r["version"], r["target"], r["core22"]), ("0.0.0.7", TARGETS["L12"][0], "3177"))
        self.assertEqual((r["network"], r["externalServer"]), ("loopback", False))
        for field in ("report", "transcript", "setup", "layout", "plan", "lite", "full", "start"):
            check_sha(r[field])
        for field in ("layout", "plan", "lite", "full"):
            self.assertNotEqual(r[field], ref[field])
        self.assertEqual((r["setupOnly"], r["withLibraries"]), (127, 0))
        self.assertEqual(r["installed"], [ref["base"]]*2 + [ref["withDeveloper"]]*2)
        self.assertEqual(r["outputs"], ref["installedGuiMatches"])
        self.assertEqual(r["controls"], dict(unknownRoot=69, hostname=69, missingIssuer=69, interrupted=69,
                                             length=65, corrupt=65, noConfirmation=64, removedRoot=69))
        self.assertEqual(set(r["parts"]), {"base", "developer"})
        for key, offset, total in (("base", 8388745, 265680551), ("developer", 4194331, 201376782)):
            part = r["parts"][key]
            self.assertEqual([part["bytes"], part["sha256"]], ref["parts"][key])
            self.assertEqual((part["bytes"], part["first"], part["remaining"]), (total, offset, total-offset))
            self.assertEqual(part["range"], f"bytes={offset}-")
            self.assertEqual(part["tls"], "TLSv1.3")
            self.assertIs(part["sameTag"], True)
            self.assertEqual(len(set(part["fragmentHashes"] + [part["sha256"]])), 3)
            for h in part["fragmentHashes"] + [part["sha256"]]:
                check_sha(h)
        for key, count in (("Win", 1), ("L12", 2)):
            s = r["suite"][key]
            check_sha(s["log"])
            self.assertEqual((s["passed"], s["skipped"]), (5+count, 2))
            self.assertEqual((s["loopback"], s["requests"]), (30*count, 59*count))
            self.assertEqual(s["testHttps"], 60 if key == "L12" else 0)
            self.assertEqual(s["codes"], {"0":10*count, "65":18*count, "69":2*count})

    def test_separate_course_factory(self):
        r = self.data["factory"]
        self.assertEqual((r["version"], r["exampleFiles"], r["profileEntries"]), ("0.0.0.7", 20, 195))
        self.assertEqual(set(r["source"]), {"Factory.cpp", "Factory.h"})
        self.assertEqual(r["windowsPassed"], [7, 8])
        self.assertEqual(len(set(r["windowsTestLogs"])), 2)
        for h in [r["assetReview"], *r["source"].values(), *r["windowsTestLogs"]]:
            check_sha(h)
        self.assertEqual(set(r["hosts"]), {"Win", "L12"})
        for key, row in r["hosts"].items():
            ref = self.data["repeat"]["W08" if key == "Win" else key]
            for field in ("plan", "layout", "verify", "full", "lite", "report"):
                check_sha(row[field])
            self.assertNotEqual(row["layout"], ref["pair"]["layoutSha256"])
            self.assertEqual(row["base"], ref["base-check"])
            self.assertEqual(row["withDeveloper"], ref["developer-check"] + 2)
            self.assertEqual(row["installedGuiMatches"], ref["outputs"])
            self.assertEqual(row["calls"], 19)
            self.assertIs(row["removed"], True)
            self.assertIs(row["cleanSystem"], False)
            self.assertIs(row["isolatedNetwork"], key == "L12")
            if key == "L12":
                check_sha(row["rejectedSystemFolder"])
                self.assertEqual(row["externalOffscreen"], ref["externalOffscreenSha256"])
            else:
                self.assertIsNone(row["externalOffscreen"])
            trial = row["example"]
            self.assertEqual(trial["codes"], [0, 8, 0])
            self.assertIs(trial["compilerPreinstalled"], True)
            self.assertIs(trial["restored"], True)
            self.assertIs(trial["fullComponentBuild"], False)
            for name in ("report", "original", "changed"):
                check_sha(trial[name])
            self.assertNotEqual(trial["original"], trial["changed"])
            for name in ("original", "changed"):
                self.assertEqual(trial[name], r["hosts"]["Win"]["example"][name])

    def test_isolated_relink(self):
        item = self.data["relink"]
        factory = self.data["factory"]
        self.assertEqual(item["version"], factory["version"])
        for flag in ("installedWithDeveloper", "releaseAuthorized", "independentUser"):
            self.assertIs(item[flag], False)
        self.assertIs(item["compilerPreinstalled"], True)
        self.assertEqual(item["personalHeader"], "NCoursePulse.h")
        self.assertEqual([item[k] for k in ("trialsPerHost", "signalsPerHost", "rowsPerHost", "standardExit")],
                         [11, 6, 144, 1])
        win, linux = item["Win"], item["Linux"]
        tools = DOC.parents[1] / "Packaging/Relink"
        for name, row, field in (("Windows/recipe.json", win, "recipe"), ("Windows/rebuild.py", win, "driver"),
                                 ("Linux/Approval07.json", linux, "approval")):
            self.assertEqual(sha256((tools / name).read_bytes()).hexdigest(), row[field])
        for node, row in (("Win", win), ("L12", linux)):
            self.assertEqual(factory["hosts"][node]["layout"], row["layout"])
            self.assertEqual(row["objects"], 169)
        self.assertEqual(win["full"], factory["hosts"]["Win"]["full"])
        self.assertEqual((win["files"], win["bytes"], win["libraries"]), (373, 2510190633, 34))
        self.assertEqual(win["pathStrings"], {"buildOrSource": 180, "userPrefix": 2})
        self.assertEqual([win[k] for k in ("wrapperLaunched", "readIsolation", "secondComputer")], [False]*3)
        self.assertEqual(set(win["hosts"]), {"W08", "W15"})
        recipe = json.loads((tools / "Windows/recipe.json").read_bytes(), object_pairs_hook=json_object)
        for key in ("sdk", "msvc", "layout"):
            self.assertEqual(recipe[key], win[key])
        for file, value in factory["source"].items():
            self.assertEqual(recipe["dependencies"]["course/" + file], value)
        for node, host in win["hosts"].items():
            self.assertNotIn(win["msvc"], host["compilers"])
            self.assertIs(host["compatible"], False)
            self.assertEqual(host["matches"]["compilerPairs"], 0)
            self.assertEqual(host["matches"]["systemLibraries"], 13 if node == "W08" else 1)
        approved = json.loads((tools / "Linux/Approval07.json").read_bytes(), object_pairs_hook=json_object)
        self.assertEqual((linux["files"], linux["bytes"], linux["libraries"], linux["shared"]),
                         (361, 234636876, 11, 73))
        self.assertEqual(linux["layout"], approved["releaseLayout"])
        self.assertEqual(linux["reference"], approved["reference"])
        self.assertEqual(linux["dependencyLayout"], self.data["repeat"]["L12"]["pair"]["layoutSha256"])
        self.assertEqual(linux["dependencyLayout"], approved["layout"])
        self.assertEqual(linux["offscreen"], factory["hosts"]["L12"]["externalOffscreen"])
        self.assertEqual(linux["pathStrings"], 17)
        self.assertIs(linux["systemQt6"], False)
        self.assertIs(linux["isolatedNetwork"], True)
        self.assertEqual(linux["imagesMatched"], 6)
        self.assertEqual(set(linux["variants"]), {"control", "half"})
        for key, row in linux["variants"].items():
            ref = self.data["privateBuild"]["variants"][key]
            self.assertEqual((row["highTicks"], row["level"], row["signalSha256"]),
                             (ref["high"], ref["level"], ref["linuxSha256"]))
            self.assertEqual(set(row["binary"]), set(approved["applications"]))
            for app, value in row["binary"].items():
                check_sha(value)
                self.assertEqual(value == approved["applications"][app]["reference"], key == "control")
        reports = [*win["buildReports"], *win["wrapperReports"], win["runtime"], win["summary"], win["hostSurvey"]]
        reports += [linux[k] for k in ("producer", "manifest", "controlBuild", "L12", "L11", "cleanup", "summary")]
        self.assertEqual(len(set(reports)), 14)
        for digest in reports:
            check_sha(digest)

    def test_trainer_diagnostics(self):
        item = self.data["trainerDiagnostics"]
        self.assertEqual(item["version"], "0.0.0.8")
        self.assertEqual(item["classTested"], "NSynapseTrainerStdpClassicDiscrete")
        self.assertEqual(item["callsSharingTrace"], 7)
        self.assertRegex(item["pulseMerge"], "^[0-9a-f]{40}$")
        for field in ("otherRulesMeasured", "kitsRebuilt", "otherPathsReviewedForRelease", "releaseAuthorized"):
            self.assertIs(item[field], False)
        for key in ("profile", "assets", "source", "windowsTrial", "windowsReport", "linuxReport"):
            check_sha(item[key])
        self.assertEqual(item["assetFiles"], 2350)
        self.assertEqual(set(item["builds"]), {"Win", "L12"})
        for node, result in item["builds"].items():
            check_sha(result["tests"])
            self.assertIs(result["developer"], node == "L12")
            self.assertEqual(result["passed"], 5)
            self.assertEqual(result["programs"], 6 if node == "Win" else 3)
        self.assertEqual(item["builds"]["Win"]["previousRejected"],
                         ["NeuroModeler.exe", "NeuroModelerConsole.exe", "PublicRegistryProbe.exe"])
        values = item["numerical"]
        check_sha(values["sharedOutput"])
        self.assertEqual(values["captures"], {"Captured": 0, "Default": 0, "Public": 0, "Internal": 2})
        self.assertEqual(values["intervalMs"], [10, -20])
        self.assertEqual(values["limits"], [-2, 2])
        self.assertEqual(values["absoluteTolerance"], 1e-14)
        # For an initial weight of zero, the available interval is half the range.
        # The second step uses the updated weight, not the initial value.
        first = 5 * 0.5**10 * exp(-1)
        second = -5 * ((first + 2) / 4)**10 * exp(-1)
        for key, expected in (("defaultChanges", (first, second)), ("additiveChanges", (exp(-1), -exp(-1)))):
            self.assertEqual(len(values[key]), 2)
            for measured, reference in zip(values[key], expected):
                self.assertLess(abs(measured - reference), values["absoluteTolerance"])

    def test_open_project_and_course_record(self):
        d = self.data
        self.check_transfer("Win", "openWindows", 93,
            "1d520b8cfb3b4539859d95f898c0eb904a0b5d932d4f7548923fd4cdeddf3571",
            "f5d1540427303a7adf57d15880a9b6bf6435ce249dffdfe48dd90da92b25cee1")
        self.check_transfer("L12", "openLinux", 143,
            "3bdde8d208004db756e5b17b4c82c7cac56041690714517a683d25ddcf8ecdee",
            "2aff8a4e25cd2d86621dcc71826f000a2681d3f0e1f97461973d68ca7e3d3730")
        for field in ("report", "bundle"):
            self.assertNotEqual(d["projectTransfer"]["openWindows"][field],
                                d["projectTransfer"]["openLinux"][field])

    def check_transfer(self, key, name, stopped, documents, attempt):
        d = self.data
        r = d["projectTransfer"][name]
        self.assertEqual(r["target"], TARGETS[key][0])
        for h in (r["report"], r["bundle"], r["journal"]["sameFrameSha256"]):
            check_sha(h)
        self.assertIs(r["userTrial"], False)
        self.assertIs(r["testOnly"], True)
        self.assertEqual(r["blocked"], {k:dict(status="busy",exit=75) for k in ("portal","designer")})
        self.assertEqual((r["journal"]["exercise"], r["journal"]["attempts"]), ("04a", 1))
        self.assertEqual(r["journal"]["attempt"], attempt)
        self.assertEqual(r["saved"], dict(files=7, amplitudeBefore=1, amplitude=.375, channelIndex=0,
            sameDirtyStateAcrossRefusal=True, reopenedClean=True,
            sha256=documents))
        self.assertEqual(set(r["packages"]), set(VERSIONS[1:]))
        slots = []
        for v in VERSIONS[1:]:
            m, receipt = d["packages"][key][v], r["packages"][v]
            self.assertEqual(receipt["installedFiles"], TARGETS[key][1])
            for field in ("portalSha256", "guiSha256", "setupSha256"):
                check_sha(receipt[field])
            if v == VERSIONS[2]:
                self.assertEqual(receipt["setupSha256"], d["installed"][key]["pair"]["setupSha256"])
            slots.insert(0, m["layoutSha256"]+"b")
            self.assertEqual(receipt["layoutSha256"], m["layoutSha256"])
            self.assertEqual(receipt["fullSha256"], m["Full"]["sha256"])
            self.assertEqual(receipt["current"], pointer(slots))
            self.assertEqual(receipt["guiExit"], stopped)
            self.assertEqual(receipt["portalExit"], stopped if v == VERSIONS[1] else 0)

    def test_prior_installer_is_data(self):
        d = self.data
        a = d["projectTransfer"]["archive"]
        self.assertEqual(a["legacy"], "f2c16819103670b086953cdb2a7efee8d033ff13013cab326eaf4c70335cfcde")
        self.assertEqual(a["full"], d["installed"]["Win"]["archive"])
        self.assertEqual(a["embedded"]["layoutSha256"], d["installed"]["Win"]["pair"]["layoutSha256"])
        self.assertEqual(a["reference"], d["reference"])
        self.assertEqual(a["signals"], d["installed"]["Win"]["signals"])
        self.assertEqual(a["transfer"], ["created","identical"])
        self.assertEqual([a[k] for k in ("calls","legacyFiles","backupFiles","protected")], [22,11,19,11])
        self.assertEqual(a["refusals"], dict(missing=1, relative=1, **{"occupied-refused":65}))
        self.assertEqual(a["relativeSibling"], "rejected-while-present")
        self.assertEqual([a["personal"][k] for k in ("rows","highTicks")], [3200,16])
        for k in ("sourceUnchanged","rolledBack","removed"):
            self.assertIs(a[k], True)
        for k in ("realLegacyInstall","cleanSystemProven","distributionAuthorized"):
            self.assertIs(a[k], False)

    def test_shared_parameter_migration(self):
        transfer = self.data["projectTransfer"]
        fixed = transfer["resolved"]
        self.assertEqual(set(fixed), {"0.0.0.5", "0.0.0.6"})
        before = transfer["archive"]
        for version, item in fixed.items():
            self.assertEqual(item["legacy"], before["legacy"])
            self.assertEqual(item["reference"], self.data["reference"])
            self.assertEqual(item["embedded"]["version"], version)
            self.assertEqual(item["embedded"]["scope"], "local-test")
            self.assertEqual(item["embedded"]["setupSha256"], before["embedded"]["setupSha256"])
            self.assertEqual(item["relativeSibling"], "resolved")
            self.assertEqual(item["relativeResult"], item["personal"])
            self.assertEqual(item["personal"], before["personal"])
            self.assertEqual(set(item["sharedTraces"]), set(before["signals"]))
            self.assertEqual(item["sharedTraces"]["PGenerator"], item["personal"]["sha256"])
            self.assertEqual(item["refusals"], {"missing": 1, "occupied-refused": 65})
            self.assertEqual([item[k] for k in ("calls","legacyFiles","backupFiles","protected")], [23,11,19,11])
            for k in ("sourceUnchanged","rolledBack","removed"):
                self.assertIs(item[k], True)
            for k in ("realLegacyInstall","cleanSystemProven","distributionAuthorized"):
                self.assertIs(item[k], False)
            for k in ("full","base","report","plan","verification","keptDigest"):
                check_sha(item[k])
        for k in ("sharedTraces","keptDigest"):
            self.assertEqual(fixed["0.0.0.5"][k], fixed["0.0.0.6"][k])
        for k in ("full","base","report","plan","verification","rdk"):
            self.assertNotEqual(fixed["0.0.0.5"][k], fixed["0.0.0.6"][k])

    def test_historical_readers(self):
        transfer = self.data["projectTransfer"]
        fixed = transfer["resolved"]["0.0.0.6"]
        qt5 = self.data["packages"]["L11"][VERSIONS[2]]
        portable = self.data["portable"]
        archives = {"Win": (fixed["embedded"]["layoutSha256"], fixed["base"]),
                    "L11": (qt5["layoutSha256"], qt5["base"]),
                    "L12": (portable["approved"]["layout.json"], portable["parts"]["base"]["sha256"])}
        expected = ["stateMissing"] + ["format"+v+suffix for v in ("10","20","21")
                                      for suffix in ("Missing","NoModel","Blocked")]
        formats = transfer["formats"]
        self.assertEqual(set(formats), set(archives))
        for host, row in formats.items():
            self.assertEqual((row["layout"],row["baseZip"]), archives[host])
            self.assertEqual((row["cases"],row["originals"],row["unchanged"]), (32,13,32))
            self.assertEqual(row["negative"], expected)
            self.assertEqual(row["neuronFormats"], {"1.0":8,"2.0":2,"2.1":58})
            self.assertIs(row["liveControl"], True if host == "Win" else None)
            for name in ("console","report"):
                check_sha(row[name])
            if host == "Win":
                continue
            check_sha(row["checks"])
            valid = {"simple","relative","absolute","legacy","temp-parent"}
            refused = {"ambiguous","missing","non-regular","no-temp","temp-inside","temp-equal"}
            self.assertEqual(row["pathCases"], {name:int(name in refused) for name in valid|refused})
            disk = row["disk"]
            self.assertEqual(len(set(disk["cases"])), 11)
            self.assertTrue({"shared-relative","shared-legacy","removed-legacy","ambiguous-legacy"}
                            <= set(disk["cases"]))
            self.assertEqual((disk["paired"],disk["independent_reopens"],disk["ticks_per_reopen"]), (4,4,3200))
        self.assertEqual(formats["L11"]["series"], formats["L12"]["series"])
        self.assertEqual(formats["L11"]["series"]["PGenerator"],
                         "ee866f8fa89f6d22c59397be81a55a0a39dd3de071b555475a34ebd53d2a7eb2")

    def test_core22_companion(self):
        p = self.data["portable"]
        packaging = DOC.parents[1] / "Packaging"
        inventory = (packaging / "Core22.json").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(p["inventory"], sha256(inventory).hexdigest())
        extra = json.loads(inventory, object_pairs_hook=json_object)["files"]
        companion = packaging / "LinuxFull"
        profile = json.loads((companion/"Profile04.json").read_bytes(), object_pairs_hook=json_object)
        self.assertEqual((p["version"], p["core"], p["target"], p["mode"]),
                         ("0.0.0.4", "3177", "linux-x64-qt6", "console"))
        self.assertEqual(profile["version"], p["version"])
        for flag in ("distributionAuthorized", "desktopVerified", "publicServer"):
            self.assertIs(p[flag], False)
        self.assertIs(profile["releaseAuthorized"], False)
        self.assertEqual(profile["full"], p["approved"]["Full.zip"])
        self.assertEqual((p["external"], p["externalBytes"]), (31, 63682280))
        self.assertEqual(len(profile["libraries"]), p["external"])
        self.assertEqual(sum(r["size"] for r in profile["libraries"].values()), p["externalBytes"])
        self.assertEqual((p["native"],p["images"],p["system"]), (203,204,76))
        self.assertEqual(p["additionCount"], 2 * sum(1 + r["portal"] for r in extra.values()))
        self.assertEqual(p["additionCount"], 108)
        self.assertEqual(p["parts"]["base"]["sha256"], p["parts"]["developer"]["requiresBase"])
        for k,v in profile["media"].items():
            part = next((r for r in p["parts"].values() if r["path"] == k), None)
            self.assertEqual(v, part["sha256"] if part else p["approved"][k])
        for stamp in (*p["inputs"].values(), *p["approved"].values()):
            check_sha(stamp)
        full, lite = p["full"], p["lite"]
        self.assertEqual(profile["start"], full["wrapper"])
        for r in (full, lite):
            for k in ("bundle","report","log","wrapper"):
                check_sha(r[k])
            self.assertEqual(r["outputs"], self.data["installed"]["L12"]["outputs"])
        self.assertEqual((full["launch"],lite["launchCalls"]), (5,5))
        self.assertEqual((full["calls"],len(full["codes"])), (20,20))
        self.assertEqual({k:v for k,v in full["codes"].items() if v},
                         dict(original=127,wrongLibrary=65,wrongLayout=65,refuse=64))
        self.assertEqual(full["files"], [2464,2592])
        self.assertEqual(full["bytes"], [265101657,466416811])
        self.assertEqual(full["removed"], sum(full["files"]))
        self.assertEqual(full["ticks"], dict(Stimulus=24, PGenerator=3200, CSNM=3200, IaF=3200))
        self.assertEqual((full["builderControls"],full["negativeControls"],lite["negativeControls"]), (4,7,8))
        self.assertTrue(lite["loopback"] and lite["retained"])
        self.assertEqual(lite["direct"],127)
        self.assertEqual([lite[k] for k in ("installerCalls","expectedRejections","success")], [17,8,9])
        self.assertEqual(len(lite["codes"]), lite["installerCalls"]+lite["launchCalls"])
        self.assertEqual({k:v for k,v in lite["codes"].items() if v},
                         dict(unknownRoot=69,hostname=69,missingIssuer=69,interrupted=69,length=65,
                              corrupt=65,noConfirmation=64,removedRoot=69))
        self.assertEqual(lite["trustBefore"],lite["trustAfter"])
        self.assertNotEqual(lite["trustBefore"],lite["temporaryBundle"])
        self.assertEqual(lite["requests"]["interrupted"], ["payload/base.zip"]*2)
        self.assertEqual(len(lite["independentRead"]), 4)
        for i, row in enumerate(lite["independentRead"]):
            self.assertEqual(row, dict(operation="independentRead",allModes=True,allSha256=True,
                                      developer=i>=2, files=full["files"][i//2], bytes=full["bytes"][i//2]))

    def test_post_migration_packages(self):
        d = self.data
        tests = d["windowsRegression"]
        for key in ("first","repeat"):
            check_sha(tests[key]["log"])
            self.assertEqual(tests[key]["count"], 60)
        self.assertEqual(tests["first"]["passed"], 58)
        self.assertEqual(set(tests["first"]["nonPass"]), {"WatchReliabilityTest","ResearchPortal.Project.References"})
        self.assertEqual(tests["repeat"]["passed"], 60)
        self.assertEqual(tests["repeat"]["nonPass"], [])
        self.assertEqual(set(d["repeat"]), {"W08", "L12"})
        fixed = d["projectTransfer"]["resolved"]["0.0.0.6"]
        for host, info in d["repeat"].items():
            win = host == "W08"
            baseline = d["installed"]["Win" if win else host]
            pair = info["pair"]
            self.assertEqual((pair["version"], pair["scope"], pair["target"]),
                             ("0.0.0.6","local-test",baseline["pair"]["target"]))
            self.assertIs(pair["embedded"], True)
            self.assertIs(info["cleanSystemProven"], False)
            self.assertIs(info["distributionAuthorized"], False)
            self.assertIs(info["removed"], True)
            self.assertEqual(info["reference"], d["reference"])
            self.assertEqual(info["outputs"], baseline["outputs"])
            self.assertEqual(info["signals"], baseline["signals"])
            self.assertEqual(info["developerTicks"], 24)
            self.assertEqual((info["images"], info["system"]), (102,43) if win else (204,76))
            self.assertEqual((info["base-check"], info["developer-check"]),
                             (2413,2490) if win else (2464,2592))
            self.assertEqual(len(info["calls"]), 16 if win else 19)
            self.assertEqual({k:v for k,v in info["calls"].items() if v}, {"missing":1})
            self.assertEqual(info["setupFiles"]["base"]["sha256"],
                             info["setupFiles"]["developer"]["requiresBase"])
            self.assertEqual(pair["setupSha256"], baseline["pair"]["setupSha256"])
            for name in ("report","verification","plan","closure","archive"):
                check_sha(info[name])
            if win:
                self.assertEqual(pair["layoutSha256"], fixed["embedded"]["layoutSha256"])
                self.assertEqual(info["archive"], fixed["full"])
                self.assertEqual(info["plan"], fixed["plan"])
                self.assertEqual(info["verification"], fixed["verification"])
                self.assertNotIn("gui", info["calls"])
            else:
                self.assertIs(info["designerReopened"], True)
                self.assertEqual(info["externalOffscreenSha256"], baseline["externalOffscreen"])
                self.assertTrue({"gui","developer-gui","reopen"} <= set(info["calls"]))

    def test_record_limitations(self):
        vm = self.data["cleanWindows"]
        self.assertIs(vm["accepted"], False)
        self.assertEqual((vm["status"], vm["state"]), ("stopped", "poweroff"))
        self.assertEqual(vm["networkAdapters"] + vm["sharedFolders"], 0)
        self.assertEqual((vm["license"]["licenseStatus"], vm["license"]["gracePeriodRemaining"]), (5, 0))
        self.assertIs(vm["license"]["furtherBoots"], False)
        self.assertEqual(vm["version"], VERSIONS[1])
        self.assertEqual(vm["archive"], self.data["packages"]["Win"][vm["version"]]["Full"]["sha256"])
        self.assertEqual(vm["finished"], 14)
        self.assertEqual(vm["steps"][-1], {"action":"gui"})
        self.assertEqual([v["exit"] for v in vm["steps"][:-1]], [0]*12 + [1,0])
        self.assertIn("Lite", vm["unverified"])
        self.assertIn("raw signal values", vm["unverified"])
        minimal = self.data["minimal"]
        for version, count, size in [(VERSIONS[0],7,1591568), (VERSIONS[2],31,63682280)]:
            row = minimal[version]
            self.assertEqual((row["extra"], row["bytes"]), (count, size))
            self.assertEqual(set(row["trials"]), {"full", "lite"})
            for kind, r in row["trials"].items():
                self.assertEqual(r["files"], [2410, 2484])
                self.assertEqual(r["verified"], 9)
                self.assertEqual(r["issued"], r["verified"] + r["expectedRefusals"])
                self.assertEqual(r["expectedRefusals"], 1 if kind == "full" else 8)
        row = minimal[VERSIONS[2]]
        self.assertIs(row["bareGuestPass"], False)
        self.assertIs(row["publicationAuthorized"], False)
        self.assertEqual(row["guestCore"], "3177")
        self.assertEqual(row["packages"], 28)
        self.assertEqual(row["setup"], self.data["installed"]["L12"]["pair"]["setupSha256"])
        pack = self.data["packages"]["L12"][VERSIONS[2]]
        self.assertEqual(row["approved"], {"layout.json":pack["layoutSha256"], "Full.zip":pack["Full"]["sha256"],
                                            "Lite.zip":pack["Lite"]["sha256"]})
        for trial in row["trials"].values():
            self.assertEqual(trial["launches"], 5)
            self.assertEqual(trial["negativeControls"], 4)
            self.assertEqual(trial["outputs"], self.data["installed"]["L12"]["outputs"])


if __name__ == "__main__":
    unittest.main()
