"""Run a transfer trial with selected test binaries. Never treat this as Full installation evidence."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from accept_network import api, client, environment, private_ip, require, send, serve, sha
from layout import digest, document, object_pairs, ordinary, safe_file


def inputs(execs):
    binaries = {name:sha(getattr(execs, name)) for name in ("console", "portal", "dispatcher", "compute")}
    return dict(binaries=binaries, project=api.project_id(execs.project))


def private_copy(execs, destination, manifest, expected):
    """Keep the Windows console's event log and project history in the trial folder."""
    base = execs.console.parent
    ordinary(manifest)
    raw = manifest.read_bytes()
    require(digest(raw)==expected, "Different binary directory manifest")
    entries = json.loads(raw, object_pairs_hook=object_pairs)
    require(isinstance(entries,dict) and len(entries)>0, "Empty image")
    require(len({name.casefold() for name in entries})==len(entries), "Duplicate image name")
    paths = {k:v for k,v in vars(execs).items() if k!="openssl"}
    require(all(v.parent==base for v in paths.values()), "Expected a flat test layout")
    required = {p.name for name,p in paths.items() if name!="project"}
    required.update(execs.project.name+"/"+name for name in api.NAMES)
    require(required.issubset(entries), "Missing binary or project in manifest")
    destination.mkdir()
    for name,pin in entries.items():
        src = safe_file(base,name)
        target = destination/name
        target.parent.mkdir(parents=True,exist_ok=True)
        with src.open("rb") as reader, target.open("xb") as writer:
            shutil.copyfileobj(reader,writer)
        require(sha(target)==pin,"Windows test image changed")
    return SimpleNamespace(openssl=execs.openssl,**{k:destination/v.name for k,v in paths.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("serve", "client"))
    parser.add_argument("--address", type=private_ip, required=True)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--version", required=True)
    parser.add_argument("--shared-role", choices=("server", "151", "152"))
    parser.add_argument("--nested", action="store_true", help="Transfer and run the nested Fig5 copy")
    parser.add_argument("--inputs-sha256", required=True)
    parser.add_argument("--lib", type=Path, action="append", default=[])
    parser.add_argument("--openssl-config", type=Path)
    if os.name == "nt":
        parser.add_argument("--image", type=Path, required=True, help="Manifest of the Windows test folder")
        parser.add_argument("--image-sha256", required=True)
    for name in ("console", "dispatcher", "compute", "portal", "project", "scratch", "openssl"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    require(args.port == 0 or 1024 <= args.port <= 65535, "Invalid port")
    args.transfer = True
    args.execs = SimpleNamespace(**{name:getattr(args,name) for name in
                                   ("console","portal","compute","dispatcher","project","openssl")})
    paths = [*vars(args.execs).values(), *args.lib, args.scratch]
    if args.openssl_config:
        paths.append(args.openssl_config)
    require(all(p.is_absolute() and p.resolve(strict=True)==p for p in paths), "Expected absolute paths")
    require(all(p.is_dir() for p in [args.scratch,args.project,*args.lib]), "Expected a directory")
    source = args.execs
    before = inputs(source)
    require(digest(document(before))==args.inputs_sha256, "Different executables or project")
    with TemporaryDirectory(prefix="nm-build-pair-",dir=args.scratch) as area:
        root = Path(area)
        env = environment(root/"home")
        edition = {}
        if os.name == "nt":
            args.execs = private_copy(source, root/"program", args.image, args.image_sha256)
            require(before==inputs(args.execs), "Different private copy")
            env["PATH"] = os.pathsep.join([str(args.execs.portal.parent), *map(str,args.lib),env["PATH"]])
            edition["privateImage"] = args.image_sha256
        else:
            env["LD_LIBRARY_PATH"] = os.pathsep.join(map(str,args.lib))
        if args.openssl_config:
            env["OPENSSL_CONF"] = str(args.openssl_config)
        os.environ.clear()
        os.environ.update(env)
        version = subprocess.run([args.execs.console,"--version"], cwd=root, stdin=subprocess.DEVNULL,
                                 capture_output=True, timeout=30)
        require(not version.returncode and version.stdout.strip()==("NeuroModelerConsole "+args.version).encode(),
                "Wrong console version")
        send("installed", role=args.role, info=dict(scope="build-test", version=args.version,
             files=len(before["binaries"])+len(api.NAMES), inputsSha256=args.inputs_sha256, **edition, **before))
        try:
            if args.shared_role:
                from shared_restart import serve_pair, participant
                require(args.nested and (args.shared_role == "server") == (args.role == "serve"),
                        "Invalid shared role or layout")
                result = (serve_pair if args.role == "serve" else participant)(args, root)
            else:
                result = (serve if args.role=="serve" else client)(args, root)
            require(before==inputs(args.execs)==inputs(source) and not list(root.rglob("worker.lock")), "Runtime changed or busy")
        finally:
            if os.name=="nt":
                time.sleep(1)
    send("done", role=args.role, report=result, released=not root.exists())


if __name__=="__main__":
    main()
