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
from math import fsum
from pathlib import Path
from typing import Iterable, Optional
import zlib

from .axone_development_response import _WIDTH
from .axone_mean_threshold import ReceiverProposal, _TOL, _response, propose
from .axone_mean_timing import Sample
from .axone_stem_fit import fit_second_onset, resolve_third_onset
from .axone_stem_transfer import Transfer, check_transfer, compensate_third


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


@dataclass(frozen=True)
class ShiftCheck:
    """A fixed-level development diagnostic. Carries no calibration status."""
    transfer: Transfer
    arrivals: tuple[int, ...]
    peak: float
    first_crossing: Optional[int]
    threshold: float
    margin: float

    @property
    def separates(self) -> bool:
        return self.margin > _TOL


def _validate_shift(plan: PacketDesign, threshold: float) -> None:
    if type(threshold) is not float or not 0. < threshold <= 1.:
        raise ValueError("invalid receiver threshold")
    receiver = plan.receiver
    peaks = plan.shifted_peaks
    if len(peaks) != 4 or not all(0. <= p < 1. for p in (receiver.early, *peaks)):
        raise ValueError("invalid individual peaks")


def check_joint_shift(plan: PacketDesign, *, threshold: float, archive_sha256: str) -> ShiftCheck:
    """Test one common displacement without changing the model or the level.

    Select the direction with less summed peak loss for the four individual
    shifts. Within four peak uncertainties prefer the later displacement.
    Predict the actual combined transfer, which need not be additive. The
    signed margin covers the target, its early maximum and all five shifts.
    A first crossing predicts no subsequent firing or recovery dynamics.
    """
    _validate_shift(plan, threshold)
    trial, receiver = plan.trial, plan.receiver
    peaks = plan.shifted_peaks
    loss = [fsum(receiver.peak - p for p in peaks[i::2]) for i in (0, 1)]
    step = -1 if loss[0] < loss[1] - 4. * _TOL else 1
    transfer = check_transfer(trial.center, (step, step), gain=trial.gain,
                              threshold=trial.turn_on, archive_sha256=archive_sha256)
    return _evaluate_shift(plan, threshold, transfer)


def check_compensation(plan: PacketDesign, *, threshold: float,
                       archive_sha256: str) -> Optional[ShiftCheck]:
    """Check at most one compensating input, leaving the design unchanged.

    None means that neither second-input shift displaced onset three.
    A result describes the actual response even if compensation is partial.
    The margin includes the original four shifts and this packet only.
    """
    _validate_shift(plan, threshold)
    trial = plan.trial
    transfer = compensate_third(trial.center, trial.transfers[:2], gain=trial.gain,
                                threshold=trial.turn_on, archive_sha256=archive_sha256)
    if transfer is None:
        return None
    return _evaluate_shift(plan, threshold, transfer)


def _evaluate_shift(plan: PacketDesign, threshold: float, transfer: Transfer) -> ShiftCheck:
    receiver, peaks = plan.receiver, plan.shifted_peaks
    if not transfer.onset_changes or not any(transfer.onset_changes):
        raise ValueError(f"unresolved joint shift: {transfer.status}")
    a = receiver.arrivals
    if tuple(k + 80 for k in transfer.original_edges[::2]) != a.onsets:
        raise ValueError("receiver and stem disagree")
    starts = tuple(k + 80 for k in transfer.shifted_edges[::2])
    signal = _response(starts, a.delays)
    peak = max(signal)
    first = next((k for k, v in enumerate(signal) if v >= threshold), None)
    if first is not None and (signal[first] - threshold <= _TOL
                              or max(signal[:first], default=0.) >= threshold - _TOL):
        raise ValueError("unresolved joint crossing")
    margin = min(receiver.peak - threshold,
                 threshold - max(receiver.early, *peaks, peak))
    if abs(margin) <= _TOL:
        raise ValueError("unresolved threshold margin")
    arrivals = tuple(k + delay - 40 for k, delay in zip(starts, a.delays))
    return ShiftCheck(transfer, arrivals, peak, first, threshold, margin)


def prepare(center: tuple[int, ...], *, gain: float, stem_threshold: float,
            archive_sha256: str, resolve_internal: bool = False) -> Trial:
    """Check all four input neighbours before spending a window.

    A coupled shift can still be resolved. An unchanged set of arrival
    times cannot, even if pulse durations differ. The opt-in mode can
    correct a third-onset collision once if the stem is still nominal.
    """
    if type(resolve_internal) is not bool:
        raise ValueError("resolve_internal requires a boolean")
    fit = fit_second_onset(center, gain=gain, threshold=stem_threshold,
                           archive_sha256=archive_sha256)

    def third_rows(stem):
        for direction in (-1, 1):
            row = check_transfer(center, (0, direction), gain=stem.gain,
                                 threshold=stem.threshold, archive_sha256=archive_sha256)
            if not row.onset_changes:
                raise ValueError(f"third onset {direction:+d}: {row.status}")
            yield direction, row

    transfers = [fit.earlier, fit.later]
    for direction, row in third_rows(fit):
        if not any(row.onset_changes):
            if not resolve_internal or fit.changed:
                raise ValueError(f"third onset {direction:+d}: {row.status}")
            fit = resolve_third_onset(fit, archive_sha256=archive_sha256)
            transfers = [fit.earlier, fit.later]
            for step, corrected in third_rows(fit):
                if corrected.onset_changes[2] != step:
                    raise ValueError("third onset lost after stem correction")
                transfers.append(corrected)
            break
        transfers.append(row)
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
