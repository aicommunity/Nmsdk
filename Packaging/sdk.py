"""Compose internal Lite and Full media with a checked native C++ build exercise.

Only two historical, reviewed base archives and two matching relink manifests
are valid here. This tool cannot issue release credentials or publish media.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tarfile
import tempfile
import zipfile

import layout as files

HERE = Path(__file__).resolve().parent / "Relink" / "SDK"
FOLDER = "Developer/Rebuild/"
COURSE = "Developer/PulseExample/"
PROFILES = {
    "win-x64-qt5": ("0.0.0.9", "recipe.json",
                    "c2c458e6d0d01de6bd33d1b31a6ec1151265d6fe5b417547446dac9a11ea2fa8",
                    "3960de36a7a016f99fa2dfa499c2e1b37209b6a4fe1cb411a334642cd75fdcee",
                    "689eac5f01522952ae1c11a63dd753266cd89301ea67da2c6712c81a4f12fda5"),
    "linux-x64-qt6": ("0.0.0.7", "manifest.json",
                      "78909082304c40e4de6a9cd6bf616bf2989954881aedc3fa7f6c62c131dd33be",
                      "c271cde7e5278c2ac78d6315cf1efd1c2088387410b21858073664dea0d7c850",
                      "2abede196bcb74a54dda139f0759f061bd8083a4789711aa14c14b3e5d030502"),
}
# The original Windows producer also transferred an engineering Python driver.
# Validate its identity as part of the old kit. It is never supplied to users.
OMIT = {"win-x64-qt5": {"rebuild.py"}, "linux-x64-qt6": set()}
# Internal Linux installer trials only. Both variants install the very same Qt 6.2.4 program.
LINUX_SETUP = {
    "cb77f7aa651152181207bdd94bfe7cc41381d77070096fb3037a927784ccd907": "wizard-qt5",
    "4503ad5cf972ca3c695630d75aef28eb25bb01b283f1a16242c16dbf690f7622": "console",
}
LINUX_DEVELOPER = "95067792584fbf703e8cc307035ecf704ff6f8aeac50077bcd0ed15d17499004"
MAX_GROUP = 450 * 1024**2
need = files.require


def checked_file(path, expected):
    files.ordinary(path)
    need(files.measure(path)[1] == expected, "Input changed: " + path.name)


def kit_index(root, target):
    version, name, pin, layout, _ = PROFILES[target]
    files.ordinary(root, True)
    checked_file(root / name, pin)
    doc = files.load(root / name)
    need(doc["schema"] == 1 and doc["layout"] == layout, "Different SDK binding")
    if target == "win-x64-qt5":
        need(doc["release"] == version and len(doc["dependencies"]) == 373, "Windows edition")
        index = doc["dependencies"].copy()
    else:
        need(doc["target"] == target and doc["version"] == version and len(doc["files"]) == 360, "Linux edition")
        index = {k: row[1] for k, row in doc["files"].items()}
    index[name] = pin
    files.exact_tree(root, index)
    for skip in OMIT[target]:
        checked_file(root / skip, index.pop(skip))
    return index


def installed_path(name, target):
    head, _, tail = name.partition("/")
    win = target == "win-x64-qt5"
    if head == ("course" if win else "Example") and tail in {
            "Factory.cpp", "Factory.h", "NCoursePulse.h", "DeveloperLibrary.h", "PulseShape.h"}:
        return COURSE + tail
    if head == "Example01" and tail in {
            "project.ini", "README.md", "Model_00.xml", "Parameters_00.xml", "Interface.xml"}:
        return COURSE + name
    if head == "Assets" and tail in {
            "Bin/ClDesc/PulseLibrary/Naming.json", "Bin/Help/ru/components/ComponentGuide.json",
            "Bin/Help/ru/components/properties.json"}:
        return tail
    if win and head == "runtime" and (tail.endswith(".dll") or
            tail in {"THIRD-PARTY-NOTICES.txt", "qt.conf"} or
            (tail.startswith("Styles/") and tail.endswith((".json", ".qss", ".svg")))):
        return "Bin/Platform/Developer-Win/" + tail
    if not win and head == "lib" and re.fullmatch(r"lib[^/]+[.]so([.][A-Za-z0-9_-]+)*", tail):
        return "Bin/Platform/Developer-Linux/" + name
    return ""


def allowed(name, target):
    # Positive member list from the pinned manifest plus per-format constraints.
    # .obj is accepted only as a numbered Windows linker input in this block.
    if target == "win-x64-qt5" and re.fullmatch(r"obj/[0-9]{3}\.obj", name):
        return
    files.safe_path(name)
    if installed_path(name, target):
        return
    if name in (PROFILES[target][1], "Assets/App/ResearchPortal/web/components.js"):
        return
    if target == "win-x64-qt5":
        need(re.fullmatch(r"(?:sdk/.+\.h|lib/[^/]+\.lib)", name), "Unexpected Windows member: " + name)
    else:
        need(re.fullmatch(r"(?:Include/.+\.h|Objects/[0-9]{4}\.[ao])", name), "Unexpected Linux member: " + name)


def inspect(root, index, target, original):
    entries = {}
    files.unique([k.lower() for k in index], "Duplicate SDK path")
    for name, pin in sorted(index.items()):
        allowed(name, target)
        source = root / name
        files.ordinary(source)
        size = source.stat().st_size
        need(0 < size <= MAX_GROUP and files.sha(pin), "Unexpected SDK size or hash")
        link = installed_path(name, target)
        if link:
            checked_file(source, pin)
            row = original["files"][link]
            need(row["sha256"] == pin and row["size"] == size and not row["executable"],
                 "Incompatible installed resource: " + link)
        entries[name] = (size, pin, link)
    return entries


def blocks(entries):
    group = {}
    size = 0
    for name, row in entries.items():
        if row[2]:
            continue
        need(0 < row[0] <= MAX_GROUP, "Unsupported input size")
        if size + row[0] > MAX_GROUP:
            if group:
                yield group
            size, group = 0, {}
        group[name] = row
        size += row[0]
    if group:
        yield group


def verify_block(path, group):
    files.ordinary(path)
    need(0 < path.stat().st_size <= files.LIMIT, "SDK volume too large")
    seen = []
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            name = member.name
            need(name in group and member.type == tarfile.REGTYPE and member.size == group[name][0] and
                 not member.linkname and member.mode == 0o644 and not member.pax_headers, "Invalid SDK volume")
            with archive.extractfile(member) as stream:
                h = hashlib.sha256()
                tail = b""
                for chunk in iter(lambda: stream.read(files.CHUNK), b""):
                    h.update(chunk)
                    data = (tail + chunk).lower().replace(b"\0", b"")
                    need(not any(k in data for k in (b"timelearn", b"time_learn", b"time-learn", b"time learn",
                                                     b"timetrain", b"time_train", b"time-train", b"time train",
                                                     b"develop_uni", b"-----begin private key-----")),
                         "Excluded content: " + name)
                    tail = chunk[-160:]
            need(h.hexdigest() == group[name][1], "Changed SDK member: " + name)
            seen.append(name)
    need(seen == list(group), "Incomplete SDK volume")


def compress_kit(root, entries, destination):
    destination.mkdir()
    result = {}
    for number, group in enumerate(blocks(entries), 1):
        path = destination / f"Inputs-{number:02d}.tar.gz"
        with path.open("xb") as raw, gzip.GzipFile(
                filename="", fileobj=raw, mode="wb", compresslevel=4, mtime=0) as compressed:
            with tarfile.open(mode="w|", fileobj=compressed, format=tarfile.USTAR_FORMAT) as tar:
                for name, (size, _, _) in group.items():
                    info = tarfile.TarInfo(name)
                    info.mode, info.size = 0o644, size
                    with (root / name).open("rb") as source:
                        tar.addfile(info, source)
        verify_block(path, group)
        result[path.name] = files.measure(path)
    return result


def materialize_original(archive, target, scratch):
    """Expand only the already pinned payloads. Keep every original entry unchanged."""
    version, _, _, pin, full = PROFILES[target]
    checked_file(archive, full)
    program = scratch / "program"
    program.mkdir()
    with zipfile.ZipFile(archive) as outer:
        raw = outer.read("layout.json")
        need(files.digest(raw) == pin, "Wrong original manifest")
        doc = json.loads(raw, object_pairs_hook=files.object_pairs)
        need(doc["version"] == version and doc["target"] == target and doc["schema"] == 1, "Wrong edition")
        need(doc["parts"]["developer"]["requiresBase"] == doc["parts"]["base"]["sha256"], "Wrong base")
        files.validate_names(doc["files"])
        name = files.safe_path(doc["setup"]["name"])
        entries = {name: dict(doc["setup"], part="bootstrap", executable=True), **doc["files"]}
        files.write_new(program / name, outer.read(name))
        checked_file(program / name, doc["setup"]["sha256"])
        for part in ("base", "developer"):
            packet = doc["parts"][part]
            path = scratch / (part + ".zip")
            with outer.open(packet["path"]) as src, path.open("xb") as dst:
                shutil.copyfileobj(src, dst, files.CHUNK)
            need(files.measure(path) == (packet["size"], packet["sha256"]), "Wrong original payload")
            with zipfile.ZipFile(path) as nested:
                need(nested.namelist() == sorted(n for n, x in doc["files"].items() if x["part"] == part),
                     "Different payload paths")
                for n in nested.namelist():
                    dst = program / n
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    with nested.open(n) as src, dst.open("xb") as handle:
                        shutil.copyfileobj(src, handle, files.CHUNK)
                    item = doc["files"][n]
                    need(files.measure(dst) == (item["size"], item["sha256"]), "Different payload data")
    files.exact_tree(program, entries)
    return doc, {key: dict(item, root="upstream", path=key) for key, item in entries.items()}


def build_files(destination, entries, volumes, target, doc, *, driver=None, instructions=None):
    platform = "Windows" if target == "win-x64-qt5" else "Linux"
    prefix = "Bin/Platform/Developer-" + ("Win" if platform == "Windows" else "Linux") + "/"
    checks, unpack = [], []
    def check(root, path, pin):
        files.safe_path(path)
        need(files.sha(pin), "Expected SHA-256")
        checks.append(f'    check_file("${{{root}}}/{path}" "{pin}")')

    def copy(original, name):
        need(doc["files"][original]["part"] in ("base", "designer", "developer"), "Expected installation source")
        check("program", original, doc["files"][original]["sha256"])
        unpack.append('file(MAKE_DIRECTORY "${KIT}/' + name.rsplit("/", 1)[0] + '")')
        unpack.append('file(COPY_FILE "${program}/' + original + '" "${KIT}/' + name + '")')

    for name in sorted(volumes):
        check("here", name, volumes[name][1])
        unpack.append('file(ARCHIVE_EXTRACT INPUT "${here}/' + name + '" DESTINATION "${KIT}")')
    for path in [COURSE + "SourceVersion.json", *(n for n in doc["files"] if n.startswith(prefix)
                                                and doc["files"][n]["executable"])]:
        check("program", path, doc["files"][path]["sha256"])
    extras = []
    if platform == "Linux":
        for path, row in doc["files"].items():
            if path.startswith((prefix + "plugins/", prefix + "Styles/")) or path == prefix + "qt.conf":
                check("program", path, row["sha256"])
                output = path[len(prefix):]
                if "/" in output:
                    extras.append('file(MAKE_DIRECTORY "${OUT}/bin/' + output.rsplit("/", 1)[0] + '")')
                extras.append('file(COPY_FILE "${program}/' + path + '" "${OUT}/bin/' + output + '")')
                extras.append('check_file("${OUT}/bin/' + output + '" "' + row["sha256"] + '")')
    lines = []
    for name, (_, pin, installed) in entries.items():
        lines.append(pin + "|" + name)
        if installed:
            copy(installed, name)
    files.write_new(destination / "Members.txt", ("\n".join(lines) + "\n").encode())
    check("here", "Members.txt", files.measure(destination / "Members.txt")[1])
    script = (driver if driver is not None else files.safe_file(HERE, platform + ".cmake").read_bytes())
    script = script.replace(b"\r\n", b"\n")
    if platform == "Windows":
        # Preserve the final empty line in the original 0.0.0.9 driver byte stream.
        script = script.rstrip(b"\n") + b"\n\n"
    files.write_new(destination / "Platform.cmake", script)
    check("here", "Platform.cmake", files.digest(script))
    template = files.safe_file(HERE, "Build.cmake.in").read_text(encoding="utf-8")
    for marker, value in {"TARGET": target, "VERSION": doc["version"], "CHECKS": "\n".join(checks),
                          "UNPACK": "\n".join(unpack), "RUNTIME": "\n".join(extras)}.items():
        need(template.count("@" + marker + "@") == 1, "Invalid build driver template")
        template = template.replace("@" + marker + "@", value)
    files.write_new(destination / "Build.cmake", template.encode())
    if instructions is None:
        instructions = files.safe_file(HERE, "Exercise.md").read_bytes()
    files.write_new(destination / "README.md", instructions.replace(b"\r\n", b"\n"))
    files.exact_tree(destination, {*volumes, "Members.txt", "Platform.cmake", "Build.cmake", "README.md"})


def linux_setup(setup, target):
    need(target == "linux-x64-qt6" and setup.name == "NeuroModelerSetup", "Wrong installer target")
    files.ordinary(setup)
    size, sha = files.measure(setup)
    need(sha in LINUX_SETUP, "Unreviewed installer build")
    return dict(name=setup.name, size=size, sha256=sha)


def compose(archive, kit, target, output, setup=None):
    need(target in PROFILES, "Unsupported Developer target")
    need(output.parent.is_dir() and not output.is_symlink() and not output.exists(), "Use a fresh destination")
    need(not output.resolve().is_relative_to(kit.resolve()), "Output must be outside the SDK")
    alternate = linux_setup(setup, target) if setup is not None else None
    index = kit_index(kit, target)
    with tempfile.TemporaryDirectory(prefix="nm-sdk-", dir=output.parent) as tmp:
        scratch = Path(tmp)
        upstream, plan_files = materialize_original(archive, target, scratch)
        entries = inspect(kit, index, target, upstream)
        dest = scratch / "extra"
        volumes = compress_kit(kit, entries, dest)
        build_files(dest, entries, volumes, target, upstream)
        for addition in sorted(dest.iterdir()):
            name = FOLDER + addition.name
            need(name not in plan_files, "SDK collision")
            size, sha = files.measure(addition)
            need(0 < size <= files.LIMIT, "Installer item limit")
            plan_files[name] = dict(part="developer", root="extra", path=addition.name,
                                    size=size, sha256=sha, executable=False)
        plan = dict(files=plan_files, version=upstream["version"], qt=upstream["qt"], target=target)
        roots = {"upstream": scratch / "program", "extra": dest}
        if alternate:
            roots["installer"] = setup.parent
            plan_files[setup.name] = dict(alternate, part="bootstrap", root="installer",
                                          path=setup.name, executable=True)
        staged = scratch / "packages"
        result = files.create(plan, roots, staged)
        fresh = files.load(staged / "layout.json")
        need(upstream["parts"]["base"] == fresh["parts"]["base"] and
             (alternate or upstream["setup"]) == fresh["setup"] and
             all(fresh["files"][k] == v for k, v in upstream["files"].items()),
             "Changed original installation")
        need(fresh["parts"]["developer"]["requiresBase"] == upstream["parts"]["base"]["sha256"] and
             fresh["parts"]["developer"] != upstream["parts"]["developer"], "Wrong Developer binding")
        need(not output.exists() and not output.is_symlink(), "Output exists")
        if alternate:
            need(fresh["parts"]["developer"]["sha256"] == LINUX_DEVELOPER, "Developer changed across installers")
            result["installer"] = dict(alternate, variant=LINUX_SETUP[alternate["sha256"]])
        staged.rename(output)
        return dict(result, target=target, version=upstream["version"], originalLayout=PROFILES[target][3],
                    localTest=True, releaseAuthorized=False, members=len(entries), blocks=len(volumes),
                    fromInstallation=sum(bool(row[2]) for row in entries.values()),
                    compressedBytes=sum(v[0] for v in volumes.values()),
                    unpackedBytes=sum(row[0] for row in entries.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--local-test", action="store_true", required=True)
    parser.add_argument("--target", choices=PROFILES, required=True)
    for name in ("full", "kit", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--linux-setup", type=Path, help="Reviewed alternative host installer for the Linux trial")
    args = parser.parse_args()
    try:
        result = compose(args.full.absolute(), args.kit.absolute(), args.target, args.output.absolute(),
                         args.linux_setup.absolute() if args.linux_setup else None)
    except (OSError, ValueError, KeyError, tarfile.TarError, zipfile.BadZipFile) as exc:
        print("SDK: " + str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
