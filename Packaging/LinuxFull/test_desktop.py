"""Host-side checks. No application or window is started by this test."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).parent.resolve()))
import prepare


def test(full, scratch):
    t = TestCase()
    console = prepare.recipe()
    profile, refs, _ = console
    desktop = prepare.desktop_recipe(profile, refs)
    p, checks, _, _ = desktop
    t.assertEqual((len(refs), len(checks)), (36, 57))
    t.assertEqual(len(p["libraries"]), 19)
    t.assertEqual(sum(r["size"] for r in p["libraries"].values()), 1475040)
    t.assertTrue(full.is_file() and not full.is_symlink())
    t.assertEqual(prepare.digest(full), profile["full"])
    with tempfile.TemporaryDirectory(dir=scratch, prefix="desktop04-") as work:
        root = Path(work) / "Desktop"
        commands = [sys.executable, "-B", "-I", str(prepare.HERE / "prepare.py"), "--full", str(full)]
        r = subprocess.run(commands + ["--desktop", "--libraries", str(scratch), "--out", str(root)],
                           capture_output=True, timeout=15)
        t.assertEqual(r.returncode, 2)
        t.assertFalse(root.exists())
        prepare.create_desktop(root, full, console, desktop)
        try:
            prepare.inspect(root, checks, desktop=True)
            prepare.inspect(root / "Medium", refs)
            t.assertEqual((root / "Medium/StartLinux").read_bytes(), console[2])
            with t.assertRaisesRegex(ValueError, "new private destination"):
                prepare.create_desktop(root, full, console, desktop)
            with t.assertRaisesRegex(ValueError, "Unexpected entry"):
                prepare.inspect(root, refs)
            xcb = root / "Xcb"
            plugin = xcb / "plugins/platforms/libqxcb.so"
            fake = xcb / ".hidden"
            xcb.chmod(0o700)
            fake.write_bytes(b"fixture")
            xcb.chmod(0o500)
            with t.assertRaisesRegex(ValueError, "Unexpected entry"):
                prepare.inspect(root, checks, desktop=True)
            xcb.chmod(0o700)
            fake.unlink()
            xcb.chmod(0o500)
            plugin.chmod(0o600)
            with t.assertRaisesRegex(ValueError, "Writable entry"):
                prepare.inspect(root, checks, desktop=True)
            plugin.chmod(0o400)
            for item in (plugin, xcb / "fonts.conf", xcb / "lib/libQt6XcbQpa.so.6", root / "StartDesktop"):
                data = item.read_bytes()
                mode = item.stat().st_mode & 0o777
                item.chmod(0o600)
                item.write_bytes(bytes([data[0] ^ 1]) + data[1:])
                item.chmod(mode)
                with t.assertRaisesRegex(ValueError, "File mismatch"):
                    prepare.inspect(root, checks, desktop=True)
                item.chmod(0o600)
                item.write_bytes(data)
                item.chmod(mode)
            path = xcb / "lib/libICE.so.6"
            (xcb / "lib").chmod(0o700)
            path.unlink()
            path.symlink_to(plugin)
            (xcb / "lib").chmod(0o500)
            with t.assertRaisesRegex(ValueError, "Writable entry or link"):
                prepare.inspect(root, checks, desktop=True)
        finally:
            root.chmod(0o700)
            for name in sorted(prepare.DESKTOP_DIRS):
                (root / name).chmod(0o700)
    print(json.dumps({"scope": p["scope"], "releaseAuthorized": False, "start": p["start"],
                      "files": len(checks), "expectedRejections": 10}, sort_keys=True))


if __name__ == "__main__":
    prepare.require(os.name == "posix", "A Linux build host is required")
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    options = parser.parse_args()
    test(options.full, options.scratch)
