"""Test the C++17 shape exercise against the approved schema 1 or 3 media index."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess

from layout import (digest, document, exact_tree, load, measure, object_pairs, ordinary, require,
                    safe_file, sha, validate_names, write_new)

PREFIX = "Developer/PulseExample/"
SUCCESS = b"2720 signals of 97 samples, 14 invalid shapes, seven large ticks"


def verified_example(layout, pin, sample):
    ordinary(layout)
    require(sha(pin) and measure(layout)[1] == pin, "Unexpected layout digest")
    index = load(layout)
    require(isinstance(index, dict) and digest(document(index)) == pin
            and type(index.get("schema")) is int and index["schema"] in (1, 3)
            and isinstance(index.get("files"), dict) and isinstance(index.get("version"), str)
            and re.fullmatch(r"0[.]0[.]0[.][0-9]+", index["version"]), "Expected a local test index")
    if index["schema"] == 3:
        # Lite and Full share the approved media index. The installed choice record
        # and a separate archive are neither needed nor a substitute for this pin.
        require(index.get("distribution") == "components" and isinstance(index.get("parts"), dict),
                "Expected a components index")
        part = index["parts"].get("developer")
        require(isinstance(part, dict) and set(part) == {"path", "size", "sha256"}
                and part["path"] == "payload/developer.zip" and sha(part["sha256"])
                and type(part["size"]) is int and part["size"] > 0, "Invalid Developer descriptor")
    else:
        require("distribution" not in index, "Unexpected distribution for schema 1")
    rows = {name[len(PREFIX):]: desc for name, desc in index["files"].items() if name.startswith(PREFIX)}
    validate_names(rows)
    require({"CMakeLists.txt", "PulseShape.h", "tests/Shape.cpp", "Factory.h", "Factory.cpp",
             "NCoursePulse.h", "DeveloperLibrary.h", "SourceVersion.json"} <= rows.keys(),
            "Developer source set incomplete")
    exact_tree(sample, rows)
    files = {}
    for name, row in rows.items():
        path = safe_file(sample, name)
        require(isinstance(row, dict) and row.get("part") == "developer" and row.get("executable") is False
                and type(row.get("size")) is int and path.stat().st_size == row["size"]
                and 0 < row["size"] <= 2**20 and sha(row.get("sha256")), "Unexpected source entry")
        files[name] = path.read_bytes()
        require(digest(files[name]) == row["sha256"], "Unexpected source content")
    metadata = dict(version=index["version"])
    if index["schema"] == 3:
        # In .20 the Windows and Linux source labels remain .9 and .7 respectively.
        source = json.loads(files["SourceVersion.json"], object_pairs_hook=object_pairs)
        require(isinstance(source, dict) and isinstance(source.get("applicationLabel"), str)
                and re.fullmatch(r"0[.]0[.]0[.][0-9]+", source["applicationLabel"]),
                "Invalid application label")
        metadata.update(schema=3, applicationLabel=source["applicationLabel"])
    return metadata, files


def example(layout, pin, sample):
    metadata, files = verified_example(layout, pin, sample)
    return metadata["version"], files


def copy_for_build(out, files):
    out.mkdir(mode=0o700)
    for name, data in files.items():
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        write_new(path, data)
    check_copy(out, files)


def check_copy(root, files):
    exact_tree(root, files)
    for name, raw in files.items():
        require(safe_file(root, name).read_bytes() == raw, "Example modified during test")


def extra_tick(header):
    old = b"< static_cast<unsigned>(width)"
    require(header.count(old) == 1, "The exercise has changed. Check the boundary first.")
    return header.replace(old, b"<= static_cast<unsigned>(width)")


def run(layout, pin, sample, out):
    require(out.is_absolute() and out.resolve() == out and not out.is_relative_to(sample.resolve())
            and out.parent.is_dir() and not out.exists(), "Use a new private work directory outside the example")
    metadata, files = verified_example(layout, pin, sample)
    bad = extra_tick(files["PulseShape.h"])
    cmake, ctest = shutil.which("cmake"), shutil.which("ctest")
    require(cmake and ctest, "Add the prepared CMake and CTest tools to PATH before starting")
    out.mkdir(mode=0o700)
    source, build = out / "Sample", out / "build"
    copy_for_build(source, files)
    logs = {}

    def invoke(key, args, fails=False, directory=out):
        result = subprocess.run(args, cwd=directory, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
        write_new(out / (key + ".log"), result.stdout)
        logs[key] = dict(code=result.returncode, log=digest(result.stdout))
        require((result.returncode > 0 if fails else result.returncode == 0),
                "Unexpected exit. See " + key + ".log")
        return result.stdout

    invoke("configure", [cmake, "-S", "Sample", "-B", "build", "-DCMAKE_BUILD_TYPE=Release"])
    for stage, header in (("original", files["PulseShape.h"]), ("changed", bad),
                          ("restored", files["PulseShape.h"])):
        if stage != "original":
            safe_file(source, "PulseShape.h").write_bytes(header)
        snapshot = {**files, "PulseShape.h": header}
        check_copy(source, snapshot)
        invoke(stage + "-build", [cmake, "--build", build, "--config", "Release", "--clean-first"])
        changed = stage == "changed"
        result = invoke(stage, [ctest, "-C", "Release", "-V", "-R", "^Developer[.]CoursePulse[.]Shape$"],
                        fails=changed, directory=build)
        require((b"different sample" in result) == changed and (SUCCESS in result) != changed,
                "The expected sample comparison was not observed")
        check_copy(source, snapshot)
    require(verified_example(layout, pin, sample) == (metadata, files), "Original input changed")
    report = dict(phase="C++17", **metadata, layout=pin, files=len(files), logs=logs,
                  original=digest(files["PulseShape.h"]), changed=digest(bad), compilerPreinstalled=True,
                  restored=True, fullComponentBuild=False)
    write_new(out / "report.json", document(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--layout", required=True, type=Path, help="Original media layout.json")
    parser.add_argument("--approved", required=True, help="Independently approved SHA-256 of that index")
    parser.add_argument("--sample", required=True, type=Path, help="Installed program/Developer/PulseExample")
    parser.add_argument("--out", required=True, type=Path, help="New absolute work path outside the installation")
    opt = parser.parse_args()
    run(opt.layout, opt.approved, opt.sample, opt.out)
