"""Synthetic schema 3 Full / Lite. Never execute any of the fixture programs."""

import argparse
from collections import Counter
from contextlib import contextmanager
from itertools import combinations
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


QT = {"win-x64-qt5": "5.15.2", "linux-x64-qt5": "5.15.3", "linux-x64-qt6": "6.2.4"}
PARTS = frozenset("common console designer examples portal course publications control compute developer".split())
# Independent expected physical parts. 'common' is always installed.
PRESETS = {
    "desktop": "console designer examples",
    "researcher": "console designer examples portal course publications control",
    "reading": "portal course publications",
    "server": "console compute",
    "complete": "console designer examples portal course publications control compute developer",
}
INDIVIDUAL = {
    "designer": "console designer",
    "console": "console",
    "examples": "examples",
    "compute": "console compute",
    "developer": "console designer developer",
}
WEB = ("course", "publications", "control")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def cases():
    for key, parts in PRESETS.items():
        yield "--preset", key, parts
    for size in range(1, 4):
        for chosen in combinations(WEB, size):
            extra = "portal console" if "control" in chosen else "portal"
            yield "--components", ",".join(chosen), " ".join((*chosen, extra))
    for key, parts in INDIVIDUAL.items():
        yield "--components", key, parts
    yield "--components", "console,examples", "console examples"


def fixture(layout, dest, target, tool, version):
    windows = target == "win-x64-qt5"
    platform = "Win" if windows else "Linux"
    suffix = ".exe" if windows else ""
    desktop = f"Bin/Platform/{platform}/NeuroModeler"
    web = f"Portal/{platform}/NeuroModeler"
    programs = {
        "console": desktop + "Console" + suffix,
        "designer": desktop + suffix,
        "portal": web + "Portal" + suffix,
        "control": web + "Dispatcher" + suffix,
        "compute": web + "Compute" + suffix,
    }
    names = {part: [name] for part, name in programs.items()}
    names["designer"].extend(("Bin/Help/ru/index.html", "Bin/Help/en/index.html"))
    names.update(common=["license.txt"], examples=["Bin/Configs/Example/Project.ini"],
                 course=["Portal/Content/course/lesson.txt"],
                 publications=["Portal/Content/publications/article.txt"],
                 developer=["Developer/README.md"])
    require(set(names) == PARTS, "Incomplete fixture")
    (dest/"payload").mkdir(parents=True)
    name = "NeuroModelerSetup" + suffix
    image = tool.read_bytes()
    (dest/name).write_bytes(image)
    if not windows:
        (dest/name).chmod(0o755)
    index = dict(schema=3, distribution="components", version=version, target=target, qt=QT[target],
                 setup=dict(name=name, size=len(image), sha256=layout.digest(image)), files={}, parts={})
    for part, paths in sorted(names.items()):
        members = {}
        for path in paths:
            # All files differ between releases, even when the path is unchanged.
            content = f"{version} {part} {path}\n".encode("ascii")
            row = dict(part=part, executable=path in programs.values(),
                       size=len(content), sha256=layout.digest(content))
            index["files"][path] = row
            members[path] = (content, row)
        key = f"payload/{part}.zip"
        with (dest/key).open("xb") as stream:
            size_hash = layout.zip_stream(members, stream)
        require(layout.same_archive(dest/key, members) == size_hash, key)
        index["parts"][part] = dict(path=key, **size_hash)
    layout.validate_names(index["files"])
    contents = layout.document(index)
    (dest/"layout.json").write_bytes(contents)
    return layout.digest(contents), index


def pair(layout, directory, target, tool, version):
    full, lite = directory/"Full", directory/"Lite"
    pin, doc = fixture(layout, full, target, tool, version)
    lite.mkdir()
    paths = (doc["setup"]["name"], "layout.json")
    for name in paths:
        shutil.copy(full/name, lite/name)
        require(layout.measure(full/name) == layout.measure(lite/name), name)
    layout.exact_tree(lite, paths)
    return pin, doc


def selected(index, parts):
    if index["schema"] == 1:
        wanted = {"base", *parts.split()}
        require(wanted <= {"base", "developer"}, parts)
    else:
        wanted = {"common", *parts.split()}
        require(wanted <= PARTS, parts)
    return {path: item for path, item in index["files"].items() if item["part"] in wanted}


