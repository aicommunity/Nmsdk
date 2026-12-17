"""Run one 20 kHz development cycle, with native save and readback."""
import argparse
import csv
import io
import zlib
import math
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from pathlib import Path
import shutil
import subprocess
import time

from . import worker_usage
from . import development_cycle as cycle
from . import common_dendritic_window as window
from . import common_temporal_comparison as common


def read(path):
    return json.loads(path.read_bytes())


def pin(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def put(path, data):
    with path.open("x", encoding="utf-8", newline="") as out:
        json.dump(data, out, ensure_ascii=False, allow_nan=False)


class Native:
    def __init__(self, args):
        self.args = args
        self.end = time.monotonic() + args.seconds

    def execute(self, directory, binary, options, **env):
        cmd = [str(binary), *map(str, options)]
        if self.args.library_path:
            lib = self.args.library_path.resolve()
            cmd = [str(binary.parent/"ld-linux-x86-64.so.2"), "--library-path", str(lib), *cmd]
        remaining = self.end - time.monotonic()
        require(remaining > 0, "time budget exhausted")
        put(directory/"command.json", dict(command=cmd, env=env, exe=pin(binary),
                                           start=time.time(), timeout=remaining))
        clean = {k: v for k, v in os.environ.items()
                 if not k.startswith(("TIMELEARNER_", "NMSDK_BRANCH_REGION_"))}
        with (directory/"native.log").open("xb") as log:
            options = dict(cwd=binary.parent, timeout=remaining,
                           env={**clean, "QT_QPA_PLATFORM": "offscreen", **env},
                           stdout=log, stderr=subprocess.STDOUT)
            if getattr(self.args, "measure_linux", False):
                put(directory/"usage.json", worker_usage.measured(cmd, **options))
            else:
                subprocess.run(cmd, check=True, **options)

    def console(self, directory, action, job):
        binary = self.args.console
        directory.mkdir()
        put(directory/"job.json", job)
        self.execute(directory, binary, ["--app-ini", binary.with_suffix(".ini"),
                     "--timelearner-"+action, directory/"job.json",
                     "--timelearner-output", directory/"native"])
        return directory/"native"

    def branch(self, directory, job, request, present):
        output = directory/"data"
        directory.mkdir()
        put(directory/"job.json", job)
        proposal = directory/"request.json"
        put(proposal, request)
        self.execute(directory, self.args.runner,
                     ["--gtest_filter=NativePhysicalSnapshot.BranchDistalRegionAtTwentyKHz"],
                     NMSDK_BRANCH_REGION_PAIR=("single-extended-reference" if "tip" in request
                                                else "single-shared-reference" if "middle_contacts" in request
                                                else "shared-reference"),
                     NMSDK_BRANCH_REGION_JOB=str(directory/"job.json"),
                     NMSDK_BRANCH_REGION_PROPOSAL=proposal.read_text(),
                     NMSDK_BRANCH_REGION_SHA256=pin(proposal),
                     NMSDK_BRANCH_REGION_OUTPUT=str(output),
                     NMSDK_BRANCH_REGION_PRESENT=str(int(present)),
                     NMSDK_BRANCH_REGION_INITIAL_SHA256=job["sha256"])
        graph = read(output/"initial.json")
        require(graph["valid"] and graph["sha256"] == window.digest(graph["model"])
                == read(output/"ready.json")["revision"], "initial graph")
        return output

    def stem(self, directory, request, model=None, packet=None):
        inputs = directory/"native-inputs"
        inputs.mkdir(parents=True)
        (directory/"data").mkdir()
        extra = {}
        if model is None:
            doc = inputs/"short.json"
            put(doc, request)
            shutil.copyfile(self.args.arbor, inputs/"arbor.json")
        else:
            doc = inputs/"model.json"
            shutil.copyfile(model, doc)
            put(inputs/"stimulus.json", packet)
            extra["TIMELEARNER_STEM_PACKET_SHA256"] = pin(inputs/"stimulus.json")
        self.execute(directory, self.args.runner,
                     ["--gtest_filter=AxoneP8ScientificTrainCal.MeasuresShortDevelopmentBranches"],
                     TIMELEARNER_STEM_MODEL="capture" if model is None else "measure_packet",
                     TIMELEARNER_SHORT_DEVELOPMENT_SHA256=pin(doc),
                     TIMELEARNER_EXECUTION_OUTPUT=str(directory/"data"), **extra)
        out = directory/"data/ShortBranch"
        study = read(out/"study.json")
        require(study["complete"] and study["spec"] == pin(doc)
                and study["windows"] == int(model is not None)
                and not study["independent_test"], "stem execution")
        if model is None:
            require(read(out/"model.json")["request"] == request, "capture")
            return out/"model.json"
        require(pin(out/"model.json") == pin(model)
                and study["identity_sha256"] == read(model)["identity"]["sha256"]
                and study["stimulus_sha256"] == extra["TIMELEARNER_STEM_PACKET_SHA256"],
                "stem readback")
        return out


def export_job(model, level):
    job = dict(kind="timelearner_native_physical_threshold_candidate_job",
               schema_version=1, implementation_id=model["implementation_id"],
               source_model_data=model, threshold=level)
    job["sha256"] = window.digest(job)
    return job


def native_fit(args, native, method):
    """Only four onset ticks and the method cross the training boundary."""
    folder = args.output/"fit"
    folder.mkdir()
    option = ",".join([method, *map(str, args.ticks)])
    native.execute(folder, args.console, ["--timelearner-short", option])
    lines = (folder/"native.log").read_bytes().splitlines()
    results = [json.loads(line) for line in lines if line.startswith(b"{")]
    require(len(results) == 1, "native fit output")
    result, = results
    request = result["request"]
    require(request["ticks" if method == "branch" else "center"] == list(args.ticks)
            and 0 < request["threshold"] < 1, "native fit target or threshold")
    put(folder/"fit.json", result)
    return request


def build_branch(args, native, target):
    fit = cycle.choice.fit
    recipe = read(args.recipe)
    initial = fit.initial_job(recipe, target, args.name)
    path = native.console(args.output/"initial", "preflight", initial)
    fit.audit_execution("preflight", path, initial)
    if getattr(args, "native_fit", False):
        request = native_fit(args, native, "branch")
    else:
        with ProcessPoolExecutor(args.workers) as pool:
            request = cycle.dendritic(args.ticks, recipe, args.name, path, pool.map)
    check = native.branch(args.output/"preflight", initial, request, False)
    real = native.branch(args.output/"run", initial, request, True)
    source = read(real/"recognition.json")
    require(pin(check/"initial.json") == pin(real/"initial.json")
            and read(real/"complete.json")["recognition_revision"] == source["model_revision"],
            "recognition graph")
    path = native.console(args.output/"export", "physical-model-export",
                          export_job(source, request["threshold"]))
    model = path/"model.json"
    frozen = window.audit_physical_model_data(read(model), frozen=True)
    require(frozen["effective_threshold"] == request["threshold"], "threshold")
    return request, model


def stem_spikes(out, ticks):
    item, = (x for x in read(out/"study.json")["artifacts"] if x["path"] == "trace.csv.qcf")
    path = out/item["path"]
    require(pin(path) == item["stored_sha256"], "stored trace")
    with path.open("rb") as stream:
        require(stream.read(8) == b"AXQCF001", "trace header")
        data = b"".join(zlib.decompress(stream.read(int.from_bytes(
            stream.read(4), "big"))[4:]) for _ in range(item["frame_count"]))
        require(not stream.read() and hashlib.sha256(data).hexdigest() == item["raw_sha256"],
                "trace checksum")
    rows = list(csv.DictReader(io.StringIO(data.decode())))
    require(len(rows) == 30001 and all(int(r["tick"]) == i
            and abs(float(r["time"])-i/20000.) < 2e-12
            and all(math.isfinite(float(x)) for x in r.values())
            for i, r in enumerate(rows)), "sampling")

    def edges(name):
        values = [float(r[name]) for r in rows]
        require(values[0] == values[-1] == 0 and set(values) <= {0., 1.}, name)
        return [i for i in range(1, len(rows)) if values[i] != values[i-1]]

    require(edges("source") == list(cycle.tr._source(ticks))
            and edges("output") == edges("lt_output"), "input or output")
    return edges("output")[::2]


def run(args):
    packets = cycle.panel(args.ticks)
    target = cycle.stimulus(packets[0])
    args.output.mkdir()
    native = Native(args)
    branch = args.method == "branch"
    if branch:
        request, model = build_branch(args, native, target)
    else:
        request = (native_fit(args, native, "stem") if args.native_fit else
                   cycle.axonal(args.ticks, args.gain, args.turn_on))
        model = native.stem(args.output/"capture", request)
    release = pin(model)
    put(args.output/"release.json", dict(request=request, packets=packets,
                                        sha256=release, scope="development"))

    def trial(i):
        key = "case%d" % i
        where = args.output/key
        packet = packets[i]
        given = cycle.stimulus(packet)
        require(pin(model) == release, "model changed")
        if branch:
            frozen = read(model)
            run_id = worker_usage.run_id(args.name)
            job, level = window._audited_job(frozen, target, given, run_id, key)
            out = native.console(where, "physical-model-evaluate", job)
            trace = window.audit_window(out, frozen, target, given, run_id, key, 0)
            spikes = common.measure(trace, common.packet(packet),
                                    frozen["model_revision"], level)["spikes"]
        else:
            spikes = stem_spikes(native.stem(where, request, model, given), packet)
        ok = (len(spikes) == 1 and spikes[0] >= packet[-1]) if i == 0 else not spikes
        return dict(ticks=packet, spikes=spikes, accepted=ok)

    with ThreadPoolExecutor(args.workers) as pool:
        results = list(pool.map(trial, range(len(packets))))
    require(pin(model) == release, "model changed")
    put(args.output/"results.json", dict(trials=results, sha256=release))
    require(all(x["accepted"] for x in results), "development separation failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticks", nargs=4, type=int, required=True)
    parser.add_argument("--runner", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--library-path", type=Path, help="SDK libraries, with loader beside binary")
    parser.add_argument("--workers", type=int, choices=range(1, 8), default=1)
    parser.add_argument("--seconds", type=int, default=1200)
    parser.add_argument("--measure-linux", action="store_true", help="record per-child CPU and peak RSS")
    parser.add_argument("--native-fit", action="store_true", help="train in NeuroModelerConsole")
    sub = parser.add_subparsers(dest="method", required=True)
    branch = sub.add_parser("branch")
    branch.add_argument("--console", type=Path, required=True)
    branch.add_argument("--recipe", type=Path, required=True)
    branch.add_argument("--name", default="development/shared-cycle")
    stem = sub.add_parser("stem")
    stem.add_argument("--arbor", type=Path, required=True)
    stem.add_argument("--console", type=Path)
    stem.add_argument("--gain", type=float)
    stem.add_argument("--turn-on", type=float)
    args = parser.parse_args()
    args.runner = args.runner.resolve()
    args.output = args.output.resolve()
    if args.method == "stem":
        if args.native_fit:
            require(args.console and args.gain is None and args.turn_on is None,
                    "native stem requires console and no external parameters")
            args.console = args.console.resolve()
        else:
            require(args.gain is not None and args.turn_on is not None, "stem parameters")
    else:
        args.console = args.console.resolve()
        require(args.name.startswith("development/"), "development only")
    run(args)


if __name__ == "__main__":
    main()
