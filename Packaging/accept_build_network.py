"""Run a transfer trial with selected test binaries. Never treat this as Full installation evidence."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import argparse
import os
import subprocess
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from accept_network import api, client, environment, private_ip, require, send, serve, sha
from layout import digest, document


def inputs(execs):
    binaries = {name:sha(getattr(execs, name)) for name in ("console", "portal", "dispatcher", "compute")}
    return dict(binaries=binaries, project=api.project_id(execs.project))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("serve", "client"))
    parser.add_argument("--address", type=private_ip, required=True)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--version", required=True)
    parser.add_argument("--inputs-sha256", required=True)
    parser.add_argument("--lib", type=Path, action="append", default=[])
    parser.add_argument("--openssl-config", type=Path)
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
    before = inputs(args.execs)
    require(digest(document(before))==args.inputs_sha256, "Different executables or project")
    with TemporaryDirectory(prefix="nm-build-pair-",dir=args.scratch) as area:
        root = Path(area)
        env = environment(root/"home")
        if os.name == "nt":
            env["PATH"] = os.pathsep.join([str(args.portal.parent),str(args.console.parent),
                                           *map(str,args.lib),env["PATH"]])
        else:
            env["LD_LIBRARY_PATH"] = os.pathsep.join(map(str,args.lib))
        if args.openssl_config:
            env["OPENSSL_CONF"] = str(args.openssl_config)
        os.environ.clear()
        os.environ.update(env)
        version = subprocess.run([args.console,"--version"], cwd=root, stdin=subprocess.DEVNULL,
                                 capture_output=True, timeout=30)
        require(not version.returncode and version.stdout.strip()==("NeuroModelerConsole "+args.version).encode(),
                "Wrong console version")
        send("installed", role=args.role, info=dict(scope="build-test", version=args.version,
             files=len(before["binaries"])+len(api.NAMES), inputsSha256=args.inputs_sha256, **before))
        try:
            result = (serve if args.role=="serve" else client)(args, root)
            require(before==inputs(args.execs) and not list(root.rglob("worker.lock")), "Runtime changed or busy")
        finally:
            if os.name=="nt":
                time.sleep(1)
    send("done", role=args.role, report=result, released=not root.exists())


if __name__=="__main__":
    main()