def invoke(layout, home, argv, reject, index=None, parts=None, download=0):
    result = subprocess.run(argv, cwd=home, stdin=subprocess.DEVNULL, capture_output=True,
                            timeout=45, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    failure = (argv, result.returncode, result.stdout[-1600:], result.stderr[-1600:])
    try:
        reply = json.loads(result.stdout, object_pairs_hook=layout.object_pairs)
    except (ValueError, UnicodeError) as exc:
        raise ValueError(failure) from exc
    require(isinstance(reply, dict) and reply.get("ok") is (not reject), failure)
    require(result.returncode in (64, 65, 69, 74) if reject else result.returncode == 0, failure)
    if not reject and parts is not None:
        rows = selected(index, parts)
        require(type(reply.get("files")) is int and reply["files"] == len(rows), failure)
        require(type(reply.get("downloadBytes")) is int and reply["downloadBytes"] == download, failure)
        require(reply.get("developer") is ("developer" in parts.split()), failure)
    return reply


def inspect_tree(layout, root, index, parts):
    # Read the active slot, never infer it from an implementation-specific mask.
    current = root/"current"
    layout.ordinary(current)
    slot = current.read_text(encoding="ascii").splitlines()[1]
    require(slot not in ("", ".", "..") and not any(c in slot for c in "/\\:"), "Bad version slot")
    directory = root/"versions"/slot
    layout.ordinary(root/"versions", True)
    layout.ordinary(directory, True)
    program = directory/"program"
    expected = selected(index, parts)
    layout.exact_tree(program, set(expected))
    for name, info in expected.items():
        entry = program/name
        require(layout.measure(entry) == (info["size"], info["sha256"]), ("Wrong installed file", name))
        if sys.platform != "win32":
            require(bool(entry.stat().st_mode & 0o111) == info["executable"], ("Executable bit", name))
    return program


@contextmanager
def damage(path, missing=False):
    data = path.read_bytes()
    try:
        if missing:
            path.unlink()
        else:
            # Flip a payload byte, keeping the file length and index intact.
            offset = 30 + int.from_bytes(data[26:28], "little") + int.from_bytes(data[28:30], "little")
            require(data[:4] == b"PK\x03\x04" and offset < len(data), path)
            path.write_bytes(data[:offset] + bytes([data[offset] ^ 1]) + data[offset+1:])
        yield
    finally:
        path.write_bytes(data)


def run(layout, tool, target, home):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from setup import medium as legacy_medium

    first, second = home/"01", home/"02"
    one, before = fixture(layout, first, target, tool, "0.0.0.1")
    two, after = fixture(layout, second, target, tool, "0.0.0.2")
    legacy = home/"legacy"/"Full"
    old_pin = legacy_medium(legacy.parent, 1, layout, target, tool)
    old = json.loads((legacy/"layout.json").read_bytes(), object_pairs_hook=layout.object_pairs)
    require(old["schema"] == 1, "Expected a legacy release")
    indices = {first: before, second: after, legacy: old}
    root = home/"app"
    current = root/"current"
    personal = home/"Personal"
    personal.mkdir()
    marker = personal/"notes.txt"
    marker.write_bytes(b"private notes\n")
    counts = dict(accepted=0, rejected=0)

    def cli(action, *options, medium=first, parts=None, reject=False, pins=(one, two)):
        argv = [tool, action, "--target", target, "--json"]
        if action != "verify":
            argv += ["--root", root]
        if action in ("install", "verify", "developer", "change", "update"):
            argv += ["--mode", "full", "--medium", medium]
        for pin in pins:
            argv += ["--approved", pin]
        if action not in ("verify", "check"):
            argv.append("--yes")
        argv.extend(options)
        reply = invoke(layout, home, argv, reject, indices[medium], parts)
        require(marker.read_bytes() == b"private notes\n", "User data changed")
        counts["rejected" if reject else "accepted"] += 1
        return reply

    def inspect(index, parts):
        return inspect_tree(layout, root, index, parts)

    def remove():
        cli("remove")
        require(not root.exists(), "Incomplete removal")

    def untouched(pointer, parts):
        require(current.read_bytes() == pointer, "Rejected command changed activation")
        inspect(before, parts)

    # Each web combination is exercised independently, including its negative space
    # (no hidden dispatcher or console on a read-only selection).
    for option, value, parts in cases():
        cli("verify", option, value, parts=parts)
        require(not root.exists(), "Verification installed files")
        cli("install", option, value, parts=parts)
        inspect(before, parts)
        cli("check", parts=parts)
        remove()

    for wrong in ("", "console,console", "console,,examples", ",console", "examples,",
                  "console,unknown", "common", "portal"):
        cli("install", "--components", wrong, reject=True)
        require(not root.exists(), ("Invalid selection installed", wrong))
    for wrong in (("--preset", "unknown"), ("--components", "console", "--preset", "desktop"),
                  ("--components", "examples", "--components", "console")):
        cli("verify", *wrong, reject=True)

    # An unselected part may be unread, but the complete Full inventory is mandatory.
    part = first/"payload/examples.zip"
    with damage(part, missing=True):
        cli("verify", "--components", "console", reject=True)
        cli("install", "--components", "console", reject=True)
        require(not root.exists(), "Incomplete Full was installed")
    with damage(part):
        cli("verify", reject=True)
        cli("verify", "--preset", "desktop", reject=True)
        cli("install", "--components", "console,examples", reject=True)
        require(not root.exists(), "Damaged selected part activated")
        cli("verify", "--components", "console", parts="console")
        cli("install", "--components", "console", parts="console")
        inspect(before, "console")
        pointer = current.read_bytes()
        cli("change", "--components", "console,examples", reject=True)
        untouched(pointer, "console")
        cli("change", "--components", "compute", parts="compute console")
        inspect(before, "compute console")
        remove()
    cli("verify", parts=PRESETS["complete"])

    # Rollback selects the earlier choices. Update must inherit those choices,
    # including a non-preset subset, without any selection flags.
    start, changed = "console examples", "developer designer console control portal"
    cli("install", "--components", "console,examples", parts=start)
    project = inspect(before, start)/"Bin/Configs/Example/Project.ini"
    copy = personal/"Project.ini"
    user_bytes = project.read_bytes() + b"personal-change\n"
    copy.write_bytes(user_bytes)
    pointer = current.read_bytes()
    for wrong in ("", "unknown", "console,console"):
        cli("change", "--components", wrong, reject=True)
        untouched(pointer, start)
    cli("change", "--components", "developer,control", parts=changed)
    inspect(before, changed)
    require(current.read_bytes() != pointer, "Selection did not switch")
    cli("rollback", parts=start)
    inspect(before, start)
    active = current.read_bytes()
    with damage(second/"payload/console.zip"):
        cli("update", medium=second, reject=True)
        untouched(active, start)
    cli("update", medium=second, parts=start)
    inspect(after, start)
    cli("check", parts=start, medium=second)
    remove()
    require(copy.read_bytes() == user_bytes, "Personal project overwritten")

    # The latest change must also survive an update without an intervening rollback.
    cli("install", "--preset", "complete", parts=PRESETS["complete"])
    cli("change", "--components", "course,control", parts="course control portal console")
    inspect(before, "course control portal console")
    cli("update", medium=second, parts="course control portal console")
    inspect(after, "course control portal console")
    cli("check", parts="course control portal console", medium=second)
    remove()
    require(copy.read_bytes() == user_bytes, "Personal project lost")

    # Schema 1 has no explicit choices. Upgrade each edition without selection
    # flags, reopen its original slot, then reactivate the same schema 3 slot.
    for developer in (False, True):
        pins = (old_pin, two)
        previous = "base developer" if developer else "base"
        requested = "designer,console,examples,course,publications,control,compute"
        if developer:
            requested += ",developer"
        parts = requested.replace(",", " ") + " portal"
        cli("install", medium=legacy, parts="base", pins=pins)
        if developer:
            cli("developer", medium=legacy, parts=previous, pins=pins)
        original = inspect(old, previous)
        for repeat in (False, True):
            update = cli("update", medium=second, parts=parts, pins=pins)
            check = cli("check", medium=second, parts=parts, pins=pins)
            for reply in (update, check):
                require(reply["pin"] == two and reply["requested"] == reply["installed"] == requested
                        and reply["automatic"] == "" and reply["portal"] is True, reply)
            program = inspect(after, parts)
            require(update["previousDeveloper"] is developer and
                    update["candidateBytes"] == (0 if repeat else update["fileBytes"]), update)
            if not repeat:
                active = current.read_bytes()
                upgraded = program
                back = cli("rollback", medium=legacy, parts=previous, pins=pins)
                reopened = cli("check", medium=legacy, parts=previous, pins=pins)
                for reply in (back, reopened):
                    require(reply["pin"] == old_pin and "requested" not in reply, reply)
                require(inspect(old, previous) == original, "Rollback lost the original edition")
            else:
                require(program == upgraded and current.read_bytes() == active, "Known slot not reused")
        removed = cli("remove", pins=pins)
        require(removed["versionsBefore"] == (3 if developer else 2) and
                removed["retained"] == 0 and not root.exists(), removed)
        require(copy.read_bytes() == user_bytes, "Migration changed the personal project")

    # Removal may delete only unchanged files of the installed subset. Even a
    # byte-identical copy of a file from an unselected archive is not owned.
    cli("install", "--components", "examples", parts="examples")
    program = inspect(before, "examples")
    edited = program/"Bin/Configs/Example/Project.ini"
    edited.write_bytes(user_bytes)
    cli("check", reject=True)
    note = edited.with_name("notes.txt")
    note.write_bytes(b"personal note")
    other = program/"Developer/README.md"
    other.parent.mkdir()
    extra = b"0.0.0.1 developer Developer/README.md\n"
    require(layout.digest(extra) == before["files"]["Developer/README.md"]["sha256"], "Wrong control bytes")
    other.write_bytes(extra)
    cli("remove")
    require(not current.exists() and not (program/"license.txt").exists(), "Selection still active")
    require(edited.read_bytes() == user_bytes and note.read_bytes() == b"personal note" and
            other.read_bytes() == extra, "Removal discarded edited or unowned data")

    for folder, pin, doc in ((first, one, before), (second, two, after), (legacy, old_pin, old)):
        require(layout.digest((folder/"layout.json").read_bytes()) == pin, "Index changed")
        for item in [*doc["parts"].values(), doc["setup"]]:
            path = folder/(item["path"] if "path" in item else item["name"])
            require(layout.measure(path) == (item["size"], item["sha256"]), path)
    print(json.dumps(dict(target=target, fixture=True, presets=5, web=7, singles=8, migrations=2,
                          archives=len(PARTS), **counts), sort_keys=True))


def run_wizard(layout, tool, target, home, driver):
    pin, _ = pair(layout, home/"01", target, tool, "0.0.0.1")
    (home/"input.txt").write_bytes((pin+"\n").encode("ascii"))
    (home/"sentinel").write_bytes(b"unchanged")
    for folder in ("private", "scratch"):
        (home/folder).mkdir(mode=0o700)
    env = dict(os.environ, WIZARD_TEST_TARGET=target, QT_QPA_PLATFORM="offscreen",
               XDG_RUNTIME_DIR=str(home/"scratch"))
    try:
        p = subprocess.run([driver], cwd=home, env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=90,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        print(p.stdout.decode("utf-8", "replace"), flush=True)
        require(p.returncode == 0 and b"PASS components" in p.stdout,
                ("Wizard", p.returncode, p.stdout[-1200:], p.stderr[-1200:]))
        require((home/"sentinel").read_bytes() == b"unchanged" and not list((home/"private").iterdir()),
                "Wizard left an installation or changed personal data")
    finally:
        # Keep available frames even if the driver reports a failed assertion.
        shots = [home/f"gui{n}.{ext}" for n in range(31, 35) for ext in ("png", "bmp")]
        shots = [p for p in shots if p.is_file()]
        if shots:
            out = Path(tempfile.mkdtemp(prefix="parts-images-", dir=home.parent))
            print("Wizard frames:", out, flush=True)
            for path in shots:
                layout.ordinary(path)
                shutil.copyfile(path, out/path.name)
    print(json.dumps(dict(target=target, wizard=True, frames=[p.name for p in shots])))


def run_lite(layout, tool, target, home, loopback):
    # No server is created in the Full or UI tests.
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from threading import Thread

    require(not loopback.samefile(tool), "Use the dedicated InstallSetupLoopbackTest executable")
    root, scratch = home/"app", home/"scratch"
    scratch.mkdir(mode=0o700)
    sentinel = home/"personal.txt"
    sentinel.write_bytes(b"unchanged")
    releases = {}
    payloads = {}
    for folder, version in (("01", "0.0.0.1"), ("02", "0.0.0.2")):
        pin, doc = pair(layout, home/folder, target, tool, version)
        releases[folder] = (pin, doc)
        for part in doc["parts"].values():
            path = part["path"]
            payloads[f"/{folder}/{path}"] = (home/folder/"Full"/path).read_bytes()

    received = []
    steps = []

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(8)
            super().setup()

        def log_message(self, *args):
            pass

        def parse_request(self):
            ok = super().parse_request()
            received.append((self.command, getattr(self, "path", ""), self.headers.get("Range") if ok else None))
            return ok

        def do_GET(self):
            body = payloads.get(self.path)
            if body is None:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)

    def cli(action, *choice, release="01", parts=None, fetch="", plan=False, reject=False, confirm=True):
        pin, doc = releases[release]
        argv = [loopback, action, "--target", target, "--json"]
        if action != "verify":
            argv += ["--root", root]
        for trusted, _ in releases.values():
            argv += ["--approved", trusted]
        if action in ("install", "verify", "change", "update"):
            argv += ["--mode", "lite", "--medium", home/release/"Lite", "--scratch", scratch,
                     "--origin", f"{pin}=http://127.0.0.1:{port}/{release}/"]
        if plan:
            argv.append("--plan")
        elif action != "check" and confirm:
            argv.append("--yes")
        argv.extend(choice)
        expected = [doc["parts"][part] for part in fetch.split()]
        requests = [] if plan or reject else [f"/{release}/{entry['path']}" for entry in expected]
        total = sum(entry["size"] for entry in expected)
        offset = len(received)
        invoke(layout, home, argv, reject, doc, parts, total)
        calls = received[offset:]
        # Order is immaterial. A duplicate, range retry, unexpected verb or
        # download from the other release is an additional, disallowed request.
        require(Counter(calls) == Counter(("GET", path, None) for path in requests),
                (action, choice, "Unexpected requests", calls, requests))
        require(not list(scratch.iterdir()) and sentinel.read_bytes() == b"unchanged",
                ("Scratch or personal data changed", action))
        steps.append(dict(action=action, choice=choice, plan=plan, rejected=reject, release=release,
                          requests=[path for _, path, _ in calls], bytes=sum(len(payloads[path]) for _, path, _ in calls)))

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        port = server.server_port
        worker = Thread(target=server.serve_forever, args=(.05,))
        worker.start()
        try:
            cli("verify", reject=True)  # No implicit download of the complete set.
            cli("verify", "--components", "common", reject=True)
            cli("verify", "--preset", "reading", reject=True, confirm=False)
            cli("verify", "--preset", "reading", parts=PRESETS["reading"],
                fetch="common portal course publications", plan=True)
            for option, value, parts in cases():
                cli("verify", option, value, parts=parts, fetch="common "+parts)
            require(not root.exists(), "Lite verification installed a program")

            reading, controlled = PRESETS["reading"], "course control portal console"
            first, second = releases["01"][1], releases["02"][1]
            cli("install", "--preset", "reading", parts=reading, fetch="common "+reading, plan=True)
            require(not root.exists(), "Lite preview installed a program")
            cli("install", "--preset", "reading", parts=reading, fetch="common "+reading)
            inspect_tree(layout, root, first, reading)
            cli("change", "--components", "course,control", parts=controlled, fetch="console control", plan=True)
            inspect_tree(layout, root, first, reading)
            cli("change", "--components", "course,control", parts=controlled, fetch="console control")
            inspect_tree(layout, root, first, controlled)
            # Both earlier selections are retained. Even publications, which
            # is absent from the current program, needs no second download.
            cli("change", "--preset", "reading", parts=reading)
            inspect_tree(layout, root, first, reading)
            cli("change", "--components", "course,control", parts=controlled)
            inspect_tree(layout, root, first, controlled)
            cli("update", release="02", parts=controlled, fetch="common "+controlled, plan=True)
            cli("update", release="02", parts=controlled, fetch="common "+controlled)
            inspect_tree(layout, root, second, controlled)
            cli("check", release="02", parts=controlled)
            cli("remove", release="02")
            require(not root.exists(), "Lite installation remains")
        finally:
            server.shutdown()
            worker.join()
    require(len(received) == sum(len(s["requests"]) for s in steps), "Unattributed request")
    print(json.dumps(dict(target=target, loopback=True, totalRequests=len(received), steps=steps),
                     sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for name in ("layout", "work", "production"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--driver", type=Path, help="Also test the native wizard with InstallStartUiTest")
    parser.add_argument("--loopback", type=Path, help="Test Lite instead of Full using InstallSetupLoopbackTest")
    args = parser.parse_args()
    sys.path.insert(0, str(args.layout.resolve()))
    import layout

    target = "win-x64-qt5" if sys.platform == "win32" else "linux-x64-qt" + os.environ.get("WIZARD_TEST_QT", "5")
    require(target in QT, target)
    tool = args.production.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="parts-", dir=args.work) as tmp:
        if args.loopback:
            run_lite(layout, tool, target, Path(tmp).resolve(), args.loopback.resolve(strict=True))
        else:
            run(layout, tool, target, Path(tmp).resolve())
    if args.driver:
        with tempfile.TemporaryDirectory(prefix="wizard-", dir=args.work) as tmp:
            run_wizard(layout, tool, target, Path(tmp).resolve(), args.driver.resolve(strict=True))
