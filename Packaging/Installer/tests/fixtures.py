"""Build disposable, intentionally non-executable miniature packages with the production writer."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile


def unpack(container, dest):
    # Only the outer shell created by this script. The installer reads the inner streams.
    with zipfile.ZipFile(container) as archive:
        archive.extractall(dest)


def prepare(home, layout, target):
    qt = {"win-x64-qt5": "5.15.2", "linux-x64-qt5": "5.15.3", "linux-x64-qt6": "6.2.4"}[target]
    suffix = ".exe" if target.startswith("win") else ""
    setup = "NeuroModelerSetup" + suffix
    pins = {}
    for ver in (1, 2, 3):
        release = home / f"v{ver}"
        material = release / "ingredients"
        material.mkdir(parents=True)
        plan = dict(target=target, version=f"1.0.{ver}", qt=qt, files={})
        for part, file, payload, program in [
            ("bootstrap", setup, b"FAKE SETUP, never run", True),
            ("base", "Bin/Mock" + suffix, f"NOT-A-PROGRAM-{ver}".encode(), True),
            ("base", "Bin/Help/article.html", b"<p>Documentation</p>", False),
            ("base", "Bin/Example/Description.rtf", b"", False),
            ("base", "Bin/Example/input.dat", bytes(range(256)) * 600, False),
            ("developer", "Developer/Example.h", f"// Sample {ver}\n".encode(), False),
            ("developer", "Portal/Developer/Mock" + suffix, b"NOT AN EXECUTABLE", True),
        ]:
            path = material / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
            plan["files"][file] = dict(root="sample", part=part, path=file, executable=program,
                                       size=len(payload), sha256=layout.digest(payload))
        archives = release / "archives"
        generated = layout.create(plan, {"sample": material}, archives)
        for media in ("Lite", "Full"):
            unpack(archives / f"{media}.zip", release / media)
        pins[f"v{ver}"] = generated["layoutSha256"]

    original = home / "v1/Full"
    for case in ("foreign", "bad-setup", "bad-part", "wrong-index", "unsafe", "collision",
                 "nested", "wrong-platform", "bad-flag", "wrong-link", "bad-zip-name",
                 "bad-zip-central", "duplicate-keys", "empty", "wrong-case", "unexpected-dir",
                 "traversal", "reserved", "bad-crc", "extra-zip-byte", "fake-hash", "invalid-mode"):
        folder = home / case
        shutil.copytree(original, folder)
        pin = pins["v1"]
        index = folder / "layout.json"
        doc = layout.load(index)
        package = folder / "payload/base.zip"
        member = "Bin/Help/article.html"
        repin = True
        if case in ("bad-zip-name", "bad-zip-central", "bad-crc", "extra-zip-byte", "invalid-mode"):
            raw = bytearray(package.read_bytes())
            if case == "bad-zip-name":
                raw[30] = ord("X")
            elif case == "bad-zip-central":
                raw[raw.index(b"PK\x01\x02") + 46] ^= 1
            elif case == "bad-crc":
                raw[raw.index(b"PK\x07\x08") + 4] ^= 1
            elif case == "invalid-mode":
                raw[raw.index(b"PK\x01\x02") + 40] ^= 1
            else:
                raw.extend(b"x")
            package.write_bytes(raw)
            doc["parts"]["base"].update(size=len(raw), sha256=layout.digest(raw))
            doc["parts"]["developer"]["requiresBase"] = layout.digest(raw)
        elif case == "foreign":
            (folder / "other.txt").write_bytes(b"other")
        elif case == "bad-setup":
            (folder / setup).write_bytes(b"X" * (folder / setup).stat().st_size)
        elif case == "bad-part":
            path = folder / "payload/developer.zip"
            path.write_bytes(path.read_bytes()[:-1] + b"Y")
        elif case == "wrong-index":
            doc["version"] = "9.0.0"
            repin = False
        elif case in ("unsafe", "nested", "collision", "traversal", "reserved"):
            replacement = {"unsafe": "C:/bad", "nested": "Bin/Help", "collision": "BIN/HELP/Article.html",
                           "traversal": "Bin/../bad.xml", "reserved": "Bin/CON.xml"}[case]
            doc["files"][replacement] = doc["files"]["Bin/Example/Description.rtf"]
        elif case == "wrong-platform":
            doc["target"] = "other"
        elif case == "bad-flag":
            doc["files"][member]["executable"] = 1
        elif case == "wrong-link":
            doc["parts"]["developer"]["requiresBase"] = "a"*64
        elif case == "empty":
            doc["files"][member]["size"] = 0
        elif case == "wrong-case":
            src = folder / "payload"
            src.rename(folder / "renaming")
            (folder / "renaming").rename(folder / "Payload")
        elif case == "unexpected-dir":
            (folder / "junk").mkdir()
        elif case == "fake-hash":
            doc["files"][member]["sha256"] = "b" * 64
        data = layout.document(doc)
        if case == "duplicate-keys":
            data = data.replace(b'"schema":1', b'"schema":1,"schema":1')
        index.write_bytes(data)
        if repin:
            pin = layout.digest(data)
        pins[case] = pin
    (home / "pins.txt").write_text("".join(f"{key} {pin}\n" for key, pin in pins.items()), encoding="ascii")
    (home / "outside").mkdir()
    (home / "outside/article.html").write_bytes(b"<p>Documentation</p>")
    (home / "sentinel").write_bytes(b"participant project")
    (home / "applications").mkdir(mode=0o700)
    if target.startswith("win"):
        # A local user-created junction is also a reparse point. No elevation.
        subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", "linked", "outside"], cwd=home, check=True)
    else:
        (home / "linked").symlink_to(home / "outside", target_is_directory=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layout", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--test", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.layout.resolve()))
    import layout
    targets = ("win-x64-qt5",) if sys.platform == "win32" else ("linux-x64-qt5", "linux-x64-qt6")
    for target in targets:
        home = Path(tempfile.mkdtemp(prefix="mini-", dir=args.work.resolve()))
        print("Fixture:", home, flush=True)
        prepare(home, layout, target)
        result = subprocess.run([args.test.resolve(), target], cwd=home, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=100)
        (home / "checks.log").write_bytes(result.stdout)
        print(result.stdout.decode("utf-8", "replace"), flush=True)
        result.check_returncode()
        if (home / "sentinel").read_bytes() != b"participant project":
            raise ValueError("unrelated project changed")
        if (home / "outside/article.html").read_bytes() != b"<p>Documentation</p>":
            raise ValueError("linked target changed")
        print("Verified preserved files.", flush=True)
        args_ = [args.test.resolve(),target]
        log = []
        def run(mode, code=0):
            attempt = subprocess.run([*args_, mode], cwd=home, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, timeout=30)
            output = attempt.stdout.decode("utf-8", "replace")
            log.append(f"{mode}: {attempt.returncode}\n" + output)
            print(log[-1], flush=True)
            if attempt.returncode != code:
                raise RuntimeError("unexpected child status")
        run("create")
        with subprocess.Popen([*args_, "hold"], cwd=home, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              text=True, encoding="utf-8") as holder:
            try:
                if holder.stdout.readline().strip() != "LOCKED":
                    raise RuntimeError("could not open simulated session")
                run("busy")
            finally:
                holder.communicate("\n", timeout=10)
            if holder.returncode:
                raise RuntimeError("unexpected session failure")
        run("interrupt", 77)
        run("recover")
        (home / "process.log").write_text("\n".join(log),encoding="utf-8")


if __name__ == "__main__":
    main()
