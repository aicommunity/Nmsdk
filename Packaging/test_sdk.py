"""Offline checks for a narrowly pinned Developer add-on. No compiler is executed."""
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import layout
import sdk
from Relink.check_installed_sdk import check_manifest
from Relink.check_setup_linux import launch_sequence
from Relink.check_trials import signal


WIN, LINUX = "win-x64-qt5", "linux-x64-qt6"


class DeveloperSDK(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.program = self.root / "install/versions/slot/program"
        self.extra = self.program / sdk.FOLDER
        self.extra.parent.mkdir(parents=True)
        self.kit = self.root / "Input kit"
        self.kit.mkdir()
        self.data = {"sdk/Test.h": b"int value;\n", "obj/001.obj": b"test file",
                     "course/Factory.h": b"void build();\n"}
        self.index = {}
        for name, raw in self.data.items():
            dest = self.kit / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
            self.index[name] = layout.digest(raw)
        files = {}
        for name, raw in [(sdk.COURSE + "SourceVersion.json", b"{}"),
                          (sdk.COURSE + "Factory.h", self.data["course/Factory.h"])]:
            p = self.program / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(raw)
            files[name] = dict(size=len(raw), sha256=layout.digest(raw), part="developer", executable=False)
        self.original = dict(version="0.0.0.9", files=files)
        self.rows = sdk.inspect(self.kit, self.index, WIN, self.original)

    def test_exact_profiles(self):
        n = sdk.HERE.parent / "Windows09/recipe.json"
        release, name, pin, upstream, _ = sdk.PROFILES[WIN]
        doc = layout.load(n)
        self.assertEqual((name, pin), (n.name, layout.measure(n)[1]))
        self.assertEqual((doc["release"], doc["layout"]), (release, upstream))
        names = doc["dependencies"].keys() - sdk.OMIT[WIN]
        self.assertEqual(len(names), 372)
        self.assertEqual(sum(bool(sdk.installed_path(k, WIN)) for k in names), 58)
        for k in names:
            sdk.allowed(k, WIN)
        linux = layout.load(sdk.HERE.parent / "Linux/Approval07.json")
        self.assertEqual((linux["version"], linux["releaseLayout"]),
                         (sdk.PROFILES[LINUX][0], sdk.PROFILES[LINUX][3]))

    def test_crossed_revisions_do_not_create_output(self):
        output = self.root / "out"
        for target in (WIN, LINUX):
            marker = self.kit / sdk.PROFILES[target][1]
            marker.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "changed"):
                sdk.compose(self.root / "no.zip", self.kit, target, output)
            self.assertFalse(output.exists())
            with self.assertRaisesRegex(ValueError, "changed"):
                sdk.materialize_original(marker, target, output)
            self.assertFalse(output.exists())

    def test_ordinary_distribution_rules_unchanged(self):
        for name in ("obj/001.obj", "rebuild.py", "path/to/hidden.pdb"):
            with self.assertRaises(ValueError):
                layout.safe_path(name)
        for name in ("obj/001.obj", "lib/example.lib", "sdk/x/y.h"):
            sdk.allowed(name, WIN)
            with self.assertRaises(ValueError):
                sdk.allowed(name, LINUX)
        for name in ("../escape", "obj/1.obj", "obj/file.obj", "trial.py", "sdk/../X.h",
                     "sdk/Con.h", "sdk/a.cmd", "sdk/extra.zip", "sdk/unpublished.h"):
            with self.assertRaises(ValueError):
                sdk.allowed(name, WIN)

    def test_installed_dependencies_are_exact(self):
        self.assertEqual(self.rows["course/Factory.h"][2], sdk.COURSE + "Factory.h")
        with self.assertRaisesRegex(ValueError, "Incompatible"):
            self.original["files"][sdk.COURSE + "Factory.h"]["executable"] = True
            sdk.inspect(self.kit, self.index, WIN, self.original)
        (self.kit / "course/Factory.h").write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "changed"):
            sdk.inspect(self.kit, self.index, WIN, self.original)

    def test_reproducible_split_and_roundtrip(self):
        with patch.object(sdk, "MAX_GROUP", 12):
            first = sdk.compress_kit(self.kit, self.rows, self.extra)
            second = sdk.compress_kit(self.kit, self.rows, self.root / "repeat")
        self.assertEqual(first, second)
        self.assertEqual(len(first), 2)
        names = []
        for name in first:
            with tarfile.open(self.extra / name) as archive:
                names.extend(archive.getnames())
        self.assertEqual(names, ["obj/001.obj", "sdk/Test.h"])
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            sdk.verify_block(self.extra / "Inputs-01.tar.gz", self.rows)

    def test_changed_object_is_rejected(self):
        (self.kit / "obj/001.obj").write_bytes(b"test data")
        with self.assertRaisesRegex(ValueError, "Changed SDK member"):
            sdk.compress_kit(self.kit, self.rows, self.extra)

    def test_excluded_material_across_chunks(self):
        path = self.kit / "sdk/Test.h"
        payload = b"abc" + "develop_uni".encode("utf-16le")
        path.write_bytes(payload)
        self.rows["sdk/Test.h"] = len(payload), layout.digest(payload), ""
        with patch.object(layout, "CHUNK", 13), self.assertRaisesRegex(ValueError, "Excluded"):
            sdk.compress_kit(self.kit, self.rows, self.extra)

    def test_volumes_and_cmake_are_bound(self):
        volumes = sdk.compress_kit(self.kit, self.rows, self.extra)
        sdk.build_files(self.extra, self.rows, volumes, WIN, self.original)
        text = (self.extra / "Build.cmake").read_text(encoding="utf-8")
        for name in ("Members.txt", "Platform.cmake", *volumes):
            self.assertIn(layout.measure(self.extra / name)[1], text)
        self.assertNotIn("rebuild.py", text)
        self.assertIn("verify_kit()\ninclude(", text)
        self.assertNotIn("@UNPACK@", text)

    def test_fresh_output_and_cross_platform_exercise(self):
        # A tiny deterministic stand-in for the three links. Test the actual
        # extraction, file verification and output guards without an SDK.
        cmake = shutil.which("cmake")
        if not cmake:
            self.skipTest("CMake unavailable for script-mode smoke test")
        target = WIN if sys.platform == "win32" else LINUX
        inputs = self.root / "Driver"
        inputs.mkdir()
        shutil.copyfile(sdk.HERE / "Build.cmake.in", inputs / "Build.cmake.in")
        (inputs / "Exercise.md").write_bytes(b"Test")
        driver = b'function(nm_rebuild)\n file(WRITE "${OUT}/test" "done")\nendfunction()\n'
        (inputs / ("Windows.cmake" if target == WIN else "Linux.cmake")).write_bytes(driver)
        volumes = sdk.compress_kit(self.kit, self.rows, self.extra)
        with patch.object(sdk, "HERE", inputs):
            sdk.build_files(self.extra, self.rows, volumes, target, self.original)

        def run(*options, ok):
            p = subprocess.run([cmake, *options, "-P", self.extra / "Build.cmake"],
                               cwd=self.root, capture_output=True, timeout=30)
            self.assertEqual(p.returncode == 0, ok, p.stderr[-500:])

        run("-DCHECK_ONLY=ON", ok=True)
        run("-DOUTPUT=relative", ok=False)
        run("-DOUTPUT=" + (self.program / "personal").as_posix(), ok=False)
        run("-DOUTPUT=" + (self.root / "install/personal").as_posix(), ok=False)
        path = self.root / "My output"
        run("-DOUTPUT=" + path.as_posix(), ok=True)
        self.assertEqual((path / "Build/test").read_bytes(), b"done")
        self.assertEqual((path / "Kit/course/Factory.h").read_bytes(), self.data["course/Factory.h"])
        run("-DOUTPUT=" + path.as_posix(), ok=False)
        for file in ("Inputs-01.tar.gz", "Members.txt", "Platform.cmake", "../PulseExample/Factory.h"):
            entry = self.extra / file
            raw = entry.read_bytes()
            entry.write_bytes(raw + b"\n")
            run("-DCHECK_ONLY=ON", ok=False)
            entry.write_bytes(raw)
        run("-DCHECK_ONLY=ON", ok=True)


