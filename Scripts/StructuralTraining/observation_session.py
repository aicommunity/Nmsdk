"""Prepare an independent Windows copy for a supervised GUI session (no installation)."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import uuid

root = Path(__file__).resolve().parents[2]
assets = root / "Bin"
configs = assets / "Configs"


def load(path):
    return json.loads(path.read_bytes())


def prepare(build, destination):
    runtime = build / "runtime/Release"
    app = runtime / "NeuroModeler.exe"
    console = runtime / "NeuroModelerConsole.exe"
    for file in (app, console, runtime / "plugins/platforms/qwindows.dll", runtime / "qt.conf"):
        if not file.is_file():
            raise FileNotFoundError(file)
    if destination.is_relative_to(assets.resolve()) or destination.is_relative_to(runtime):
        raise ValueError("Choose a new directory outside Bin and runtime/Release")
    destination.mkdir(parents=True, exist_ok=False)
    data = destination / "Bin"
    programs = data / "Platform/Win"
    programs.mkdir(parents=True)
    identity = "NeuroModelerStudy_" + uuid.uuid4().hex[:12]
    for source in (app, console, runtime / "qt.conf", *runtime.glob("*.dll"), *runtime.glob("*.qm")):
        name = identity + ".exe" if source == app else source.name
        shutil.copyfile(source, programs / name)
    for name in ("plugins", "Styles", "WatchTemplates", "WatchPresets"):
        shutil.copytree(runtime / name, programs / name)
    for name in ("ClDesc", "Help", "WatchPresets", "WatchTemplates", "Configs/NeuronLab",
                 "Configs/StructuralTraining", "Configs/SpikeSamples/NM-Neurons",
                 "Configs/SpikeSamples/STDP/STDP-Simple-01",
                 "Configs/SpikeSamples/NM-AfferentNeurons/NM-AN-00-AfferentModelComparation"):
        shutil.copytree(assets / name, data / name,
                        ignore=shutil.ignore_patterns(".git", "EventsLog", "StatisticLog", "*.lock"))
    catalog = load(configs / "StructuralTraining/Catalog/catalog.json")
    for item in catalog["projects"]:
        folder = Path(item["path"]).parent
        for member in item["files"]:
            relative = folder / member
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError(relative)
            dest = data / "Configs" / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(configs / relative, dest)
    lab = load(configs / "NeuronLab/catalog.json")
    for item in lab["projects"]:
        ini = data / "Configs/SpikeSamples/NM-Neurons" / item["path"]
        if not ini.is_file():
            raise FileNotFoundError(ini)
    ini_text = """[General]
AutoexecLastProjectFlag=0
AutoStartProjectFlag=0
LibrariesPath=../../
ClDescPath=../../ClDesc/
ConfigsMainPath=../../Configs/
WatchPresetsPath=../../WatchPresets/
[Server]
AutostartServer=0
BindAddress=127.0.0.1
[Log]
LogCreationMode=3
DebugMode=0
CoutLogMode=1
"""
    for name in ("NeuroModeler.ini", "NeuroModelerConsole.ini"):
        (programs / name).write_text(ini_text, encoding="ascii")
    for name in ("Lab", "Training"):
        (destination / name).mkdir()
    # Different executable basenames isolate preferences keyed by the Qt app name.
    # The interface language setting is shared by the product.
    launcher = (r"""@echo off
setlocal
cd /d "%~dp0Bin\Platform\Win" || exit /b 1
set "NMSDK_LAB_HOME=%~dp0Lab"
set "NMSDK_TRAINING_USER_DIR=%~dp0Training"
set "NMSDK_LAB_ASSETS=%~dp0Bin\Configs\NeuronLab"
set "NMSDK_LAB_TEST="
set "NMSDK_TEST_WATCH="
set "QT_PLUGIN_PATH=%CD%\plugins"
set "QT_QPA_PLATFORM=windows"
set "QT_SCALE_FACTOR="
set "QT_AUTO_SCREEN_SCALE_FACTOR="
set "QT_SCREEN_SCALE_FACTORS="
set "QT_ENABLE_HIGHDPI_SCALING="
"%CD%\APP_NAME.exe" --select-scenario
""").replace("APP_NAME", identity)
    (destination / "Start.cmd").write_text(launcher, encoding="ascii")
    metadata = dict(name=identity, gui=sha256(app.read_bytes()).hexdigest(),
                    console=sha256(console.read_bytes()).hexdigest(),
                    training=len(catalog["projects"]), neuronLab=len(lab["projects"]))
    (destination / "session.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(destination, metadata)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    prepare(args.build.resolve(), args.destination.resolve())
