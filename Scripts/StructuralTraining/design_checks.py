"""Run after probe.py BUILD --layout. Each project is a disposable Fig5 copy."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
build = Path(sys.argv[1]).resolve()
out = build / sys.argv[2]
out.mkdir(parents=True, exist_ok=False)
runtime = build / 'runtime/Release'
qt = Path(os.environ.get("QT_ROOT", "C:/Qt/5.15.2/msvc2019_64"))
failed = []
watch = "--watch" in sys.argv
driver = "WatchChannelChecks.exe" if watch else "GuiLayoutAudit.exe"
cases = ("watch",) if watch else ("cancel", "keys", "failed", "description", "save", "reopen", "discard", "rename")
address = "--address" in sys.argv
copy = "--copy" in sys.argv
description = "--description" in sys.argv
native = "--native-dialog" in sys.argv
if native and (not copy or sys.platform != "win32"):
    raise SystemExit("Use --native-dialog with --copy on Windows")
if copy or address or description:
    if watch or "--recovery" in sys.argv or sum((copy, address, description)) != 1:
        raise SystemExit('Run --copy, --description or --address separately')
    cases = ("description",) if description else ("address",) if address else ("snapshot", "copy-reopen")
    if sys.platform.startswith("linux"):
        driver = "GuiLayoutAudit"
recovery = "--recovery" in sys.argv
if recovery:
    if watch:
        raise SystemExit('Run --recovery separately from --watch')
    cases = ("interrupt", "recovered")


def snapshot(folder):
    return {f.name: f.read_bytes() for f in folder.iterdir() if f.is_file()}


for case in cases:
    folder = out / ("snapshot" if copy else "interrupt" if recovery else "save" if case == "reopen" else case)
    work = folder / 'Bin/Platform/Win'
    project = folder / 'Bin/Configs' / ('Опыт переноса' if watch else 'Test')
    if case == "copy-reopen":
        if failed:
            print("copy-reopen skipped after snapshot failure", flush=True)
            break
        project.rename(project.with_name("Original"))
        project.with_name("Independent").rename(project)
    if case not in ("reopen", "recovered", "copy-reopen"):
        work.mkdir(parents=True)
        for file in runtime.iterdir():
            if file.name == driver or file.suffix.lower() in (".ini", ".conf"):
                shutil.copy2(file, work / file.name)
            elif file.name in ("Styles", "WatchPresets", "WatchTemplates"):
                shutil.copytree(file, work / file.name)
        shutil.copytree(root / 'Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5', project)
        (folder / 'fixture.flag').touch()
        if address:
            config = project / "project.ini"
            xml = config.read_text(encoding="utf-8")
            ch = xml[xml.index("<00>"):xml.index("</00>") + 5]
            second = ch.replace("<00>", "<01>").replace("</00>", "</01>").replace("_00.xml", "_01.xml")
            config.write_text(xml.replace("<NumEngines>1", "<NumEngines>2").replace(ch, ch + "\n" + second),
                              encoding="utf-8")
            for kind in ("Model", "Parameters"):
                shutil.copy2(project / f"{kind}_00.xml", project / f"{kind}_01.xml")
            clone = project.with_name("Clone")
            shutil.copytree(project, clone)
            (clone / "Model_02.xml").write_bytes(b"reserved")
        if recovery or address:
            original = snapshot(project)
    env = dict(os.environ, NMSDK_DESIGN_CHECK=case, LAYOUT_OUT=folder.as_posix(),
               PATH=os.pathsep.join((str(runtime), str(qt / "bin"), os.environ["PATH"])),
               LAYOUT_FIXED_SCALE="1", QT_SCALE_FACTOR="1", QT_QPA_PLATFORM="offscreen" if watch or address or (copy and not native) else "windows",
               QT_PLUGIN_PATH=str(qt / "plugins"), NMSDK_LAB_HOME=str(folder / 'Lab'),
               NMSDK_TRAINING_USER_DIR=str(folder / 'Training'))
    if case == "description":
        assets = folder / 'NeuronLab'
        assets.mkdir()
        shutil.copyfile(root / 'Bin/Configs/NeuronLab/catalog.json', assets / 'catalog.json')
        env.update(NMSDK_LAB_ASSETS=str(assets), NMSDK_LAB_TEST="1")
    if (copy or address or description) and sys.platform.startswith("linux"):
        env["QT_QPA_PLATFORM"] = "offscreen"
        env["PATH"] = os.environ["PATH"]
        env.pop("QT_PLUGIN_PATH", None)
        if os.getenv("QT_PLUGIN_PATH"):
            env["QT_PLUGIN_PATH"] = os.environ["QT_PLUGIN_PATH"]
    with (folder / (case + '.log')).open("wb") as stream:
        try:
            rc = subprocess.run([work / driver, '--scenario', 'designer',
                                 '--config', project / 'project.ini'], cwd=work, env=env,
                                stdout=stream, stderr=stream, timeout=100).returncode
        except subprocess.TimeoutExpired:
            rc = -1
    if watch:
        import json
        report = folder / "channels.json"
        checks = json.loads(report.read_bytes()) if report.exists() else []
        if rc or not checks or not all(item['ok'] for item in checks):
            failed.append(case)
        print(case, rc, len(checks), checks[-1:], flush=True)
        continue
    events = folder / "events.txt"
    lines = events.read_text(encoding="utf-8").splitlines() if events.exists() else []
    if lines:
        events.rename(folder / (case + '.txt'))
    if case == "interrupt":
        if (rc != 44 or not (project / '.rdk-save.pending').is_file()
                or (project / 'project.ini').read_bytes() != b'interrupted'):
            raise RuntimeError('No exit at the intended publication boundary')
        print(case, rc, 'pending journal and incomplete project', flush=True)
        continue
    if address and (snapshot(project) != original or list(project.glob('.rdk-save*'))):
        raise RuntimeError("Address check changed a source file")
    if recovery and (snapshot(project) != original or list(project.glob('.rdk-save*'))):
        raise RuntimeError('Did not restore all the original project files')
    if rc or not lines or lines[-1] != 'OK PASS':
        failed.append(case)
    elif case == "snapshot" and (native or sys.platform.startswith("linux")):
        if "OK original still prompts before discarding the Watch edit" not in lines:
            failed.append("cancel")
    print(case, rc, lines[-2:], flush=True)
sys.exit(bool(failed))
