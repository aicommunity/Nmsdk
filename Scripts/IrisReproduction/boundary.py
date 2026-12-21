"""Rebuild the computational units at the integration boundary using the local Release SDK.

The only differences under Rdk/Core and App/NeuroModelerConsole are checked below.
The build reuses the GUI, packaging and build metadata of the host SDK. No checkout.
"""

import io
import re
import shutil
import subprocess as sp
import zipfile
from pathlib import Path

from check import getexe, run
from record import recording
from variant import build, root, tools

rev = "91fbfcb705"
target = "merge91"
folder = build / target
pulse = Path("Libraries/Nmsdk-PulseLib")
rdk = Path("Rdk")
app = Path("App/NeuroModelerConsole")


def git(repo, *args):
    return sp.check_output(["git", "-C", str(repo), *args])


def pin(mod):
    return git(root, "rev-parse", rev + ":" + mod.as_posix()).decode().strip()


def extract(repo, revision, *paths):
    dest = folder / repo
    dest.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(
        io.BytesIO(git(repo, "archive", "--format=zip", revision, "--", *paths))
    ) as z:
        for entry in z.infolist():
            if entry.is_dir():
                continue
            path = dest / entry.filename
            assert path.resolve().is_relative_to(dest.resolve())
            data = z.read(entry)
            if not path.exists() or path.read_bytes() != data:
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(data)


def prepare():
    assert pin(pulse).startswith("f467334") and pin(rdk).startswith("92beed009")
    assert set(
        git(rdk, "diff", "--name-only", pin(rdk), "--", "Core").decode().splitlines()
    ) <= {"Core/Application/UApplication.cpp"}
    assert set(
        git(root, "diff", "--name-only", rev, "--", app.as_posix())
        .decode()
        .splitlines()
    ) <= {
        "App/NeuroModelerConsole/main.cpp",
        "App/NeuroModelerConsole/NeuronLabWorker.h",
    }
    extract(pulse, pin(pulse), "Core", "Deploy")
    # The registration unit includes sibling headers by relative path before NPulseLibrary.
    motion = Path("Libraries/Nmsdk-MotionControlLib")
    extract(motion, pin(motion), "Core/*.h", "Deploy/Include")
    extract(rdk, pin(rdk), "Core/Application/UApplication.cpp")
    extract(
        Path("."),
        rev,
        app.as_posix(),
        "Libraries/Libraries.h",
        "Libraries/Libraries.cpp",
    )
    raw = (build / "build.ninja").read_text("utf8")
    edges = {}
    for m in re.finditer(
        r"^build (.+?): (CXX_[^\n]+(?:\n  [^\n]+)*)", raw, re.MULTILINE
    ):
        edges[m[1]] = re.sub(r" \|\| [^\n]+", "", m[0])

    def find(s):
        (k,) = [k for k in edges if k.endswith("\\" + s)]
        return k

    def output(edge, old, new):
        edge = edge.replace(old, new)
        edge = re.sub("  POST_BUILD = .*", "  POST_BUILD = cd .", edge)
        for k in ("OBJECT_DIR", "OBJECT_FILE_DIR"):
            edge = re.sub("  " + k + " = .*", "  " + k + " = " + target, edge)
        return edge

    text = ["builddir = " + target + "\ninclude CMakeFiles/rules.ninja"]
    lib = find("Nmsdk-PulseLib.core.lib")
    altlib = target + r"\Pulse.lib"
    src = output(edges[lib], lib, altlib)
    exe = find("NeuroModelerConsole.exe")
    altexe = target + r"\Console.exe"
    link = output(edges[exe], exe, altexe).replace(lib, altlib)
    link = re.sub("  TARGET_IMPLIB = .*", "  TARGET_IMPLIB = merge91/Console.lib", link)
    link = re.sub("  TARGET_PDB = .*", "  TARGET_PDB = merge91/Console.pdb", link)
    extra = []
    built = []
    for obj, edge in edges.items():
        if not obj.endswith(".cpp.obj") or not (
            obj in src or obj in link or obj.endswith("UApplication.cpp.obj")
        ):
            continue
        rel = Path(edge.splitlines()[0].split(" ")[-1].replace("$:", ":")).relative_to(
            root
        )
        if rel.parent == pulse / "Core":
            if not (folder / rel).is_file():
                assert rel.name in (
                    "StructuralTraining.cpp",
                    "StructuralTrainingSession.cpp",
                    "NClassifierDynamicsRecorder.cpp",
                )
                src = src.replace(" " + obj, "")
                continue
            built.append(rel.name)
        elif rel not in [
            app / "main.cpp",
            Path("Libraries/Libraries.cpp"),
            rdk / "Core/Application/UApplication.cpp",
        ]:
            continue
        new = target + "\\" + rel.name + ".obj"
        compiled = output(edge, obj, new).replace(
            str(root / rel).replace(":", "$:"), str(Path(target) / rel)
        )
        compiled = compiled.replace(
            "  INCLUDES = ",
            '  INCLUDES = -I"'
            + str(folder / pulse / "Core")
            + '" -I"'
            + str(root / rel.parent)
            + '" ',
        )
        text.append(compiled)
        src = src.replace(obj, new)
        if rel.parent == pulse / "Core":
            continue
        if rel.parts[0] == "Rdk":
            extra.append(new)
        else:
            assert obj in link, rel
            link = link.replace(obj, new)
    print("Rebuilt core units", len(built), flush=True)
    assert len(built) == 80 and len(extra) == 1
    assert {f.name for f in (folder / pulse / "Core").glob("*.cpp")} >= set(built)
    marker = "LINKER__NeuroModelerConsole_Release "
    link = link.replace(marker, marker + " ".join(extra) + " ")
    text.extend([src, link])
    (folder / "run.ninja").write_text("\n\n".join(text) + "\n", "utf8")


if __name__ == "__main__":
    prepare()
    env = Path(
        "C:/Program Files/Microsoft Visual Studio/2022/Community/VC/Auxiliary/Build/vcvars64.bat"
    )
    sp.run(
        f'call "{env}" >nul && ninja -j 2 -f merge91\\run.ninja merge91\\Console.exe',
        shell=True,
        cwd=build,
        check=True,
    )
    deps = sp.check_output(
        ["ninja", "-f", r"merge91\run.ninja", "-t", "deps"], cwd=build
    )
    assert b"../../Libraries/Nmsdk-PulseLib/Core/" not in deps
    label = "merge91core"
    dest = tools / label
    dest.mkdir(exist_ok=True, parents=True)
    for f in getexe("head").parent.glob("*.dll"):
        shutil.copyfile(f, dest / f.name)
    binary = dest / "NeuroModelerConsole.exe"
    if binary.exists():
        assert binary.read_bytes() == (folder / "Console.exe").read_bytes(), (
            "Use a fresh IRIS_WORK directory for the new binary"
        )
    else:
        shutil.copyfile(folder / "Console.exe", binary)
    recording(label, "fan-clean", 0.005)
    run(label)
