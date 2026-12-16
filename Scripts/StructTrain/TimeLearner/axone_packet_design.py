"""One silent-window design for the 20 kHz direct-stem development model.

Prepare the trial before recording. Use the same nominal arguments when
reviewing it. Only the mean and output of the receiver and the stimulus
are read from the trace. In particular, terminal recordings and responses
to other packets are not inputs to the design.
"""
import csv
from dataclasses import dataclass
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from typing import Iterable
import zlib

from .axone_development_response import _WIDTH
from .axone_mean_threshold import ReceiverProposal, _TOL, _response, propose
from .axone_mean_timing import Sample
from .axone_stem_fit import fit_second_onset
from .axone_stem_transfer import Transfer, check_transfer


@dataclass(frozen=True)
class Trial:
    center: tuple[int, ...]
    gain: float
    turn_on: float
    changed: bool
    transfers: tuple[Transfer, ...]

    def request(self) -> dict:
        """Return the native short-branch request, with no learned settings."""
        intervals = [(b - a) / 20000. for a, b in zip((0,) + self.center, self.center)]
        return dict(input=dict(isi_s=intervals, expected_source_ticks=list(self.center)),
                    center=list(self.center), threshold=1., gain=self.gain,
                    turn_on=self.turn_on, delays=[40] * 4, preflight=False, source="stem")


@dataclass(frozen=True)
class PacketDesign:
    trial: Trial
    receiver: ReceiverProposal
    shifted_peaks: tuple[float, ...]
    margin: float

    def reference_request(self) -> dict:
        """Capture the selected delays at unit threshold before calibration."""
        return dict(self.trial.request(), delays=list(self.receiver.arrivals.delays),
                    preflight=True)

    def development_request(self) -> dict:
        """Capture the local four-shift threshold for development checks only."""
        return dict(self.reference_request(), threshold=self.receiver.threshold)

    def check_reference(self, request: dict, captured: dict) -> None:
        """Bind the issued and restored requests to this silent trial.

        Run the native restore check separately to validate the physical
        delays and connections. No verification flag is supplied here.
        """
        _check_request(self.reference_request(), request)
        _check_request(request, captured)


def prepare(center: tuple[int, ...], *, gain: float, stem_threshold: float,
            archive_sha256: str) -> Trial:
    """Check all four input neighbours before spending a window.

    A coupled shift can still be resolved. An unchanged set of arrival
    times cannot, even if pulse durations differ. Stop at the first loss.
    """
    fit = fit_second_onset(center, gain=gain, threshold=stem_threshold,
                           archive_sha256=archive_sha256)
    transfers = [fit.earlier, fit.later]
    for direction in (-1, 1):
        transfer = check_transfer(center, (0, direction), gain=fit.gain,
                                  threshold=fit.threshold, archive_sha256=archive_sha256)
        if not transfer.onset_changes or not any(transfer.onset_changes):
            raise ValueError(f"third onset {direction:+d}: {transfer.status}")
        transfers.append(transfer)
    return Trial(center, fit.gain, fit.threshold, fit.changed, tuple(transfers))


def _check_request(expected, actual):
    # JSON encodes an integral double as either 1 or 1.0. A boolean,
    # including True in place of the silent threshold, is not a number.
    if isinstance(expected, dict):
        if type(actual) is not dict or actual.keys() != expected.keys():
            raise ValueError("unexpected recording fields")
        for key, value in expected.items():
            _check_request(value, actual[key])
    elif isinstance(expected, list):
        if type(actual) is not list or len(actual) != len(expected):
            raise ValueError("unexpected recording vector")
        for value, item in zip(expected, actual):
            _check_request(value, item)
    elif type(expected) is float:
        if type(actual) not in (int, float) or expected != actual:
            raise ValueError("unexpected recording parameter")
    elif type(expected) is not type(actual) or expected != actual:
        raise ValueError("unexpected recording setting")


