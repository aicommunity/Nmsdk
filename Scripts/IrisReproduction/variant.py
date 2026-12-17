"""Build a diagnostic console with selected replacement translation units.
Uses the actual CMake Release flags and libraries, leaves production objects untouched.
"""

import os
import re
import subprocess
from pathlib import Path

from check import work

root = Path.cwd()
build = Path(
    os.environ.get("IRIS_BUILD", "build/win-vs2022-ninja-release-localqt")
).resolve()
core = root / "Libraries/Nmsdk-PulseLib/Core"

tools = work / "tools"


def edge(file):
    text = (build / "build.ninja").read_text("utf8")
    matches = [
        s
        for s in text.split("\n\n")
        if re.search(r"^build .*?\\" + re.escape(file) + r": ", s, re.MULTILINE)
    ]
    assert len(matches) == 1, file
    s = "build " + matches[0].split("\nbuild ")[-1].removeprefix("build ")
    s = re.sub(r" \|\| [^\n]+", "", s)
    return re.sub("  POST_BUILD = .*", "  POST_BUILD = cd .", s)


def source(name, rev=""):
    if rev:
        return subprocess.check_output(
            ["git", "-C", str(core), "show", rev + ":Core/" + name + ".cpp"]
        ).decode("utf-8-sig")
    return (core / (name + ".cpp")).read_text("utf-8-sig")


def generate(label, units):
    out = build / ("iris-" + label)
    out.mkdir(exist_ok=True)
    text = "builddir = " + out.name + "\ninclude CMakeFiles/rules.ninja\n"
    inputs = []
    for name, s in units.items():
        if isinstance(s, Path):
            assert s.is_file(), s
            inputs.append(str(s.relative_to(build)))
            continue
        directory = root / "Rdk/Core/Engine" if name.startswith("U") else core
        f = name + ".cpp"
        src = out / f
        if not src.is_file() or src.read_text("utf-8-sig") != s:
            src.write_text(s, "utf-8-sig")
        obj = str(src.relative_to(build)) + ".obj"
        rule = edge(f + ".obj")
        rule = re.sub(
            r"^build .+?\.obj: ", lambda m, obj=obj: "build " + obj + ": ", rule
        )
        rule = rule.replace(
            str(directory).replace(":", "$:") + "\\" + f, str(src.relative_to(build))
        )
        rule = rule.replace("  INCLUDES = ", '  INCLUDES = -I"' + str(directory) + '" ')
        text += rule + "\n\n"
        inputs.append(obj)
    rule = edge("NeuroModelerConsole.exe")
    rule = rule.replace(
        rule.split("build ")[1].split(": ")[0], out.name + "\\Replay.exe"
    )
    rule = rule.replace(
        "LINKER__NeuroModelerConsole_Release ",
        "LINKER__NeuroModelerConsole_Release " + " ".join(inputs) + " ",
    )
    rule = re.sub(
        "  TARGET_(FILE|IMPLIB|PDB) = .*",
        lambda m: (
            "  TARGET_"
            + m[1]
            + " = "
            + out.name
            + "\\Replay."
            + {"FILE": "exe", "IMPLIB": "lib", "PDB": "pdb"}[m[1]]
        ),
        rule,
    )
    rule = re.sub("  OBJECT_DIR = .*", "  OBJECT_DIR = " + out.name, rule)
    text += rule + "\n"
    (out / "replay.ninja").write_text(text, "utf8")
    return out


def compile_units(label, units):
    out = generate(label, units)
    env = (
        Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        / "Microsoft Visual Studio/2022/Community/VC/Auxiliary/Build/vcvars64.bat"
    )
    cmd = f'call "{env}" >nul && ninja -j 2 -f {out.name}\\replay.ninja {out.name}\\Replay.exe'
    subprocess.run(cmd, shell=True, cwd=build, check=True)
    import shutil

    dest = tools / label
    dest.mkdir(parents=True, exist_ok=True)
    for f in (tools / "head").glob("*.dll"):
        if not (dest / f.name).exists():
            shutil.copyfile(f, dest / f.name)
    shutil.copyfile(out / "Replay.exe", dest / "NeuroModelerConsole.exe")
