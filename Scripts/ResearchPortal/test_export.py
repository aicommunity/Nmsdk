"""Verify the archive input boundary without starting CMake or a model."""
import hashlib
import io
from pathlib import Path
import tarfile
import tempfile
import unittest

from build_linux import unpack

META = "Docs/ResearchPortal/baseline.json"
DATA = b'{"repositories":[{"path":".","base":"82e3b681dfa4e1d2bab7af6d856df8d33d6b8011"}]}'


class LinuxBuildInputs(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name) / "src"
        self.archive = Path(work.name) / "input.tar.gz"

    def export(self, *files):
        with tarfile.open(self.archive, "w:gz") as out:
            for name, data in files:
                item = tarfile.TarInfo(name)
                if data is None:
                    item.type = tarfile.SYMTYPE
                    item.linkname = META
                else:
                    item.size = len(data)
                out.addfile(item, None if data is None else io.BytesIO(data))
        return hashlib.sha256(self.archive.read_bytes()).hexdigest()

    def test_extract_exact_bytes(self):
        digest = self.export((META, DATA), ("project.ini", b"one\r\ntwo\n"))
        bases = unpack(self.archive, digest, self.root)
        self.assertEqual(bases["."], "82e3b681dfa4e1d2bab7af6d856df8d33d6b8011")
        self.assertEqual((self.root / "project.ini").read_bytes(), b"one\r\ntwo\n")

    def test_wrong_digest_prevents_extraction(self):
        self.export((META, DATA))
        with self.assertRaises(ValueError):
            unpack(self.archive, "0" * 64, self.root)
        self.assertFalse((self.root / META).exists())

    def test_reject_duplicate_paths(self):
        digest = self.export((META, DATA), (META, DATA))
        with self.assertRaises(FileExistsError):
            unpack(self.archive, digest, self.root)

    def test_reject_nonlocal_path(self):
        digest = self.export(("../unexpected", b"invalid"), (META, DATA))
        with self.assertRaises(ValueError):
            unpack(self.archive, digest, self.root)
        self.assertFalse((self.root.parent / "unexpected").exists())

    def test_reject_link(self):
        digest = self.export((META, DATA), ("link", None))
        with self.assertRaises(ValueError):
            unpack(self.archive, digest, self.root)

    def test_missing_manifest(self):
        digest = self.export(("README", b"partial"))
        with self.assertRaises(FileNotFoundError):
            unpack(self.archive, digest, self.root)


if __name__ == "__main__":
    unittest.main()
