"""Build Nmsdk with system Qt on Linux, then run the shared Fig5 smoke test."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
import tarfile

PRESET = "linux-gcc-release-local"
SMOKE = Path(__file__).resolve().with_name("smoke.py")


def unpack(archive, expected, root):
    """Consume only regular files from an export_baseline.py archive."""
    digest = hashlib.sha256()
    root.mkdir()
    with archive.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
        if digest.hexdigest() != expected.lower():
            raise ValueError(f"{archive}: expected {expected}, got {digest.hexdigest()}")
        f.seek(0)
        with tarfile.open(fileobj=f, mode="r|gz") as tar:
            for entry in tar:
                path = Path(entry.name)
                if not entry.isfile() or path.anchor or ".." in path.parts:
                    raise ValueError(f"unexpected archive entry: {entry.name}")
                dest = root / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(entry) as src, dest.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
    manifest = json.loads((root / "Docs/ResearchPortal/baseline.json").read_bytes())
    return {entry["path"]: entry["base"] for entry in manifest["repositories"]}


def run(args, report):
    out = args.out
    root = out / "source" if args.archive else args.source
    env = dict(PATH=os.environ["PATH"], LANG="C.UTF-8", HOME=str(out),
               GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    for key in ("QT_ROOT", "CMAKE_PREFIX_PATH", "LD_LIBRARY_PATH", "PKG_CONFIG_PATH"):
        if key in os.environ:
            env[key] = os.environ[key]
    build = out / "build"
    report.update(platform=platform.platform(), qt=args.qt, preset=PRESET, source=str(root), commands=[])

    def command(name, argv, timeout=120):
        log = out / (name + ".log")
        argv = [str(x) for x in argv]
        item = dict(step=name, argv=argv, cwd=str(root), log=log.name)
        report["step"] = name
        report["commands"].append(item)
        print(name, log, flush=True)
        with log.open("xb") as stream:
            with subprocess.Popen(argv, cwd=root, env=env, stdin=subprocess.DEVNULL,
                                  stdout=stream, stderr=subprocess.STDOUT, start_new_session=True) as proc:
                try:
                    code = proc.wait(timeout)
                except (KeyboardInterrupt, subprocess.TimeoutExpired):
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    raise
        item["exit_code"] = code
        if code:
            raise RuntimeError(f"{name} returned {code}, see {log}")
        return log

    report["step"] = "inputs"
    if not SMOKE.is_file():
        raise ValueError(f"missing companion {SMOKE}")
    report["smoke_sha256"] = hashlib.sha256(SMOKE.read_bytes()).hexdigest()
    if args.archive:
        report["bases"] = unpack(args.archive, args.archive_sha256, root)
        report["archive_sha256"] = args.archive_sha256.lower()
    else:
        if command("git-root", ["git", "rev-parse", "--show-toplevel"]).read_text().strip() != str(root):
            raise ValueError("--source must point to the Git root")
        report["revision"] = command("revision", ["git", "rev-parse", "HEAD"]).read_text().strip()
        subs = command("submodules", ["git", "submodule", "status", "--recursive"]).read_text().splitlines()
        if not subs or any(not line.startswith(" ") for line in subs):
            raise ValueError("uninitialized, changed or conflicting submodules")
        if command("status", ["git", "status", "--porcelain", "--ignore-submodules=none"]).stat().st_size:
            raise ValueError("use a clean checkout, see status.log")
    backend = "ninja" if shutil.which("ninja", path=env["PATH"]) else "make"
    report["backend"] = backend
    for tool in ("cmake", backend, "gcc", "g++"):
        command(tool + "-version", [tool, "--version"])
    generator = [] if backend == "ninja" else ["-G", "Unix Makefiles"]
    config = command("configure", ["cmake", "--preset", PRESET, *generator, "-B", build,
                                   "-DRDK_LLM_BUILD_EMBEDDED=OFF", "-DBUILD_TESTING=OFF",
                                   "-DNMSDK_EDUCATION_TEST=OFF", "-DNMSDK_USE_WEBENGINE=OFF",
                                   f"-DQT_VERSION_MAJOR={args.qt}", "-DFETCHCONTENT_FULLY_DISCONNECTED=ON"],
                     timeout=600)
    if f"Nmsdk: Qt{args.qt} (local)" not in config.read_text(errors="replace"):
        raise ValueError("selected local Qt version was not confirmed by CMake")
    command("build", ["cmake", "--build", build, "--parallel", args.jobs, "--target",
                      "NeuroModeler", "NeuroModelerConsole"], timeout=14400)
    report["step"] = "binaries"
    runtime = build / "runtime/Release"
    for name in ("NeuroModeler", "NeuroModelerConsole"):
        exe = runtime / name
        with exe.open("rb") as f:
            if f.read(4) != b"\x7fELF" or not exe.resolve().is_relative_to(build):
                raise ValueError(f"expected a newly built ELF executable at {exe}")
    test = out / "test"
    command("smoke", [sys.executable, "-I", "-B", SMOKE, "--source", root,
                      "--runtime", runtime, "--out", test], timeout=300)
    result = json.loads((test / "result.json").read_bytes())
    expected = {"PGenerator": 3200, "IaF": 3200, "CSNM": 3200}
    if result["status"] != "passed" or any(
        result[name]["exit_code"] != 0 or result[name]["ticks"] != expected for name in ("console", "gui")
    ):
        raise ValueError("incomplete Fig5 test, see test/result.json")
    report["test"] = "test/result.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--source", type=Path, help="clean Git checkout")
    source.add_argument("--archive", type=Path, help="complete export_baseline.py archive")
    parser.add_argument("--archive-sha256", help="expected SHA-256, required with --archive")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--qt", choices=("5", "6"), default="5")
    args = parser.parse_args()
    if not sys.platform.startswith("linux"):
        parser.error("Linux is required")
    if bool(args.archive_sha256) != bool(args.archive) or args.jobs < 1:
        parser.error("use --archive with --archive-sha256 and select a positive --jobs")
    args.out = args.out.resolve()
    if args.source:
        args.source = args.source.resolve()
        if args.out.is_relative_to(args.source):
            parser.error("--out must be outside --source")
    try:
        args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
    except OSError as exc:
        parser.error(str(exc))
    report = dict(status="failed", started_utc=datetime.now(timezone.utc).isoformat())
    try:
        run(args, report)
        report.update(status="passed", step="complete")
    except (OSError, RuntimeError, ValueError, LookupError, TypeError, tarfile.TarError,
            subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"
        print(report["error"], file=sys.stderr)
    finally:
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        (args.out / "result.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(report["status"], args.out / "result.json")
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