def design(samples: Iterable[Sample], center: tuple[int, ...], *, request: dict,
           gain: float, stem_threshold: float, archive_sha256: str) -> PacketDesign:
    """Use one unmodified receiver proposal. Check the actual onset shifts.

    The caller of this lower-level function supplies authenticated sample
    and request data from the same run. Use from_window for a native run.
    The four changes are -1 and +1 on input two, then -1 and +1 on three.
    A refusal is final for this trial. No threshold repair is performed.
    """
    trial = prepare(center, gain=gain, stem_threshold=stem_threshold,
                    archive_sha256=archive_sha256)
    _check_request(trial.request(), request)
    receiver = propose(samples, initial=(40,) * 4, frequency=20000, threshold=1.)
    arrivals = receiver.arrivals
    if tuple(t + 80 for t in trial.transfers[0].original_edges[::2]) != arrivals.onsets:
        raise ValueError("receiver and stem disagree")
    margin = min(receiver.peak - receiver.threshold, receiver.threshold - receiver.early)
    peaks = []
    for transfer in trial.transfers:
        starts = tuple(a + b for a, b in zip(arrivals.onsets, transfer.onset_changes))
        peak = max(_response(starts, arrivals.delays))
        margin = min(margin, receiver.threshold - peak)
        if margin <= _TOL:
            raise ValueError(f"insufficient separation for {transfer.shifted}")
        peaks.append(peak)
    return PacketDesign(trial, receiver, tuple(peaks), margin)


def _unpack(raw, meta):
    if (meta["encoding"] != "qt-qcompress-frames-v1" or raw[:8] != b"AXQCF001"
            or meta["frame_raw_limit"] != 65536):
        raise ValueError("unsupported development trace")
    offset = 8
    for _ in range(meta["frame_count"]):
        size = int.from_bytes(raw[offset:offset + 4], "big")
        frame = raw[offset + 4:offset + 4 + size]
        offset += 4 + size
        expected = int.from_bytes(frame[:4], "big")
        if len(frame) != size or not 0 < expected <= 65536:
            raise ValueError("invalid trace frame")
        decoder = zlib.decompressobj()
        block = decoder.decompress(frame[4:], expected + 1)
        if len(block) != expected or not decoder.eof or decoder.unused_data:
            raise ValueError("incorrect trace frame length")
        yield block
    if offset != len(raw):
        raise ValueError("unexpected trailing data")


def _samples(data, center):
    reader = csv.DictReader(StringIO(data.decode("utf-8")))
    fields = reader.fieldnames or []
    if len(set(fields)) != len(fields) or not {"tick", "time", "source", "mean", "output"} <= set(fields):
        raise ValueError("invalid trace columns")
    for k, row in enumerate(reader):
        source = any(t <= k < t + _WIDTH for t in center)
        if (int(row["tick"]) != k or not abs(float(row["time"]) - k / 20000.) <= 2.e-12
                or float(row["source"]) != source or float(row["output"]) != 0.):
            raise ValueError(f"invalid or firing input window at tick {k}")
        yield Sample(k, float(row["mean"]), 0)


def from_window(window: Path, center: tuple[int, ...], *, study_sha256: str,
                gain: float, stem_threshold: float, archive_sha256: str) -> PacketDesign:
    """Load one completed native trial bound to an independently pinned study."""
    folder = window / "data" / "ShortBranch"

    def read(path, digest):
        data = path.read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError(f"invalid digest for {path.name}")
        return data

    study = json.loads(read(folder / "study.json", study_sha256))
    required = dict(archive=archive_sha256, kind="short_branch_development",
                    complete=True, windows=1, training_calls=0,
                    calibration_calls=0, independent_test=False)
    _check_request(required, {k: study.get(k) for k in required})
    request = json.loads(read(window / "native-inputs" / "short.json", study["spec"]))
    files = {item["path"]: item for item in study["artifacts"]}
    if len(files) != len(study["artifacts"]) or set(files) != {"request.json", "trace.csv.qcf"}:
        raise ValueError("unexpected trial artifacts")
    if files["request.json"]["encoding"] != "identity":
        raise ValueError("invalid request encoding")
    for name, meta in files.items():
        raw = read(folder / name, meta["stored_sha256"])
        data = raw if name == "request.json" else b"".join(_unpack(raw, meta))
        if (len(raw) != meta["stored_bytes"] or len(data) != meta["raw_bytes"]
                or sha256(data).hexdigest() != meta["raw_sha256"]):
            raise ValueError("incorrect recording size or digest")
        if name == "request.json":
            _check_request(request, json.loads(data))
        else:
            samples = _samples(data, center)
    return design(samples, center, request=request, gain=gain, stem_threshold=stem_threshold,
                  archive_sha256=archive_sha256)
