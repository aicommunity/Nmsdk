"""Package and re-read server evidence without changing earlier archives."""
import hashlib
from pathlib import Path
import socket
import subprocess
import tarfile


def digest(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024*1024), b""):
        h.update(chunk)
    return h.hexdigest()


def sha(path):
    with path.open("rb") as f:
        return digest(f)


def package():
    host = socket.gethostname()
    role = {"M40": "native", "user-X99": "comparison"}[host]
    root = Path.cwd()
    assert root.name == "U05-18"
    name = "U05-18-20-"+role+".tar.gz"
    files = set()
    for parent in ("tools", "protocol", "logs"):
        files.update(p for p in Path(parent).rglob("*") if p.is_file() and not p.is_symlink())
    if role == "native":
        files.update([Path("src/Tests/Integration/Libraries/"+s)
                      for s in ("CMakeLists.txt", "Unified/U05/Scope/Native.cpp")])
        files.add(Path("runtime/Release/NeuroModelerConsole.ini"))
        files.add(Path("build.sha256"))
        for exe in ("Test_PulseLib_Scope", "Test_PulseLib_Unified"):
            assert Path("runtime/Release/"+exe).is_file()
        for i in ("01", "02", "03"):
            assert Path("logs/build"+i+"/exit").read_text().strip() == "0"
    else:
        for record in ("pre.sha256", "next.sha256", "logs/transfer.sha256", "logs/removal.sha256"):
            subprocess.run(["sha256sum", "--quiet", "-c", record], check=True)
            files.add(Path(record))
        files.update(Path("work").glob("*.json"))
        files.add(Path("work/insert.jsonl"))
        for group, n in (("transfer", 160), ("removal", 160), ("dev", 4), ("tune", 8)):
            rows = list(Path("work", group).glob("*.json.gz"))
            assert len(rows) == n
            files.update(rows)
        for group in ("dev", "transfer", "removal"):
            log = Path("logs/verified-"+group+".txt")
            assert len(log.read_text().splitlines()) == len(list(Path("work/native-"+group).glob("*.txt")))
    for group in ("native-dev", "native-transfer", "native-removal",
                  "edges-transfer", "edges-removal", "insert-removal"):
        inputs = list(Path("work", group).glob("*.txt"))
        assert inputs
        files.update(inputs)
        for src in inputs:
            folder = src.with_suffix("")
            names = ["trace.tsv", "steps.txt", "final.txt", "timing.log"]
            if role == "native":
                names += ["run.err", "run.log"]
                assert "Scope probes " in (folder/"run.log").read_text()
            assert "Exit status: 0" in (folder/"timing.log").read_text()
            files.update(folder/f for f in names)
    manifest = Path("contents.sha256")
    records = {p.as_posix(): sha(p) for p in sorted(files)}
    with manifest.open("x") as f:
        for p, h in records.items():
            print(h, p, sep="  ", file=f)
    records[str(manifest)] = sha(manifest)
    with tarfile.open(name, "x:gz", compresslevel=4) as archive:
        for path in records:
            assert not Path(path).is_symlink()
            archive.add(path, recursive=False)
    seen = set()
    with tarfile.open(name, "r|gz") as archive:
        for member in archive:
            assert member.isfile() and member.name not in seen
            assert digest(archive.extractfile(member)) == records[member.name]
            seen.add(member.name)
    assert seen == records.keys()
    print(name, len(seen), Path(name).stat().st_size, sha(Path(name)))


if __name__ == "__main__":
    package()
