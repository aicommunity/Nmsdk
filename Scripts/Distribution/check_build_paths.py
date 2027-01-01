"""Verify producer roots in Release artifacts, without printing their actual values."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import stat
import sys


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def ordinary(path, directory=False):
    mode = path.lstat()
    require(not getattr(mode, "st_file_attributes", 0) & 0x400 and
            (stat.S_ISDIR(mode.st_mode) if directory else stat.S_ISREG(mode.st_mode)),
            "Unexpected link or file kind")
    return path


def terms(roots, windows):
    """Match narrow and wide paths, including native Windows separators."""
    result = {}
    for key, path in roots.items():
        name = str(path).rstrip("/\\")
        require(path.is_absolute() and path.parent != path and name, "Expected an absolute directory")
        if windows:
            name = name.replace("\\", "/")
        variants = [name.encode("utf-8"), name.encode("utf-16-le")]
        if windows and os.name == "nt":
            try:
                variants.append(name.encode("mbcs", errors="strict"))
            except UnicodeEncodeError:
                pass
        for value in variants:
            result.setdefault(value.lower() if windows else value, key)
    require(result, "Missing source and build roots")
    return result


def inspect(stream, needles, windows, size=2**20):
    tail = b""
    length = max(map(len, needles)) + 2
    matches = set()
    digest = hashlib.sha256()
    count = 0
    for part in iter(lambda: stream.read(size), b""):
        count += len(part)
        digest.update(part)
        if windows:
            part = part.lower().replace(b"\\", b"/")
        block = tail + part
        for value, key in needles.items():
            if key not in matches and value in block:
                matches.add(key)
        tail = block[-length:]
    require(count, "Empty build artifact")
    return dict(bytes=count, sha256=digest.hexdigest(), found=sorted(matches))


def artifacts(build, config, images):
    # The Release builds use Ninja or Makefiles. Exclude compiler probes,
    # CMake dependency files and build logs. Do not follow symlinked trees.
    for image in images:
        require(image.is_relative_to(build) and ".." not in image.parts, "Image outside build")
        require(image.resolve(strict=True) == image, "Indirect image path")
        yield "image", ordinary(image)
    libraries = ordinary(build / "lib" / config, True)
    for path in sorted(libraries.iterdir()):
        if path.suffix in (".a", ".lib"):
            yield "library", ordinary(path)

    def failed(error):
        raise error

    for folder, dirs, names in os.walk(build, onerror=failed):
        base = Path(folder)
        if base == build:
            dirs[:] = [d for d in dirs if d not in ("Public", "Testing", "runtime", "portal", "_deps")]
        for d in dirs:
            ordinary(base / d, True)
        parts = base.relative_to(build).parts
        if not any(a == "CMakeFiles" and b.endswith(".dir") for a, b in zip(parts, parts[1:])):
            continue
        for name in names:
            if name.endswith((".obj", ".o")):
                yield "object", ordinary(base / name)


def audit(build, config, roots, images):
    require(config == "Release", "Expected a Release build")
    require(len(images) == len(set(images)) > 0, "Missing or duplicate image")
    require(build.is_absolute() and build == build.resolve(strict=True), "Unresolved build")
    ordinary(build, True)
    windows = os.name == "nt"
    needles = terms(roots, windows)
    files = {}
    counts = Counter()
    flagged = Counter()
    for kind, path in artifacts(build, config, images):
        relative = path.relative_to(build).as_posix()
        require(relative not in files, "Duplicate build artifact")
        with path.open("rb") as stream:
            entry = inspect(stream, needles, windows)
        files[relative] = dict(kind=kind, **entry)
        counts[kind] += 1
        if entry["found"]:
            flagged[kind] += 1
    require(counts["object"] and counts["library"], "Missing objects or archives")
    return dict(schema=1, config=config, windows=windows, roots=sorted(roots), files=files,
                counts=dict(counts), flagged=dict(flagged), clean=not flagged)


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--image", type=Path, action="append", required=True)
    parser.add_argument("--dependency", type=Path, action="append", default=[])
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    require(args.source != args.build, "Select a separate build directory")
    roots = {"source": args.source, "build": args.build}
    for i, folder in enumerate(args.dependency, start=1):
        roots["dependency" + str(i)] = folder
    result = audit(args.build, args.config, roots, args.image)
    if args.report:
        with args.report.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(result, out, sort_keys=True, indent=2)
            out.write("\n")
    for path, entry in result["files"].items():
        if entry["found"]:
            print("Producer path:", path, ", ".join(entry["found"]), file=sys.stderr)
    print(json.dumps({key: value for key, value in result.items() if key != "files"}, sort_keys=True))
    return 0 if result["clean"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as exc:
        sys.exit("Build path audit failed: " + (str(exc) if isinstance(exc, ValueError) else type(exc).__name__))
