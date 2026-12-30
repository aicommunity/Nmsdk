"""Verify original U07 server files; re-read every archived member."""
from pathlib import Path
import hashlib
import socket
import subprocess
import tarfile


def digest(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024*1024), b""):
        h.update(chunk)
    return h.hexdigest()


def checksum(path):
    with path.open("rb") as f:
        return digest(f)


def package():
    native = {"M40": True, "user-X99": False}[socket.gethostname()]
    assert Path.cwd().name == "U07"
    files = set()
    for folder in ("tools", "logs", "protocol"):
        files.update(p for p in Path(folder).rglob("*") if p.is_file() and not p.is_symlink())
    if native:
        for i in ("01", "02"):
            assert Path("logs/build"+i+"/exit").read_text().strip() == "0"
        files.update([Path("src/Tests/Integration/Libraries/"+s)
                      for s in ("CMakeLists.txt", "Unified/U06/Native.cpp")])
        files.add(Path("runtime/Release/NeuroModelerConsole.ini"))
        files.add(Path("runtime/Release/Test_PulseLib_Topology"))
        files.add(Path("src/Libraries/Nmsdk-PulseLib/Core/NFixedTopologyLearner.cpp"))
    else:
        for group, n in {"part01":640, "part02":640, "part03":640, "part04":640,
                         "dev":16, "tune":32}.items():
            data = list(Path("work", group).glob("*.json.gz"))
            assert len(data) == n
            files.update(data)
        files.update(Path("work").glob("*.json"))
    for manifest in sorted(files):
        if manifest.suffix == ".sha256":
            subprocess.run(["sha256sum", "--quiet", "-c", str(manifest)], check=True)
    for group in ("dev", "part01", "part02", "part03", "part04", "prior04",
                  "loss01", "probes02", "prior02", "prior03"):
        inputs = list(Path("work", "native-"+group).glob("*.txt"))
        assert inputs
        files.update(inputs)
        if not native:
            files.add(Path("work", "native-"+group, "counts.json"))
            rows = Path("logs/verified-"+group+".txt").read_text().splitlines()
            assert len(rows) == len(inputs)
            assert {s.split()[0] for s in rows} == {p.stem for p in inputs}
            assert all(float(s.split()[-1]) < 1e-10 for s in rows)
        for src in inputs:
            folder = src.with_suffix("")
            names = ["arrivals.tsv", "trace.tsv", "final.txt", "timing.log"]
            if native:
                names += ["run.err", "run.log"]
                assert "Topology " in (folder/"run.log").read_text()
            assert "Exit status: 0" in (folder/"timing.log").read_text()
            files.update(folder/f for f in names)
    manifest = Path("contents.sha256")
    records = {p.as_posix(): checksum(p) for p in sorted(files)}
    with manifest.open("x") as f:
        for p, h in records.items():
            print(h, p, sep="  ", file=f)
    records[str(manifest)] = checksum(manifest)
    name = Path("U07-native.tar.gz" if native else "U07-comparison.tar.gz")
    with tarfile.open(name, "x:gz", compresslevel=4) as archive:
        for p in records:
            assert not Path(p).is_symlink()
            archive.add(p, recursive=False)
    seen = set()
    with tarfile.open(name, "r|gz") as archive:
        for item in archive:
            assert item.isfile() and item.name not in seen
            assert digest(archive.extractfile(item)) == records[item.name]
            seen.add(item.name)
    assert seen == records.keys()
    print(name, len(seen), name.stat().st_size, checksum(name))


if __name__ == "__main__":
    package()
