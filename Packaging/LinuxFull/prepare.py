"""Build-side only. Create the private Full companion or check an existing one.

This intentionally targets one local-test package. It neither approves new
inputs nor changes the official index, package or installer.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
import zipfile


HERE = Path(__file__).parent.resolve()
PROFILE = "eb7e954d3ee89a2908d91acfa6225e3154a462cbc33c0639b7a9a66342fc0478"
TEMPLATE = "191e4f95d592dbe172f8224ffecd4a74d1d1238164686eab7ff638344f4a05b2"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def source_files(folder, approved):
    lib = folder.resolve(strict=True)
    require(lib.is_dir(), "Library directory")
    entries = {}
    for name, row in approved.items():
        require(re.fullmatch(r"lib[A-Za-z0-9+._-]+", name), "Library name")
        src = (lib / name).resolve(strict=True)
        require(src.is_relative_to(lib) and src.is_file(), name)
        require(src.stat().st_size == row["size"] and digest(src) == row["sha256"], name)
        entries[name] = src
    return entries


def recipe():
    raw = (HERE / "Profile04.json").read_bytes()
    require(sha256(raw).hexdigest() == PROFILE, "Reference profile")
    p = json.loads(raw)
    require(p["scope"] == "local-test" and p["releaseAuthorized"] is False, "Local tests only")
    require(set(p["media"]) == {"NeuroModelerSetup", "layout.json", "payload/base.zip",
                                "payload/developer.zip"} and len(p["libraries"]) == 31, "Inventory")
    refs = {"Full/" + n: h for n, h in p["media"].items()}
    refs.update({"lib/" + n: v["sha256"] for n, v in p["libraries"].items()})
    template = (HERE / "StartLinux.in").read_bytes()
    require(sha256(template).hexdigest() == TEMPLATE, "Shell template")
    body = template.decode().replace("@layout@", p["media"]["layout.json"])
    body = body.replace("@count@", str(len(refs) + 4))
    body = body.replace("@files@", "\n".join(h + "  " + f for f, h in sorted(refs.items())))
    require(sha256(body.encode()).hexdigest() == p["start"], "Generated wrapper")
    refs["StartLinux"] = p["start"]
    return p, refs, body.encode()


def inspect(folder, refs, *, desktop=False):
    require(folder.is_dir() and not folder.is_symlink(), "Invalid destination")
    expected = set(refs) | (DESKTOP_DIRS if desktop else {"Full", "Full/payload", "lib"})
    require({p.relative_to(folder).as_posix() for p in folder.rglob("*")} == expected, "Unexpected entry")
    for item in ["", *sorted(expected)]:
        path = folder / item
        mode = path.lstat().st_mode
        require(not (mode & 0o222) and not path.is_symlink(), "Writable entry or link " + item)
        if item in refs:
            require(stat.S_ISREG(mode) and path.stat().st_nlink == 1, "Invalid file " + item)
            need_exec = item in (DESKTOP_EXE if desktop else ("StartLinux", "Full/NeuroModelerSetup"))
            require(bool(mode & 0o111) == need_exec and digest(path) == refs[item], "File mismatch " + item)
        else:
            require(stat.S_ISDIR(mode), "Directory required")
        if desktop:
            require(stat.S_IMODE(mode) == desktop_mode(item), "Desktop permissions " + item)


def payload_libraries(tree, profile, *, extension=None):
    """Populate only lib/ from approved base bytes in the private staging tree."""
    media = tree / "Full"
    for name, expected in profile["media"].items():
        require(digest(media / name) == expected, "Media SHA-256: " + name)
    index = json.loads((media / "layout.json").read_bytes())
    require(index["schema"] == 1 and all(index[k] == profile[k] for k in ("qt", "target", "version")),
            "Index target")
    name = "payload/base.zip"
    payload = media / name
    require(index["parts"]["base"] == dict(path=name, size=payload.stat().st_size,
                                           sha256=profile["media"][name]), "Base descriptor")
    expected = {k: v for k, v in index["files"].items() if v["part"] == "base"}
    with zipfile.ZipFile(payload) as z:
        require(z.namelist() == sorted(expected), "Base entries")
        if extension is None:
            rows = {}
            for name, row in profile["libraries"].items():
                require(re.fullmatch(r"lib[A-Za-z0-9+._-]+", name), "Library name")
                rows["lib/" + name] = row
            destination = tree
        else:
            destination, rows = extension
            check_xcb(rows)
        for library, row in rows.items():
            member = "Bin/Platform/Linux/" + library
            require(expected.get(member) == dict(part="base", executable=False, size=row["size"],
                                                  sha256=row["sha256"]), "Library descriptor: " + library)
            info = z.getinfo(member)
            require(info.external_attr >> 16 == 0o100644 and info.compress_type == zipfile.ZIP_STORED
                    and info.file_size == info.compress_size == row["size"], "Library entry: " + library)
            target = destination / library
            with z.open(info) as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst)
            require(target.stat().st_size == row["size"] and digest(target) == row["sha256"],
                    "Library SHA-256: " + library)


def create(output, full, sources, p, refs, body):
    require(not output.exists() and not output.is_symlink(), "Use a new private destination")
    parent = output.parent.resolve(strict=True)
    require(parent.is_dir() and output.name not in ("", ".", ".."), "Invalid output")
    require(not any(c in str(parent / output.name) for c in ":;$\n\r"), "Loader path")
    # Full is an uncompressed, independently pinned ZIP. The staging tree is
    # renamed in place. Account for the companion, metadata and script too.
    required = full.stat().st_size + sum(x["size"] for x in p["libraries"].values()) + len(body)
    require(shutil.disk_usage(parent).free >= required + 8 * 1024 ** 2, "Insufficient staging space")
    # Staging and final folder must be in the same private, trusted parent.
    with tempfile.TemporaryDirectory(dir=parent, prefix="portable-") as stage:
        # A read-only directory can be renamed within its own parent. Moving
        # it between parents would also need write permission to change '..'.
        tree = Path(stage)
        for name in ("Full", "Full/payload", "lib"):
            (tree / name).mkdir(mode=0o700)
        with zipfile.ZipFile(full) as z:
            require(sorted(z.namelist()) == sorted(p["media"]), "Full archive entries")
            for name in p["media"]:
                info = z.getinfo(name)
                require(stat.S_ISREG(info.external_attr >> 16) and info.file_size < 500 * 1024 ** 2, name)
                with z.open(info) as src, (tree / "Full" / name).open("xb") as dst:
                    shutil.copyfileobj(src, dst)
        if sources is None:
            payload_libraries(tree, p)
        else:
            for name, source in sources.items():
                with source.open("rb") as src, (tree / "lib" / name).open("xb") as dst:
                    shutil.copyfileobj(src, dst)
        (tree / "StartLinux").write_bytes(body)
        for item in refs:
            (tree / item).chmod(0o500 if item in ("StartLinux", "Full/NeuroModelerSetup") else 0o400)
        for folder in ("Full/payload", "Full", "lib", ""):
            (tree / folder).chmod(0o500)
        inspect(tree, refs)
        require(not output.exists() and not output.is_symlink(), "Destination occupied")
        tree.rename(output)


DESKTOP = "9a8b01a8e6394f69e5d4de97400a34d473c8fa6da2847cda9dcc9bf14b583ad6"
DESKTOP_DIRS = {"Medium", "Medium/Full", "Medium/Full/payload", "Medium/lib",
                "Xcb", "Xcb/lib", "Xcb/plugins", "Xcb/plugins/platforms"}
DESKTOP_EXE = {"StartDesktop", "Medium/StartLinux", "Medium/Full/NeuroModelerSetup"}


def desktop_mode(name):
    return 0o500 if not name or name in DESKTOP_DIRS or name in DESKTOP_EXE else 0o400


def check_xcb(rows):
    plugin = "plugins/platforms/libqxcb.so"
    require(len(rows) == 19 and plugin in rows and
            all(n == plugin or re.fullmatch(r"lib/lib[A-Za-z0-9+._-]+", n) for n in rows), "X11 inventory")


def desktop_recipe(profile, refs):
    raw = (HERE / "Desktop04.json").read_bytes()
    require(sha256(raw).hexdigest() == DESKTOP, "Desktop profile")
    p = json.loads(raw)
    require(p["schema"] == 1 and p["scope"] == "local-test" and p["releaseAuthorized"] is False
            and p["consoleProfile"] == PROFILE and p["layout"] == profile["media"]["layout.json"],
            "Desktop target")
    check_xcb(p["libraries"])
    fonts = (HERE / "fonts.conf").read_bytes()
    template = (HERE / "StartDesktop.in").read_bytes()
    require(sha256(fonts).hexdigest() == p["fonts"] and sha256(template).hexdigest() == p["template"],
            "Desktop template")
    checks = {"Medium/" + name: h for name, h in refs.items()}
    checks.update({"Xcb/" + name: row["sha256"] for name, row in p["libraries"].items()})
    checks["Xcb/fonts.conf"] = p["fonts"]
    lines = (f"{h} {desktop_mode(name):o} {name}" for name, h in sorted(checks.items()))
    body = template.decode().replace("@layout@", p["layout"]).replace("@files@", "\n".join(lines))
    body = body.replace("@count@", str(len(checks) + 1 + len(DESKTOP_DIRS))).encode()
    require(sha256(body).hexdigest() == p["start"], "Generated desktop wrapper")
    checks["StartDesktop"] = p["start"]
    return p, checks, body, fonts


def create_desktop(output, full, console, desktop):
    profile, refs, body = console
    p, checks, script, fonts = desktop
    parent = output.parent.resolve(strict=True)
    require(not output.exists() and not output.is_symlink() and parent.is_dir()
            and output.name not in ("", ".", ".."), "Use a new private destination")
    require(not any(c in str(parent / output.name) for c in ":;$\n\r"), "Loader path")
    total = sum(v["size"] for row in (profile, p) for v in row["libraries"].values())
    total += full.stat().st_size + len(body) + len(script) + len(fonts)
    require(shutil.disk_usage(parent).free >= total + 8 * 1024 ** 2, "Insufficient staging space")
    with tempfile.TemporaryDirectory(dir=parent, prefix="desktop-") as stage:
        tree = Path(stage)
        create(tree / "Medium", full, None, profile, refs, body)
        xcb = tree / "Xcb"
        for folder in ("lib", "plugins/platforms"):
            (xcb / folder).mkdir(parents=True, mode=0o700)
        payload_libraries(tree / "Medium", profile, extension=(xcb, p["libraries"]))
        (xcb / "fonts.conf").write_bytes(fonts)
        (tree / "StartDesktop").write_bytes(script)
        for name in checks:
            if not name.startswith("Medium/"):
                (tree / name).chmod(desktop_mode(name))
        for folder in ("Xcb/plugins/platforms", "Xcb/plugins", "Xcb/lib", "Xcb", ""):
            (tree / folder).chmod(0o500)
        inspect(tree, checks, desktop=True)
        require(not output.exists() and not output.is_symlink(), "Destination occupied")
        tree.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", type=Path, required=True, help="Local Full.zip")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--libraries", type=Path, help="Use this approved ELF directory instead of the base payload")
    source.add_argument("--desktop", action="store_true", help="Build the separate, pinned X11 trial from Full.zip")
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--out", type=Path)
    choice.add_argument("--check", type=Path)
    args = parser.parse_args()
    require(os.name == "posix", "A Linux build host is required")
    os.umask(0o077)
    profile, refs, script = recipe()
    require(args.full.is_file() and not args.full.is_symlink() and digest(args.full) == profile["full"], "Full SHA-256")
    if args.desktop:
        desktop = desktop_recipe(profile, refs)
        p, checks, _, _ = desktop
        if args.out:
            create_desktop(args.out, args.full, (profile, refs, script), desktop)
        inspect(args.out or args.check, checks, desktop=True)
        print(json.dumps({"scope": p["scope"], "releaseAuthorized": False, "version": profile["version"],
                          "start": p["start"], "index": p["layout"], "desktop": True, "files": len(checks),
                          "libraries": len(profile["libraries"]), "additional": len(p["libraries"])}, sort_keys=True))
        return
    sources = source_files(args.libraries, profile["libraries"]) if args.libraries else None
    if args.out:
        create(args.out, args.full, sources, profile, refs, script)
    inspect(args.out or args.check, refs)
    print(json.dumps({"scope": "local-test", "releaseAuthorized": False, "version": profile["version"],
                      "start": profile["start"], "index": profile["media"]["layout.json"],
                      "libraries": len(profile["libraries"]), "files": len(refs)}, sort_keys=True))


if __name__ == "__main__":
    main()
