"""Check approved historical RDK projects and synthetic two-channel Fig5 configurations."""
import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from zipfile import ZipFile

LAB = "Bin/Configs/SpikeSamples/NM-Neurons/"
FIG = LAB + "Article2022/Fig5"
IRIS = "Bin/Configs/StructuralTraining/Catalog/Profiles/Iris2022"
STATES = LAB + "CableModel/CableNeuronMulti_CSNM_Nsyn"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    value = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def read_approved(args):
    require(re.fullmatch("[0-9a-f]{64}", args.approved) and digest(args.layout) == args.approved,
            "The supplied layout does not match the approved hash")
    layout = json.loads(args.layout.read_bytes())
    part = layout["parts"]["base"]
    require(layout["schema"] == 1 and part["path"] == "payload/base.zip"
            and part["size"] == args.base_zip.stat().st_size and digest(args.base_zip) == part["sha256"],
            "Unexpected base package")
    table = {n: f for n, f in layout["files"].items() if f["part"] == "base"}
    chosen = {}
    counts = {k: 0 for k in ("1.0", "2.0", "2.1")}
    with ZipFile(args.base_zip) as archive:
        def approved(name):
            item = table[name]
            require(archive.getinfo(name).file_size == item["size"] < 32 * 1024 * 1024, "Size mismatch")
            data = archive.read(name)
            require(sha256(data).hexdigest() == item["sha256"], "File hash mismatch")
            return data

        for name in sorted(table):
            folder, _, ini = name.rpartition("/")
            if ini.lower() != "project.ini" or not (folder.startswith(LAB) or folder == IRIS):
                continue
            xml = approved(name)
            header = re.match(rb'<Project(?: Version="(1\.0|2\.0|2\.1)")?>', xml)
            require(header and b"<NumEngines>1</NumEngines>" in xml, "Unreviewed configuration shape")
            version = (header[1] or b"1.0").decode()
            if folder != IRIS:
                counts[version] += 1
            if version == "2.1" and folder not in {FIG, IRIS, STATES}:
                continue
            files = {}
            for entry in table:
                parent, _, leaf = entry.rpartition("/")
                if parent != folder:
                    continue
                require(leaf in {"Model_00.xml", "model.xml", "Parameters_00.xml", "Parameters.xml",
                                 "README.md", "Description.rtf", "Interface.xml", "States_00.xml",
                                 "project.ini", "Project.ini", "input_data.txt"}, "Unreviewed project file")
                files[leaf] = approved(entry)
            chosen[folder] = (files, ini, version, header[1] is not None)
    require(counts == {"1.0": 8, "2.0": 2, "2.1": 58} and len(chosen) == 13
            and {FIG, IRIS, STATES} <= set(chosen), "Unexpected coverage of public archives")
    return layout["version"], part["sha256"], chosen, counts


def inventory(folder):
    result = {}
    for p in (folder, *sorted(folder.rglob("*"))):
        require(not p.is_symlink(), "Unexpected symbolic link")
        st = p.stat()
        result[p.relative_to(folder).as_posix()] = (
            digest(p) if p.is_file() else None, st.st_mtime_ns, st.st_ino, st.st_mode)
    return result


class Changes:
    # Observe the entire tree, including transient create/delete and write/restore.
    # Exclude last-access time, which is allowed to change on a read.
    def __init__(self, path):
        self.path = path
        self.handle = None

    def __enter__(self):
        if sys.platform == "win32" and self.path.is_dir():
            k = self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            k.FindFirstChangeNotificationW.argtypes = [ctypes.c_wchar_p, ctypes.c_int, ctypes.c_ulong]
            k.FindFirstChangeNotificationW.restype = ctypes.c_void_p
            k.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
            k.WaitForSingleObject.restype = ctypes.c_ulong
            k.FindCloseChangeNotification.argtypes = [ctypes.c_void_p]
            self.handle = k.FindFirstChangeNotificationW(str(self.path), True, 1 | 2 | 4 | 8 | 16 | 64)
            if self.handle in (None, ctypes.c_void_p(-1).value):
                raise ctypes.WinError(ctypes.get_last_error())
        return self

    def changed(self, timeout=100):
        if self.handle is None:
            return None
        status = self.kernel.WaitForSingleObject(self.handle, timeout)
        require(status in (0, 258), "Cannot read change notifications")
        return status == 0

    def __exit__(self, *_):
        if self.handle is not None:
            require(self.kernel.FindCloseChangeNotification(self.handle), "Cannot close directory observer")


