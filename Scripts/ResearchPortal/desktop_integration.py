"""Discover independent offscreen NeuroModeler windows through the local portal."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request
import uuid

from dispatch_integration import Session, require, sha, stop, until
from smoke import INPUTS


class DesktopTemp(tempfile.TemporaryDirectory):
    """Wait briefly for Windows to release the private executable after process exit."""

    def cleanup(self):
        for attempt in range(7):
            try:
                super().cleanup()
                return
            except OSError as error:
                if attempt == 6 or getattr(error, "winerror", None) not in (5, 32, 33, 145):
                    raise
                time.sleep(0.05 * (2 ** attempt))


def fig5(project):
    # Only the five accepted Fig5 inputs, in smoke.INPUTS order. A different
    # configuration could itself direct RDK to open files outside the test.
    files = {name: (project / name).read_bytes() for name in INPUTS}
    normalized = b"\0".join(data.replace(b"\r\n", b"\n") for data in files.values())
    require(hashlib.sha256(normalized).hexdigest() ==
            "6ae8f745d61263b27e94cf99ee22c2eab8d77f25432377aed0a6223d68d1c4d5",
            "Expected the approved Article2022 Fig5 project")
    return files


def environment(home, instances):
    home.mkdir(mode=0o700, exist_ok=True)
    temp = home / "temp"
    temp.mkdir(mode=0o700)
    # QLocalServer on Unix resolves short socket names relative to TMPDIR.
    # That one directory must be shared by the three types of test processes.
    env = {k: v for k, v in os.environ.items() if k.upper() in {
        "PATH", "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATHEXT",
        "LANG", "LC_ALL", "LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH"}}
    env.update(HOME=str(home), USERPROFILE=str(home), TEMP=str(temp), TMP=str(temp),
               TMPDIR=str(instances.parent / "ipc"), XDG_RUNTIME_DIR=str(temp),
               XDG_CONFIG_HOME=str(home / "config"), XDG_DATA_HOME=str(home / "data"),
               XDG_CACHE_HOME=str(home / "cache"), APPDATA=str(home / "app"),
               LOCALAPPDATA=str(home / "local"), NMSDK_LAB_HOME=str(home / "lab"),
               NMSDK_TRAINING_USER_DIR=str(home / "training"), NMSDK_TRAINING_LANGUAGE="en",
               NMSDK_LLM_ENABLE="0", NMSDK_PORTAL_INSTANCES=str(instances),
               QT_QPA_PLATFORM="offscreen", USER="portal-test", USERNAME="portal-test")
    return env


def private_runtime(gui, home):
    # AppCore places EventsLog next to the executable. Never reuse the installed
    # folder, its INI files, a previous project list or a user's Qt profile.
    runtime = home / "runtime" / "Release"
    runtime.mkdir(parents=True)
    exe = runtime / gui.name
    shutil.copy(gui, exe)
    require(b"NMSDK_PORTAL_TEST_HOME" in exe.read_bytes(),
            "GUI lacks isolated settings support, refusing to start it")
    for lib in gui.parent.iterdir():
        if lib.is_file() and (lib.suffix.lower() in (".dll", ".dylib", ".so") or ".so." in lib.name):
            shutil.copy(lib, runtime / lib.name)
    for folder in ("plugins", "Styles", "WatchPresets", "WatchTemplates"):
        source = gui.parent / folder
        if source.is_dir():
            shutil.copytree(source, runtime / folder)
    if os.name == "nt":
        platforms = runtime / "plugins/platforms"
        if not (platforms / "qoffscreen.dll").is_file():
            supplied = os.environ.get("QT_QPA_PLATFORM_PLUGIN_PATH", "")
            if not supplied and os.environ.get("QT_ROOT"):
                supplied = os.path.join(os.environ["QT_ROOT"], "plugins", "platforms")
            require(Path(supplied).is_absolute(), "Missing matching qoffscreen.dll")
            platforms.mkdir(parents=True, exist_ok=True)
            shutil.copy(Path(supplied) / "qoffscreen.dll", platforms)
        (runtime / "qt.conf").write_text("[Paths]\nPlugins=plugins\n", encoding="ascii")
    (runtime / "NeuroModeler.ini").write_text(
        "[General]\nAutoexecLastProjectFlag=0\nAutoStartProjectFlag=0\nShowLlmAssistantMenu=0\n"
        "LibrariesPath=./\nClDescPath=./ClDesc/\nConfigsMainPath=./Configs/\n"
        "WatchPresetsPath=./WatchPresets/\n[Server]\nAutostartServer=0\nBindAddress=127.0.0.1\n"
        "[Log]\nLogCreationMode=3\nDebugMode=0\nCoutLogMode=1\n", encoding="ascii")
    return exe


def uint64(value):
    return (isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,19}", value)
            and int(value) < 2**64)


def launch(stack, gui, instances, files, known, catalog=None, *, live=False, copies=None,
           application_runs=None, language="en", recent_project=False):
    home = instances.parent / f"desktop-{len(known) + 1:02}"
    env = environment(home, instances)
    env.update(NMSDK_PORTAL_TEST_HOME=str(home), NMSDK_LAB_TEST="1", NMSDK_TRAINING_LANGUAGE=language)
    if copies is not None:
        require(copies == instances.parent / "copies" and copies.is_dir() and copies.resolve() == copies,
                "Expected a private copies directory")
        env["NMSDK_PORTAL_COPIES"] = str(copies)
    if application_runs is not None:
        require(application_runs == home / "ApplicationRuns" and application_runs.resolve() == application_runs,
                "Expected a private application run directory for this GUI")
        application_runs.mkdir(mode=0o700)
        env["NMSDK_PORTAL_APPLICATION_RUNS"] = str(application_runs)
    if live:
        require(not catalog and gui.name.startswith("GuiLayoutAudit"), "Expected the Qt layout driver")
        # The Windows offscreen plugin has no native font database. Without
        # this setting it can paint an apparently valid tree with no labels.
        if os.name == "nt":
            fonts = Path(os.environ["SystemRoot"]) / "Fonts"
            require(fonts.is_dir(), "No Windows fonts available for the Qt editor")
            env["QT_QPA_FONTDIR"] = str(fonts)
        steps = home / "steps"
        steps.mkdir(mode=0o700)
        (steps / "fixture.flag").touch(exist_ok=False)
        if recent_project:
            # Populate only the offscreen driver's private profile. Opening via
            # --config does not add an entry to the interactive Recent menu.
            (home / "ui-test.ini").write_text('[General]\nRecentConfigs="' + (home / "Fig5/project.ini").as_posix() + '"\n', encoding="utf-8")
        env.update(NMSDK_DESIGN_CHECK="live", LAYOUT_OUT=str(steps), LAYOUT_FIXED_SCALE="1",
                   QT_SCALE_FACTOR="1")
    exe = private_runtime(gui, home)
    if application_runs is not None:
        require(b"NMSDK_PORTAL_APPLICATION_RUNS" in exe.read_bytes(),
                "GUI lacks isolated application result storage")
    project = home / "Fig5"
    project.mkdir()
    for name, data in files.items():
        (project / name).write_bytes(data)
    scenario = "designer"
    if catalog:
        scenario = "neuron-lab"
        assets = home / "NeuronLab"
        assets.mkdir()
        shutil.copyfile(catalog, assets / "catalog.json")
        env["NMSDK_LAB_ASSETS"] = str(assets)

    previous = set(instances.glob("*.lock"))
    with (home / "gui.log").open("xb") as log:
        proc = subprocess.Popen([exe, "--scenario", scenario, "--config", project / "project.ini"],
                                cwd=exe.parent, env=env, stdin=subprocess.DEVNULL,
                                stdout=log, stderr=subprocess.STDOUT,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    stack.callback(stop, proc)

    def registered():
        require(proc.poll() is None, f"{scenario} exited during startup ({proc.returncode})")
        markers = set(instances.glob("*.lock")) - previous
        if not markers:
            return None
        require(len(markers) == 1, "One process registered multiple instances")
        marker, = markers
        require(uint64(marker.stem) and marker.stem not in known, "Reused or invalid GUI ID")
        settings = home / "ui-test.ini"
        require(settings.is_file() and settings.stat().st_size > 0,
                "GUI did not initialize a private Qt profile")
        return marker.stem

    identity = until(registered)
    known[identity] = (proc, scenario)
    return identity


def instances_reply(session, known):
    request = urllib.request.Request(session.url + "api/instances",
                                     headers={"X-NeuroModeler": "portal"})
    with session.http.open(request, timeout=8) as response:
        require(response.code == 200 and response.headers.get_content_type() == "application/json",
                "Unexpected desktop response")
        data = json.load(response)
    require(set(data) == {"ok", "instances"} and data["ok"] is True
            and isinstance(data["instances"], list), "Unexpected desktop schema")
    result = {}
    for row in data["instances"]:
        # Exact keys and values exclude paths, configuration data and other
        # free text, even when a disconnected process has a cached snapshot.
        fields = {"id", "pid", "connection", "active", "switching", "windows", "project"}
        if row.get("active") == "neuron-lab":
            fields.add("lab")
            lab = row["lab"]
            # --config opens an independent, non-catalogue project with no worker.
            doc = lab["project"]
            require(str(uuid.UUID(doc)) == doc and uuid.UUID(doc).int
                    and lab == dict(view="project", project=doc, label="", run=None),
                    "Unexpected laboratory project or console")
        require(set(row) == fields,
                "Unexpected instance fields")
        key = row["id"]
        require(uint64(key) and key in known and key not in result, "Unknown or duplicate instance")
        proc, scenario = known[key]
        require(uint64(row["pid"]) and row["pid"] == str(proc.pid), "Wrong GUI process")
        require(row["connection"] in ("online", "checking", "disconnected"), "Unknown connection")
        require(row["active"] == scenario and row["switching"] is False, "Unexpected scenario change")
        windows = row["windows"]
        require(isinstance(windows, list) and len(windows) == 1, "Unexpected window count")
        window, = windows
        require(set(window) == {"scenario", "visible", "minimized"} and window["scenario"] == scenario
                and window["visible"] is True and window["minimized"] is False, "Wrong window state")
        project = row["project"]
        designer = scenario == "designer"
        require(set(project) == {"open", "label", "channels"} and project["open"] is designer
                and project["label"] == ("Fig5" if designer else "")
                and type(project["channels"]) is int and project["channels"] == int(designer),
                "Wrong RDK project or leaked project details")
        result[key] = row["connection"]
    return result


def exercise(session, stack, gui, instances, files, catalog, observer=None):
    known = {}
    first = launch(stack, gui, instances, files, known)
    second = launch(stack, gui, instances, files, known)
    require(known[first][0].pid != known[second][0].pid, "Expected two different GUI processes")
    session.start_manager()
    session.start_web()

    def verify(stopped=None):
        def ready():
            require(all(proc.poll() is None for key, (proc, _) in known.items() if key != stopped),
                    "A surviving GUI exited")
            states = instances_reply(session, known)
            if stopped:
                require(states.get(second) in ("online", "checking"), "Lost the surviving designer")
                if states.get(stopped) not in (None, "disconnected"):
                    return False
            return all(states.get(key) == "online" for key in known if key != stopped)

        until(ready, 20)
        if observer:
            observer(session, known, stopped)
        require(session.api()["runs"] == [], "Observation unexpectedly started a calculation")

    verify()
    stop(session.manager)
    session.api(status=503)
    session.start_manager()
    verify()
    stop(known[first][0])
    verify(first)
    late = launch(stack, gui, instances, files, known, catalog)
    verify(first)
    require(not any(instances.parent.glob("desktop-*/Fig5/**/*.Output.txt")), "Unexpected model output")
    return {"status": "passed", "checks": ["two pre-existing designers", "independent IDs and PIDs",
            "same project names", "RDK channels", "private snapshots", "stable IDs after restart",
            "one GUI lost", "surviving designer", "late GUI", "empty queue"],
            "late_scenario": known[late][1], "instances": len(known), "gui_sha256": sha(gui)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("portal", "dispatcher", "console", "gui", "project"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--browser", choices=("chromium","firefox"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    project = args.project.resolve(strict=True)
    files = fig5(project)
    configs = [p for p in project.parents if p.name == "Configs"]
    configs.append(Path(__file__).resolve().parents[2] / "Bin/Configs")
    catalog = next((p / "NeuronLab/catalog.json" for p in configs
                    if (p / "NeuronLab/catalog.json").is_file()), None)
    with DesktopTemp(prefix="nm-gui-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        instances = base / "instances"
        instances.mkdir(mode=0o700)
        (base / "ipc").mkdir(mode=0o700)
        session = Session(base, args.portal.resolve(strict=True), args.dispatcher.resolve(strict=True),
                          args.console.resolve(strict=True), project)
        session.env = environment(base, instances)
        stack.callback(session.close)
        observer = None
        if args.browser:
            from browser_instances import BrowserObserver
            observer = BrowserObserver(stack, args.browser, args.out)
        report = exercise(session, stack, args.gui.resolve(strict=True), instances, files, catalog, observer)
        if observer:
            require(observer.visits == 4, "Not all phases were observed in the browser")
            report.update(browser=args.browser, phases=observer.visits, widths=[1360,390,320])
    require(fig5(project) == files, "Original project changed")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