class Evidence(unittest.TestCase):
    def test_linux_setup_is_pinned_before_packing(self):
        with tempfile.TemporaryDirectory() as tmp:
            setup = Path(tmp) / "NeuroModelerSetup"
            raw = b"reviewed example"
            setup.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, "Unreviewed installer"):
                sdk.linux_setup(setup, LINUX)
            with patch.dict(sdk.LINUX_SETUP, {layout.digest(raw): "console"}):
                result = sdk.linux_setup(setup, LINUX)
                self.assertEqual(result, dict(size=len(raw), name=setup.name, sha256=layout.digest(raw)))
                with self.assertRaisesRegex(ValueError, "Wrong installer target"):
                    sdk.linux_setup(setup, WIN)
                with self.assertRaisesRegex(ValueError, "Wrong installer target"):
                    sdk.linux_setup(setup.with_suffix(".bin"), LINUX)
                setup.write_bytes(raw + b"changed")
                with self.assertRaisesRegex(ValueError, "Unreviewed installer"):
                    sdk.linux_setup(setup, LINUX)

    def test_program_must_load_own_libraries_after_rollback(self):
        index = {"version": "0.0.0.7", "files": {}}
        trials = []
        qt = ["libQt5Widgets.so.5"]
        for role, platform in (("console", "Linux"), ("developer-console", "Developer-Linux"), ("console", "Linux")):
            root = "Bin/Platform/" + platform + "/"
            app = root + "NeuroModelerConsole"
            libs = [root + "lib/" + name for name in ("libQt6Core.so.6", "libQt6SerialPort.so.6")]
            for name in [app, *libs]:
                index["files"][name] = dict(sha256=layout.digest(name.encode()))
            trials.append(dict(role=role, exit=0, programUnchanged=True, version="NeuroModelerConsole 0.0.0.7",
                               binary=app, binarySha256=index["files"][app]["sha256"], setupQt=qt,
                               qt6={name: index["files"][name]["sha256"] for name in libs}))
        launch_sequence({"launches": trials}, index, qt)
        trials[-1]["qt6"] = trials[1]["qt6"]
        with self.assertRaisesRegex(ValueError, "program Qt"):
            launch_sequence({"launches": trials}, index, qt)

    def test_pulse_times_and_level(self):
        def samples(level="0.75", shift=0):
            return "".join(f"{n} {n / 1000} {level if (n + shift) % 8 in (2, 3, 4) else 0}\n"
                           for n in range(24)).encode("ascii")
        raw = samples()
        self.assertEqual(signal(raw.replace(b"\n", b"\r\n"), "control"), raw)
        for data in (samples("0.375"), samples(shift=1), raw + raw, raw.replace(b"0.75", b"nan", 1)):
            with self.assertRaisesRegex(ValueError, "pulse"):
                signal(data, "control")

    def test_measurement_file_modified_or_repeated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "example.txt"
            data.write_bytes(b"signal")
            row = (layout.digest(data.read_bytes()) + "  example.txt\n").encode("ascii")
            def verify(raw, count):
                (root / "report.sha256").write_bytes(raw)
                check_manifest(root, {"manifest": layout.digest(raw), "fileCount": count})
            verify(row, 1)
            with self.assertRaisesRegex(ValueError, "report path"):
                verify(row + row, 2)
            data.write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "example.txt"):
                verify(row, 1)


if __name__ == "__main__":
    unittest.main()