def double_fig5(files, version):
    """Derive two distinct relative model/parameter pairs from the public 2.1 project."""
    xml = files["project.ini"].replace(b'Version="2.1"', b'Version="' + version.encode() + b'"')
    xml = xml.replace(b"<NumEngines>1", b"<NumEngines>2").replace(b"<ProjectAutoSaveFlag>0", b"<ProjectAutoSaveFlag>1")
    top, rest = xml.split(b"<Channels>")
    bottom = rest.split(b"</Channels>")[1]
    raw = rest.split(b"<00>")[1].split(b"</00>")[0]
    channels = []
    output = {"README.md": files["README.md"], "Interface.xml": files["Interface.xml"]}
    for index in (0, 1):
        block = raw
        for key in ("Model_00.xml", "Parameters_00.xml"):
            path = f"../Channel{index+1:02}/{key}"
            block = block.replace(key.encode(), path.encode())
            output[path] = files[key]
        if version == "1.0":
            # 1.0 stores channel 0 unsuffixed, followed by name_1 etc. in General.
            if index:
                block = re.sub(rb"<(/?)(\w+)>", rb"<\1\2_1>", block)
            channels.append(block)
        else:
            channels.append(f"<{index:02}>".encode() + block + f"</{index:02}>".encode())
    if version == "1.0":
        xml = top.replace(b"</General>", b"".join(channels) + b"</General>") + bottom
    else:
        xml = top + b"<Channels>" + b"".join(channels) + b"</Channels>" + bottom
    output["project.ini"] = xml
    return output


def put(root, files):
    folder = root / "Project"
    folder.mkdir(parents=True)
    for name, data in files.items():
        dest = folder / name
        require(dest.resolve().is_relative_to(root), "Bad fixture location")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as stream:
            stream.write(data)
    return folder


def environment(args, name):
    home = args.out / "profile" / name
    home.mkdir(parents=True)
    env = {k: v for k, v in os.environ.items() if k.upper() in {
        "PATH", "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATHEXT", "LANG", "LC_ALL", "LD_LIBRARY_PATH"}}
    for key in ("PATH", "LD_LIBRARY_PATH"):
        env[key] = os.pathsep.join(str(d) for d in (args.console.parent, args.dll_dir, env.get(key)) if d)
    env.update(HOME=str(home), USERPROFILE=str(home), APPDATA=str(home / "app"),
               LOCALAPPDATA=str(home / "local"), XDG_CONFIG_HOME=str(home / "config"),
               XDG_CACHE_HOME=str(home / "cache"), USER="fixture", USERNAME="fixture",
               QT_QPA_PLATFORM="offscreen", NMSDK_LLM_ENABLE="0")
    return env


