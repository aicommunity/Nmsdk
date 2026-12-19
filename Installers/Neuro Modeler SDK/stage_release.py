"""Stage the x64 Release runtime and tracked sample data into an empty folder."""
from pathlib import Path
import argparse, shutil, subprocess, hashlib, json, os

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
                                 "ClDesc", "Help", "Docs", "Styles", "WatchPresets", "WatchTemplates", "Configs/NeuronLab", "Configs/StructuralTraining/Catalog", *samples])
for name in files.decode().strip("\0").split("\0"):
    target = base / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(repo / "Bin" / name, target)
# Include exactly the projects registered for interactive use, with their original paths.
cfg = base / "Configs"
training = json.loads((cfg / "StructuralTraining/Catalog/catalog.json").read_text("utf-8-sig"))
neurons = json.loads((cfg / "NeuronLab/catalog.json").read_text("utf-8-sig"))
inventory = {}
def check_path(path):
    if path.is_absolute() or ".." in path.parts or path.drive:
        raise ValueError(path)
for p in training["projects"]:
    ini = Path(p["path"])
    check_path(ini)
    for leaf, expected in p["files"].items():
        rel = ini.parent / leaf
        check_path(rel)
        source = repo / "Bin/Configs" / rel
        data = source.read_bytes()
        if hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest() != expected:
            raise ValueError(f"Stale catalog entry: {rel}")
        target = cfg / rel
        target.parent.mkdir(exist_ok=True, parents=True)
        if target.exists() and target.read_bytes() != data:
            raise ValueError(f"Conflict: {rel}")
        shutil.copy2(source, target)
        inventory[rel.as_posix()] = expected
    if not (cfg / ini).is_file():
        raise FileNotFoundError(ini)
for p in neurons["projects"]:
    ini = Path(p["path"])
    check_path(ini)
    for fixture in (cfg / "SpikeSamples/NM-Neurons" / ini,
                    cfg / "NeuronLab/References" / (p["name"] + ".json"),
                    cfg / "NeuronLab/References" / (p["name"] + ".dat")):
        if not fixture.is_file():
            raise FileNotFoundError(fixture)
# Use the versioned bilingual manual shipped by Bin, including the mode switcher.
for locale in ("ru", "en"):
    for page in ("index", "designer", "neuron-lab", "training", "training-controls",
                 "training-data", "training-history", "training-plots", "keyboard-shortcuts"):
        doc = base / "Help" / locale / (page + ".html")
        if not doc.is_file() or not doc.stat().st_size:
            raise FileNotFoundError(doc)
sizes = (len(neurons["projects"]),len(training["projects"]),len({p["path"] for p in training["projects"]}),len(inventory))
if sizes != (68,272,270,1427):
    raise ValueError(sizes)
(out / "catalog-files.json").write_text(json.dumps(inventory,indent=2),encoding="utf-8")
print("Neurons, training, unique projects, dependencies:",sizes)
for name in ("Help/ru/index.html", "Platform/Win/plugins/platforms/qwindows.dll",
             "Platform/Win/msvcp140.dll", "Platform/Win/vcruntime140.dll",
             "Configs/SpikeSamples/NM-Neurons/Article2022/Fig5/project.ini"):
    if not (base / name).is_file():
        raise FileNotFoundError(name)
print(len(list(base.rglob("project.ini"))), "projects")

# Actual Installer 6.5 requires absolute paths in its working project.
text = project.read_text(encoding="utf-8-sig")
text = text.replace(r"=.\InstallSourcesQt", "=" + str(base.parent)).replace("SetupFolder=.", "SetupFolder=" + str(out))
text = text.replace("SetupFile=.\\", "SetupFile=" + str(out) + os.sep)
(out / project.name).write_text(text, encoding="utf-8-sig")
