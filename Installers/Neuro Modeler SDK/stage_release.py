"""Stage the x64 Release runtime and tracked sample data into an empty folder."""
from pathlib import Path
import argparse, shutil, subprocess

here = Path(__file__).resolve().parent
repo = here.parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("runtime", type=Path)
parser.add_argument("crt", type=Path)
parser.add_argument("destination", type=Path)
args = parser.parse_args()
out = args.destination.resolve()
out.mkdir(parents=True, exist_ok=False)
project = here / "NeuroModelerQt.aip"
shutil.copy2(project, out)
version = next(s.split(b"=", 1)[1] for s in project.read_bytes().splitlines() if s.startswith(b"AppVersion="))
base = out / "InstallSourcesQt" / "Bin"
win = base / "Platform/Win"
win.mkdir(parents=True)
for app in ("NeuroModeler", "NeuroModelerConsole"):
    exe = args.runtime / (app + ".exe")
    if version + b"\0" not in exe.read_bytes():
        raise ValueError(f"{exe} does not contain {version!r}")
    shutil.copy2(exe, win)
    shutil.copy2(repo / "Bin/Platform/Win" / (app + ".ini"), win)
for src in (args.runtime, args.crt):
    for dll in src.glob("*.dll"):
        shutil.copy2(dll, win)
for name in ("plugins", "Styles"):
    shutil.copytree(args.runtime / name, win / name)
shutil.copy2(args.runtime / "qt.conf", win)
samples = ["Configs/SpikeSamples/" + name for name in ("MC0-RCN", "MC-Muscles", "NM-Neurons")]
files = subprocess.check_output(["git", "-C", str(repo / "Bin"), "ls-files", "-z", "--",
                                 "ClDesc", "Help", "Docs", "Styles", "WatchPresets", *samples])
for name in files.decode().strip("\0").split("\0"):
    target = base / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(repo / "Bin" / name, target)
for name in ("Help/ru/index.html", "Platform/Win/plugins/platforms/qwindows.dll",
             "Platform/Win/msvcp140.dll", "Platform/Win/vcruntime140.dll",
             "Configs/SpikeSamples/NM-Neurons/Article2022/Fig5/project.ini"):
    if not (base / name).is_file():
        raise FileNotFoundError(name)
print(len(list(base.rglob("project.ini"))), "projects")

# Actual Installer Free 5.6 reads SourceFolder instead of SourceDir.
text = project.read_text(encoding="utf-8-sig").replace("Version=6.5", "Version=5.6")
text = text.replace("SourceDir=.\\InstallSourcesQt", f"SourceFolder={base.parent}\nExistMode=1\nNotRemove=0")
text = text.replace("SetupFolder=.", f"SetupFolder={out}").replace("SetupFile=.\\", f"SetupFile={out}\\")
text = text.replace("TotalFiles=1\n", "FilesCount=-1\nAdditionalFiles=0\n")
text = text[:text.index("[Files]")] + text[text.index("[License]"):]
(out / "release.aip").write_text(text, encoding="mbcs")