def run(args, key, folder, ini, count=1, rejection="", temp="first"):
    env = environment(args, key)
    scratch = args.out / "temp" / temp
    if temp == "blocked":
        if not scratch.exists():
            scratch.write_bytes(b"not a directory")
    else:
        scratch.mkdir(exist_ok=True)
    env.update(TEMP=str(scratch), TMP=str(scratch), TMPDIR=str(scratch))
    work = args.out / "working" / key / "run"
    work.mkdir(parents=True)
    path = folder / ini
    before = inventory(folder.parent)
    pristine = inventory(work.parent)
    with Changes(folder.parent) as source, Changes(scratch) as area:
        p = subprocess.run([args.exe, "--check-config", str(path)], cwd=work, env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=90, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        altered = source.changed()
        touched = area.changed()
    data = p.stdout + p.stderr
    (args.out / "logs" / (key + ".log")).write_bytes(data)
    log = data.decode("utf8", "replace")
    channels = re.search(r"Channels loaded: (\d+)/(\d+)", log)
    obs = dict(case=key, code=p.returncode, temp=temp, inputEvent=altered, tempEvent=touched,
               sameInput=before == inventory(folder.parent), sameCwd=pristine == inventory(work.parent),
               cleaned=not any(scratch.glob("nmsdk_validate_*")) if scratch.is_dir() else True,
               channels=channels[0] if channels else None, expectedRejection=rejection or None,
               inputProof=sha256(json.dumps(before, sort_keys=True).encode()).hexdigest())
    ok = obs["sameInput"] and obs["sameCwd"] and obs["cleaned"] and altered is not True and touched is not False
    if rejection:
        errors = p.stderr.decode("utf8", "replace").replace("\r\n", "\n")
        ok &= p.returncode == 1 and "Configuration is INVALID" in log and rejection in errors
        if temp == "blocked":
            ok &= obs["channels"] == "Channels loaded: 0/0" and "Model exists: No" in log
        else:
            missing = errors.split("Missing files:\n")[-1].splitlines()
            ok &= "Missing files:\n" in errors and bool(missing) and missing[0].strip().removeprefix("- ") == rejection
            ok &= f"Channel {count-1}:" in errors and rejection in errors.split("Missing files:")[0]
    else:
        ok &= p.returncode == 0 and "Configuration is VALID" in log and "Errors: 0" in log \
              and "Warnings: 0" in log and obs["channels"] == f"Channels loaded: {count}/{count}"
    if not rejection and count == 2:
        ok &= "Components count per channel: [0]=4 [1]=4" in log
    obs["ok"] = ok
    args.summary["results"].append(obs)
    print(key, p.returncode, obs["channels"], "PASS" if ok else "FAIL",flush=True)
    if not ok:
        print(log[-660:], flush=True)
    (args.out / "report.json").write_text(json.dumps(args.summary, indent=2) + "\n", "utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("console", "layout", "base-zip", "out", "dll-dir"):
        parser.add_argument("--"+key, type=Path, required=key!="dll-dir")
    parser.add_argument("--approved", required=True)
    args = parser.parse_args()
    require(not args.out.exists() and not args.out.is_symlink(), "Use a fresh output directory")
    args.out = args.out.resolve()
    require(not args.out.is_relative_to(Path(__file__).resolve().parents[1]),
            "Use a directory outside the source tree")
    args.console = args.console.resolve(strict=True)
    if args.dll_dir:
        args.dll_dir = args.dll_dir.resolve(strict=True)
    version, base_hash, samples, counts = read_approved(args)
    args.out.mkdir()
    for sub in ("app", "logs", "temp", "inputs"):
        (args.out / sub).mkdir()
    args.exe = args.out / "app" / args.console.name
    shutil.copy2(args.console, args.exe)
    require(digest(args.exe) == digest(args.console), "Incorrect private executable")
    with Changes(args.out / "inputs") as probe:
        marker = args.out / "inputs" / "monitor-check"
        marker.mkdir()
        (marker / "test").write_bytes(b"temporary")
        (marker / "test").unlink()
        marker.rmdir()
        live = probe.changed(2000)
        require(live is not False, "Directory observer did not report control writes")
    args.summary = dict(console=digest(args.exe), layout=args.approved, version=version,
                        baseZip=base_hash, neuronFormats=counts, liveControl=live, results=[])
    for i, (name, (files, ini, fmt, explicit)) in enumerate(samples.items(), 1):
        key = f"original{i:02}"
        folder = put(args.out / "inputs" / key, files)
        run(args, key, folder, ini)
        args.summary["results"][-1].update(source=name, format=fmt, versionPresent=explicit)
        if name == STATES:
            absent = dict(files)
            del absent["States_00.xml"]
            root = put(args.out / "inputs" / "stateMissing", absent)
            run(args, "stateMissing", root, ini, rejection="States_00.xml")
    for fmt in ("1.0", "2.0", "2.1"):
        files = double_fig5(samples[FIG][0], fmt)
        label = "format" + fmt.replace(".", "")
        folder = put(args.out / "inputs" / label, files)
        run(args, label, folder, "project.ini", 2)
        run(args, label+"Spaced", folder, "project.ini", 2, temp="second folder")
        missing = dict(files)
        name = "../Channel02/Parameters_00.xml"
        del missing[name]
        alt = put(args.out / "inputs" / (label+"Missing"), missing)
        run(args, label+"Missing", alt, "project.ini", 2, rejection=name)
        absent = dict(files)
        name = "../Channel02/Model_00.xml"
        del absent[name]
        alt = put(args.out / "inputs" / (label+"NoModel"), absent)
        run(args, label+"NoModel", alt, "project.ini", 2, rejection=name)
        run(args, label+"Blocked", folder, "project.ini", 2, rejection="Cannot prepare validation copy", temp="blocked")
        run(args, label+"Retry", folder, "project.ini", 2, temp="third")
    require(digest(args.base_zip) == base_hash and digest(args.layout) == args.approved, "Package changed")
    require(all(row["ok"] for row in args.summary["results"]), "See report.json and logs")
    print("PASS", len(args.summary["results"]))


if __name__ == "__main__":
    main()
