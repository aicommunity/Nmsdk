"""Small offline checks for the private exercise. No compiler or relink inputs required."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest

HERE = Path(__file__).resolve().parent / "Relink"
LINUX, WINDOWS = HERE / "Linux", HERE / "Windows"


def module(path):
    return SimpleNamespace(**runpy.run_path(str(path)))


common = module(LINUX / "relink_common.py")
replay = module(HERE / "check_trials.py")


class Relink(unittest.TestCase):
    def test_exact_inputs(self):
        windows = module(WINDOWS / "kit.py")
        linux = common.get(LINUX / "Approval07.json")
        win = common.get(WINDOWS / "recipe.json")
        self.assertEqual(common.sha(WINDOWS / "recipe.json"), windows.APPROVED)
        self.assertEqual(common.sha(WINDOWS / "rebuild.py"), windows.DRIVER)
        self.assertEqual(win["dependencies"]["rebuild.py"], windows.DRIVER)
        self.assertEqual(win["release"], linux["version"])
        self.assertEqual(win["layout"], windows.LAYOUT)
        self.assertEqual(linux["profile"], windows.POLICY)
        self.assertEqual(linux["policyCode"], windows.PROFILE)
        self.assertEqual(set(win["targets"]), set(linux["applications"]))
        self.assertEqual(set(common.APPS), set(windows.REMOVED))
        self.assertEqual(len(win["dependencies"]), 372)
        for name, value in win["dependencies"].items():
            self.assertEqual(common.safe(name), name)
            self.assertEqual(len(bytes.fromhex(value)), 32)
        self.assertEqual({k[7:] for k in win["dependencies"] if k.startswith("course/")}, set(common.FACTORY))

    def test_linux_kit_integrity(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work).resolve()
            data = folder / "Factory.cpp"
            data.write_bytes(b"sample")
            index = {"schema": 1, "target": "linux-x64-qt6", "files": common.files(folder)}
            common.put(folder / "manifest.json", index)
            pin = common.sha(folder / "manifest.json")
            self.assertEqual(common.kit_index(folder, pin), index)
            with self.assertRaisesRegex(RuntimeError, "approval"):
                common.kit_index(folder, "0" * 64)
            for mutation in ("extra", "modified", "missing", "target", "schema"):
                with self.subTest(mutation=mutation):
                    extra = folder / "other.h"
                    data.write_bytes(b"sample")
                    extra.unlink(missing_ok=True)
                    if mutation == "extra":
                        extra.write_bytes(b"")
                    elif mutation == "modified":
                        data.write_bytes(b"Sample")
                    elif mutation == "missing":
                        data.unlink()
                    else:
                        value = {**index, mutation: "different"}
                        (folder / "manifest.json").write_bytes(common.canonical(value))
                        pin = common.sha(folder / "manifest.json")
                    with self.assertRaisesRegex(RuntimeError, "kit files"):
                        common.kit_index(folder, pin)

    def test_reject_unsafe_names_and_options(self):
        for name in ("", ".", "../other", "a//b", "/a", "C:/a", "a\\b", "x\n"):
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                common.safe(name)
        valid = ["-DNMSDK_PUBLIC_PROFILE=1", "-DNMSDK_DEVELOPER_EXAMPLE"]
        for defs in (valid[:1], valid[1:], valid + ["-Iother"], valid + ["-DNAME=two words"]):
            with self.subTest(defs=defs), self.assertRaises(RuntimeError):
                common.flags({"defines": defs, "gui": False}, HERE, HERE)

    def test_cli_requires_explicit_local_mode(self):
        for p, args in ((LINUX / "prepare_relink.py", []), (LINUX / "relink.py", []),
                        (WINDOWS / "kit.py", ["verify"]), (HERE / "check_trials.py", [])):
            with self.subTest(script=p):
                run = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(p), *args],
                                     capture_output=True, timeout=20)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn(b"--local-test", run.stderr)

    def test_signals(self):
        rows = [f"{i} {i/1000} {0.75 if 2 <= i % 8 <= 4 else 0}" for i in range(24)]
        trace = ("\n".join(rows) + "\n").encode()
        self.assertEqual(replay.signal(trace.replace(b"\n", b"\r\n"), "control"), trace)
        lower = trace.replace(b"0.75", b"0.375")
        self.assertEqual(replay.signal(lower, "half"), lower)
        for changed in (lower, trace.replace(b"0.75", b"0", 1), trace + b"24 0.024 0\n",
                        trace.replace(b"0.002", b"0.001", 1), trace.split(b"\n", 1)[1]):
            with self.assertRaises(ValueError):
                replay.signal(changed, "control")
        with self.assertRaises(ValueError):
            replay.pinned(lower, hashlib.sha256(trace).hexdigest(), "substituted")


if __name__ == "__main__":
    unittest.main()
