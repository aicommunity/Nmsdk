"""Small offline controls for the C++ lesson. No binaries from test packages are run."""
import json
from pathlib import Path
import tempfile
import unittest

from Relink.Linux import build_offline as pack
from Relink.Linux import verify_offline as proof


class DeveloperTools(unittest.TestCase):
    def test_tools_catalog(self):
        trial = proof.read(proof.DOCS/"DeveloperTools.json")
        table = trial["tools"]
        self.assertEqual(proof.TOOLS, table["archive"])
        script = (proof.HERE/"BuildDeveloper.in").read_text(encoding="utf-8")
        script = script.replace("@TOOLS@", table["catalog"]).replace("@COUNT@", str(table["files"]))
        self.assertEqual(pack.sha(script.encode()), table["builder"])
        self.assertEqual(proof.sha(proof.HERE/"RunDeveloper"), table["launcher"])
        self.assertEqual(pack.sha(pack.runtime(proof.HERE.parents[1]/"LinuxFull/Base19.json")),
                         table["runtime"])
        self.assertEqual(trial["refusals"], proof.REFUSED)
        self.assertFalse(trial["releaseAuthorized"])
        self.assertFalse(trial["windows"]["newClassRebuilt"])
        self.assertEqual(trial["humanObservations"], 0)

    def test_snapshot_wrapper_preserves_shared_libraries(self):
        from Relink.Linux import offline_snapshot as fresh
        wrapper = (proof.HERE/"BuildDeveloper.in").read_text(encoding="utf-8")
        runtime = pack.runtime(proof.HERE.parents[1]/"LinuxFull/Base19.json").decode()
        files = {"Developer/" + n: dict(sha256=pack.sha(n.encode())) for n in fresh.FILES}
        for row in runtime.splitlines():
            pin, path = row.split("  ")
            files["Bin/Platform/Developer-Linux/" + path] = dict(sha256=pin)
        rendered = fresh.rebind(wrapper, files, runtime).decode()
        self.assertIn("if [[ $name == lib/* ]]; then\n      [[ -f $dst ]]", rendered)
        self.assertIn('cp -- "$runtime/$name" "$dst"', rendered)
        self.assertEqual(rendered.count('sha256sum --strict --quiet -c "$here/host/runtime.sha256"'), 2)
        self.assertNotIn("! -e $out/Build/bin/$name", rendered)
        files["Bin/Platform/Developer-Linux/fonts.conf"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Wrong runtime input"):
            fresh.rebind(wrapper, files, runtime)

    def test_installed_linux_lesson24(self):
        from Relink.Linux import offline_snapshot as fresh
        linux = proof.read(proof.DOCS/"LinuxPracticeFull.json")
        windows = proof.read(proof.DOCS/"WindowsPracticeFull.json")
        paired = proof.read(proof.DOCS/"PairedBuild.json")["systems"]["linux"]
        full = proof.read(proof.DOCS/"FullTrials.json")["systems"]["linux"]["installation"]
        self.assertEqual(fresh.WRAPPERS[paired["media"]["developer"]], linux["tools"]["wrapper"])
        self.assertNotEqual(fresh.WRAPPER, linux["tools"]["wrapper"])
        self.assertEqual(linux["layout"], full["pin"])
        for k in ("activation", "files", "version"):
            self.assertEqual(linux[k], full[k])
        self.assertTrue(linux["completed"])
        self.assertFalse(linux["releaseAuthorized"] or linux["manual"] or linux["nativeWayland"])
        self.assertEqual(linux["finalCode"], 0)
        self.assertEqual([x["name"] for x in linux["events"]], ["Control-gui", "Half-gui"])
        self.assertEqual(linux["classes"], 322)
        self.assertEqual(linux["excluded"], ["UFileDataset", "UMatrixSourceFileSep", "UUMatrixSourceFile"])
        control = linux["cases"]["Control"]
        self.assertEqual(control["binaries"], paired["relink"]["measurements"]["original01"]["images"])
        for mode in ("Control", "Half"):
            case = linux["cases"][mode]
            win = windows["cases"][mode.lower()]
            self.assertEqual(case["header"], win["sources"]["NCoursePulse.h"])
            self.assertEqual(case["source"], control["source"])
            self.assertNotEqual(case["source"], case["saved"])
            self.assertEqual(case["saved"], control["saved"])
            self.assertEqual(case["exit"], 0)
            self.assertIn("plugins/platforms/libqxcb.so", case["mapped"])
            for name, image in case["binaries"].items():
                self.assertEqual(case["approved"][name], mode == "Control")
                self.assertEqual(image == control["binaries"][name], mode == "Control")
            for key in ("gui", "console"):
                self.assertEqual(case[key]["signal"], case["save"]["sha256"])
                self.assertEqual(case[key]["inputs"], case["saved"])
            self.assertEqual(case["save"]["samples"], win["samples"])
            self.assertEqual(len(case["save"]["samples"]), 24)
            self.assertEqual({k for k, v in case["saved"].items() if v != win["saved"][k]},
                             {"Model_00.xml", "Parameters_00.xml"})
        for name in ("Model_00.xml", "Parameters_00.xml"):
            changes = linux["xml"][name]["changes"]
            self.assertEqual(sum(row["count"] for row in changes), 38)
            self.assertEqual({r["linux"]:r["windows"] for r in changes},
                             {"b":"bool", "i":"int", "j":"unsigned int", "x":"__int64",
                              "d":"double", "MVector&lt;d&gt;":"MVector&lt;double&gt;"})

    def test_wrong_developer_index(self):
        from Relink.Linux import offline_snapshot as fresh
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            index = folder/"developer.json"
            index.write_bytes(b"{}")
            output = folder/"tools.tar.gz"
            with self.assertRaisesRegex(ValueError, "Wrong tools or Developer"):
                fresh.compose(folder/"developer.json", index, output)
            self.assertFalse(output.exists())

    def test_staging_rejects_unexpected_paths(self):
        with tempfile.TemporaryDirectory() as work:
            for i, bad in enumerate(("usr/../stray", "/host/file", "bin/cc", "usr/x\ny", "usr/./x", "usr")):
                with self.subTest(path=bad), self.assertRaises(ValueError):
                    pack.stage([(bad, b"ignored", False)], Path(work)/str(i))
            root = Path(work)/"tools"
            listing = pack.stage([("usr/bin/tool", b"sample", True)], root)
            self.assertEqual(listing, (pack.sha(b"sample")+"  usr/bin/tool\n").encode())
            with self.assertRaises(FileExistsError):
                pack.stage([], root)
            (root/"usr/bin/tool").chmod(0o600)

    def test_matching_lite_selection(self):
        report = proof.read(proof.DOCS/"DeveloperLite.json")
        full = proof.read(proof.DOCS/"DeveloperTools.json")
        build = proof.read(proof.DOCS/"InstalledLauncher.json")
        proof.check_lite_matrix(report, build, full)
        for obj, key, wrong in ((report["tree"], "activation", "wrong"),
                                (report["tools"], "toolCode", 1),
                                (report["matrix"][2]["codes"], "01-no-trust", 0),
                                (report, "externalSite", True)):
            with self.subTest(field=key):
                before, obj[key] = obj[key], wrong
                try:
                    with self.assertRaises(ValueError):
                        proof.check_lite_matrix(report, build, full)
                finally:
                    obj[key] = before

    def test_six_variants(self):
        trial = proof.read(proof.DOCS/"DeveloperTools.json")
        refs = proof.read(proof.DOCS/"DeliveryEvidence.json")["relink"]["Linux"]["variants"]
        self.assertEqual([item["system"] for item in trial["linux"]], list(proof.SYSTEMS))
        self.assertEqual(trial["windows"]["ctest"], [0, 8, 0])
        for item in trial["linux"]:
            self.assertEqual(item["ctest"], [0, 8, 0])
            self.assertEqual(item["files"] + 1, item["removed"])
            self.assertEqual(set(item["variants"]), {"control", "half"})
            for mode, build in item["variants"].items():
                self.assertEqual(build["trace"], refs[mode]["signalSha256"])
                first = trial["linux"][0]["variants"][mode]
                self.assertEqual(build["tree"], first["tree"])
                self.assertEqual(build["source"], first["source"])
        self.assertNotEqual(refs["control"]["signalSha256"], refs["half"]["signalSha256"])

    def test_pattern_accepts_crlf_but_rejects_extra_tick(self):
        rows = [f"{i} {i/1000} {0.375 if i in (2, 3, 4, 10, 11, 12, 18, 19, 20) else 0}\n"
                for i in range(24)]
        with tempfile.TemporaryDirectory() as work:
            file = Path(work)/"trace"
            for bad in (False, True):
                if bad:
                    rows[5] = "5 0.005 0.375\n"
                data = "".join(rows).encode()
                file.write_bytes(data.replace(b"\n", b"\r\n"))
                ref = {"level": 0.375, "signalSha256": proof.digest(data)}
                if bad:
                    with self.assertRaises(ValueError):
                        proof.signal(file, ref)
                else:
                    self.assertEqual(proof.signal(file, ref), ref["signalSha256"])

    def test_trace_command_drifts(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            (folder/"case.stderr").write_bytes(b"")
            out = folder/"case.stdout"
            out.write_bytes(b"ok")
            result = dict(code=0, cmd=["bwrap", "--unshare-all", "--clearenv"],
                          out=proof.sha(out), err=proof.digest(b""))
            (folder/"case.json").write_text(json.dumps(result), encoding="utf-8")
            self.assertEqual(proof.command(folder, "case"), (b"ok", b""))
            out.write_bytes(b"edited")
            with self.assertRaises(ValueError):
                proof.command(folder, "case")
