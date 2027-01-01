"""Test the independent C++17 exercise in a verified copy, including a one-tick error."""
import argparse
from pathlib import Path
import shutil
import subprocess

from layout import (digest, document, exact_tree, load, measure, ordinary, require, safe_file,
                    sha, validate_names, write_new)

PREFIX = "Developer/PulseExample/"
SUCCESS = b"2720 signals of 97 samples, 14 invalid shapes, seven large ticks"


def example(layout, pin, sample):
    ordinary(layout)
    require(sha(pin) and measure(layout)[1] == pin, "Unexpected layout digest")
    index = load(layout)
    require(document(index) == layout.read_bytes() and index["schema"] == 1
            and index["version"].startswith("0.0.0."), "Expected a local test index")
    rows = {name[len(PREFIX):]: desc for name, desc in index["files"].items() if name.startswith(PREFIX)}
    validate_names(rows)
    require({"CMakeLists.txt", "PulseShape.h", "tests/Shape.cpp", "Factory.h", "Factory.cpp",
             "NCoursePulse.h", "DeveloperLibrary.h", "SourceVersion.json"} <= rows.keys(),
            "Developer source set incomplete")
    exact_tree(sample, rows)
    files = {}
    for name, row in rows.items():
        path = safe_file(sample, name)
        require(row["part"] == "developer" and not row["executable"] and path.stat().st_size == row["size"]
                and 0 < row["size"] <= 2**20, "Unexpected source entry")
        files[name] = path.read_bytes()
        require(digest(files[name]) == row["sha256"], "Unexpected source content")
    return index["version"], files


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
    version, files = example(layout, pin, sample)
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
    require(example(layout, pin, sample) == (version, files), "Original input changed")
    report = dict(phase="C++17", version=version, layout=pin, files=len(files), logs=logs,
                  original=digest(files["PulseShape.h"]), changed=digest(bad), compilerPreinstalled=True,
                  restored=True, fullComponentBuild=False)
    write_new(out / "report.json", document(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for arg in ("layout", "sample", "out"):
        parser.add_argument("--"+arg, required=True, type=Path)
    parser.add_argument("--approved", required=True)
    opt = parser.parse_args()
    run(opt.layout, opt.approved, opt.sample, opt.out)
