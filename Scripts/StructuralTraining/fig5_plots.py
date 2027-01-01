"""Compare both Watch tabs with one approved Fig5 measurement from the portal."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from example_plots import require, trace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ResearchPortal"))
from network_shared import TRACES, snapshot_digest, snapshot_layout


def compare(mode, report, rows):
    columns = [("PGenerator", 8)] if mode == "watch-fig5-input" else [("IaF", 5), ("CSNM", 2)]
    require(report["test"] == mode and len(report["evidence"]) == 4, "expected two openings")
    for number, item in enumerate(report["evidence"]):
        opening, batch = divmod(number, 2)
        count = (batch + 1) * 1600
        require(item["opening"] == opening and abs(item["time"] - count/8000) < 1e-12, "model time")
        graph, = item["graphs"]
        require(len(graph["series"]) == len(columns), "wrong number of curves")
        for (name, col), series in zip(columns, graph["series"]):
            samples = trace(graph, series, (name, "Output", 0), 8000, count, 0)
            for k, value in enumerate(samples):
                require(value == rows[k][col], f"{name}, opening {opening}, tick {k}: {value} vs {rows[k][col]}")
    return [name for name, _ in columns]


def check_download(run, binary, archive, reference, output):
    data = reference.read_bytes()
    fingerprint = sha256(data).hexdigest()
    require(fingerprint in TRACES.values() and len(data) == 3200*72, "unknown Fig5 measurement")
    ns = next(n for n, digest in TRACES.items() if digest == fingerprint)
    rows = list(struct.iter_unpack("<9d", data))
    with ZipFile(archive) as package:
        names, approved = snapshot_layout(package.namelist())
        require(len(package.infolist()) == len(names) and
                sum(item.file_size for item in package.infolist()) <= 512*1024, "unexpected ZIP contents")
        files = {name: package.read(name) for name in names}
    digest = snapshot_digest(files)
    require(digest == approved[ns], "model does not match trace")
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(segments=ns, trace=fingerprint, files=digest, driver=sha256(binary.read_bytes()).hexdigest(),
                  ticks=len(rows), curves={}, screenshots={})
    with TemporaryDirectory(prefix="nm-watch-") as work:
        for name, content in files.items():
            dest = Path(work) / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        os.environ["NMSDK_WATCH_EXAMPLE"] = str(Path(work).resolve())
        os.environ["NMSDK_WATCH_SHOTS"] = str(output)
        if os.name == "nt":
            os.environ.setdefault("QT_QPA_FONTDIR", str(Path(os.environ["SystemRoot"]) / "Fonts"))
        for mode in ("watch-fig5", "watch-fig5-input"):
            process = run(binary, [mode], timeout=150)
            require(process.returncode == 0, f"{mode} exited {process.returncode}")
            report = json.loads(process.stdout.splitlines()[-1])
            (output / (mode + ".json")).write_bytes(process.stdout.splitlines()[-1])
            result["curves"][mode] = compare(mode, report, rows)
            for opening in (0, 1):
                image = output / f"{mode}-{opening}.png"
                result["screenshots"][image.name] = sha256(image.read_bytes()).hexdigest()
    (output / "verified.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Fig5, {ns} segments, both tabs and both openings passed")
