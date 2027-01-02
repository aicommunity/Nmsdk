"""Create an internal source snapshot for isolated baseline builds, never a distribution."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile

from progress import DOC, ROOT, git, require

# Export the specified Git objects, not local build products, user data or current HEAD.
ROOT_PATHS = (
    "App", "cmake", "CMakeLists.txt", "CMakePresets.json", "GUI", "Tests",
    "Scripts/StructuralTraining", "Scripts/NeuronLab", "Scripts/ClassicStructTrain/replay.cpp",
    "vcpkg.json", "vcpkg-overlay-ports", "vcpkg-overlay-triplets", "license.txt",
    "Docs/GUI/ExperimentCatalog/Results/IrisCompatibility/Iris2022.json",
    "Docs/Audit/Neuron-Models-Comparison/Reference-Neuron/Signals/Fig5.npz",
    "Libraries/Libraries.cpp", "Libraries/Libraries.h",
    "Libraries/Libraries_con.cpp", "Libraries/Libraries_con.h",
)
BIN_PATHS = (
    "Configs/NeuronLab", "Configs/SpikeSamples/NM-Neurons/Article2022/Fig5",
    "Configs/StructuralTraining/Catalog", "ClDesc/PulseLibrary/Naming.json", "Help", "Styles", "WatchPresets", "WatchTemplates",
)
REQUIRED = set(ROOT_PATHS) - {"App", "cmake", "GUI", "Tests", "Scripts/StructuralTraining",
                             "Scripts/NeuronLab", "vcpkg-overlay-ports", "vcpkg-overlay-triplets"}
REQUIRED.update({"Bin/ClDesc/PulseLibrary/Naming.json",
                 "App/NeuroModeler/main.cpp", "App/NeuroModelerConsole/main.cpp",
                 "Bin/Configs/NeuronLab/References/Fig5.dat",
                 "Bin/Configs/StructuralTraining/Catalog/catalog.json",
                 "Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5/project.ini"})


def export(path):
    manifest = json.loads((DOC / "baseline.json").read_text(encoding="utf-8"))
    repos = manifest["repositories"]
    base = repos[0]["base"]
    pins = {row.split("\t")[1]: row.split()[2]
            for row in git(ROOT, "ls-tree", "-r", base).splitlines()
            if row.startswith("160000 commit ")}
    require(pins == {r["path"]: r["base"] for r in repos[1:]}, "source/gitlink mismatch")
    with path.open("xb") as dest:
        try:
            with gzip.GzipFile(filename="", fileobj=dest, mode="wb", compresslevel=2, mtime=0) as gz:
                with tarfile.open(fileobj=gz, mode="w|") as archive:
                    write_sources(archive, repos, manifest)
        except BaseException:
            dest.close()
            path.unlink()
            raise
    print(hashlib.sha256(path.read_bytes()).hexdigest(), path)


def write_sources(archive, repos, manifest):
    seen = set()
    for entry in repos:
        name, commit = entry["path"], entry["base"]
        repo = ROOT / name
        prefix = "" if name == "." else name + "/"
        if name == ".":
            paths = [*ROOT_PATHS, *git(repo, "ls-tree", "-r", "--name-only", commit, "--",
                                       "Scripts/ClassicStructTrain").splitlines()]
            paths = [p for p in paths if not p.startswith("Scripts/ClassicStructTrain/")
                     or p.endswith((".inc", ".cpp", ".h"))]
        elif name == "Bin":
            paths = BIN_PATHS
        else:
            paths = [p for p in git(repo, "ls-tree", "--name-only", commit).splitlines()
                     if p not in ("Docs", "Docs.old", "Firmware") and not p.startswith(".")]
        cmd = ["git", "-c", "core.autocrlf=false", "archive", "--format=tar",
               "--prefix=" + prefix, commit, "--", *dict.fromkeys(paths)]
        with subprocess.Popen(cmd, cwd=repo, stdout=subprocess.PIPE) as proc:
            with tarfile.open(mode="r|", fileobj=proc.stdout) as entries:
                for member in entries:
                    if member.isdir():
                        continue
                    require(member.isfile() and member.name not in seen,
                            f"unexpected archive entry: {member.name}")
                    seen.add(member.name)
                    archive.addfile(member, entries.extractfile(member))
            proc.stdout.read()
            require(proc.wait() == 0, f"cannot export {name}")
        required = {prefix + "CMakeLists.txt"} if name != "Bin" else set()
        require(required <= seen, f"missing CMakeLists.txt in {name}")
    require(REQUIRED <= seen, f"missing required inputs: {sorted(REQUIRED - seen)}")
    meta = tarfile.TarInfo("Docs/ResearchPortal/baseline.json")
    data = (json.dumps(manifest, indent=2) + "\n").encode()
    meta.size = len(data)
    archive.addfile(meta, io.BytesIO(data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    export(parser.parse_args().archive)
