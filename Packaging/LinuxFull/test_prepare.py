"""Host-only checks of the local Full companion, optionally using an external ELF directory."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).parent.resolve()))
import prepare


def test(full, directory, scratch):
    t = TestCase()
    p, refs, script = prepare.recipe()
    t.assertTrue(full.is_file() and not full.is_symlink())
    t.assertEqual(prepare.digest(full), p["full"])
    sources = prepare.source_files(directory, p["libraries"]) if directory else None
    with tempfile.TemporaryDirectory(dir=scratch, prefix="full04-") as work:
        root = Path(work) / "Medium"
        prepare.create(root, full, sources, p, refs, script)
        try:
            prepare.inspect(root, refs)
            with t.assertRaisesRegex(ValueError, "new private destination"):
                prepare.create(root, full, sources, p, refs, script)
            t.assertEqual(prepare.digest(root / "StartLinux"), p["start"])
            # Alter only disposable copies. Never start a program from this test.
            lib = root / "lib"
            lib.chmod(0o700)
            unwanted = lib / "unexpected.so"
            unwanted.write_bytes(b"fixture")
            with t.assertRaisesRegex(ValueError, "Unexpected entry"):
                prepare.inspect(root, refs)
            unwanted.unlink()
            lib.chmod(0o500)
            item = lib / next(iter(p["libraries"]))
            item.chmod(0o600)
            with t.assertRaisesRegex(ValueError, "Writable entry"):
                prepare.inspect(root, refs)
            item.write_bytes(b"fixture")
            item.chmod(0o400)
            with t.assertRaisesRegex(ValueError, "File mismatch"):
                prepare.inspect(root, refs)
        finally:
            # Release permissions only on directories created for this temporary test.
            for name in ("", "Full", "Full/payload", "lib"):
                (root / name).chmod(0o700)
    print(json.dumps({"scope": p["scope"], "releaseAuthorized": False, "version": p["version"],
                      "start": p["start"], "files": len(refs), "expectedRejections": 4,
                      "freeAfter": shutil.disk_usage(scratch).free}, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", type=Path, required=True)
    parser.add_argument("--libraries", type=Path)
    parser.add_argument("--scratch", type=Path, required=True)
    options = parser.parse_args()
    test(options.full, options.libraries, options.scratch)
