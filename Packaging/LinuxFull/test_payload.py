"""Tiny, disposable fixtures. No package is approved or executed by this test."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest
import warnings
import zipfile

sys.path.insert(0, str(Path(__file__).parent.resolve()))
import prepare

NAME = "libTest.so.1"
MEMBER = "Bin/Platform/Linux/lib/" + NAME
GOOD = b"library"
HASH = sha256(GOOD).hexdigest()


class PayloadTest(unittest.TestCase):
    def stage(self, *, mode=0o100644, members=(MEMBER,), archived=GOOD, indexed=HASH,
              part="base", extra=None, wrong_index=False, wrong_base=False):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        tree = Path(scratch.name)
        media = tree / "Full"
        (media / "payload").mkdir(parents=True)
        (tree / "lib").mkdir()
        base = media / "payload/base.zip"
        with zipfile.ZipFile(base, "x") as z, warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Duplicate name:", category=UserWarning)
            for name in members:
                info = zipfile.ZipInfo(name)
                info.create_system = 3
                info.external_attr = mode << 16
                z.writestr(info, archived)
        descriptor = dict(size=len(GOOD), sha256=indexed, executable=False, part=part)
        files = {k: descriptor for k in members}
        if extra:
            files[extra] = descriptor
        package = dict(path="payload/base.zip", size=base.stat().st_size, sha256=prepare.digest(base))
        if wrong_base:
            package["sha256"] = "0"*64
        meta = dict(qt="fixture", target="local", version="sample")
        body = dict(**meta, schema=1, files=files, parts=dict(base=package))
        layout = media / "layout.json"
        layout.write_bytes(json.dumps(body).encode())
        pins = {"payload/base.zip": prepare.digest(base), "layout.json": prepare.digest(layout)}
        if wrong_index:
            pins["layout.json"] = "0"*64
        profile = dict(**meta, media=pins, libraries={NAME: dict(size=len(GOOD), sha256=HASH)})
        return tree, profile

    def test_extract_only_pinned_library(self):
        tree, p = self.stage(members=("Bin/Platform/Developer-Linux/lib/" + NAME, MEMBER, "other"))
        prepare.payload_libraries(tree, p)
        self.assertEqual([(x.name, x.read_bytes()) for x in (tree / "lib").iterdir()], [(NAME, GOOD)])
        with self.assertRaises(FileExistsError):
            prepare.payload_libraries(tree, p)

    def test_reject(self):
        for error, options in [
            ("Media SHA-256", dict(wrong_index=True)),
            ("Base descriptor", dict(wrong_base=True)),
            ("Base entries", dict(members=(MEMBER, MEMBER))),
            ("Base entries", dict(extra="absent")),
            ("Library descriptor", dict(members=("Bin/Platform/Developer-Linux/lib/" + NAME,))),
            ("Library descriptor", dict(indexed="0"*64)),
            ("Library descriptor", dict(members=(), part="developer")),
            ("Library entry", dict(mode=0o120777)),
            ("Library entry", dict(mode=0o100755)),
            ("Library entry", dict(archived=GOOD[:-1])),
            ("Library SHA-256", dict(archived=b"changed")),
        ]:
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, error):
                prepare.payload_libraries(*self.stage(**options))


if __name__ == "__main__":
    unittest.main()
