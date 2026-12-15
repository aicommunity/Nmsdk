"""Independent timing decision for native composite measurements and replays."""
import math
import re
import sys
from fractions import Fraction

from .native_evidence import count, number, require


def grid_rule(protocol, sync=None):
    revision = protocol["revision"]
    if "/sample-grid-" not in revision:
        return None
    prefix, _, suffix = revision.partition("/sample-grid-")
    match = re.fullmatch(r"v1/(0|[1-9][0-9]{0,9})/([1-9][0-9]{0,9})", suffix)
    require(prefix and match and protocol["schema_version"] in (4, 5), "invalid_grid_revision")
    p, q = map(int, match.groups())
    hz = count(protocol["stimulus_profile"]["frequency_hz"])
    require(0 < hz <= 10**9 and max(p, q) <= 10**9 and
            number(protocol["maximum_sample_gap"]) == 1 / hz, "invalid_sample_grid")
    tolerance = Fraction(p, q)
    if sync is not None:
        require(number(sync) == float(tolerance), "sample_grid_tolerance_mismatch")
    return hz, tolerance


def relative_plateau(protocol, peak, origin, times):
    if not grid_rule(protocol):
        return None
    first, last = count(peak["first_sample"]), count(peak["last_sample"])
    require(0 <= count(origin) <= first <= last < len(times) and
            times[first] == peak["time"] and times[last] == peak["plateau_end"],
            "invalid_grid_peak")
    period = protocol["maximum_sample_gap"]
    for previous, current in zip(times, times[1:]):
        rounding = 64 * sys.float_info.epsilon * max(1., abs(previous), abs(current))
        require(math.isfinite(current) and 0 < current - previous and rounding < period / 2 and
                abs((current - previous) - period) <= rounding, "nonuniform_sample_grid")
    return first - origin, last - origin


def record_plateau(protocol, record):
    if not grid_rule(protocol):
        return None
    raw = record["raw_trials"][0]
    spec = raw["actual_specification"]
    require(spec["stimulus_profile"]["frequency_hz"] == protocol["stimulus_profile"]["frequency_hz"]
            and spec["maximum_sample_gap"] == protocol["maximum_sample_gap"], "grid_clock_mismatch")
    m = record["measurement"]
    events = [e for e in raw["actual_stimuli"] if e["id"] == protocol["origin_stimulus_id"]]
    require(len(events) == 1 and events[0]["time"] == m["actual_origin_time"], "grid_origin_mismatch")
    origin = count(events[0]["frame_index"])
    peak = m["actual_peak"]
    first, last = count(peak["first_sample"]), count(peak["last_sample"])
    require(origin <= first <= last < count(spec["maximum_samples"]), "grid_peak_outside_trial")
    return first - origin, last - origin


def check_record_clock(protocol, record, first, peak, origin_index):
    if not grid_rule(protocol):
        return
    origin = first["event_frames"][origin_index]
    require(first["times"][origin] == record["measurement"]["actual_origin_time"],
            "grid_origin_not_at_callback")
    require(relative_plateau(protocol, peak, origin, first["times"]) == record_plateau(protocol, record),
            "sample_grid_record_disagrees_with_csv")


def compare_timing(rule, sync, measured, anchor, indices, reference, *, self_reference=False):
    if not rule:
        require(indices is None and reference is None, "unexpected_grid_indices")
        low = 0. if self_reference else number(measured["arrival"] - anchor["plateau_end"])
        high = 0. if self_reference else number(measured["plateau_end"] - anchor["arrival"])
        return low, high, max(abs(low), abs(high)) <= sync
    hz, tolerance = rule
    require(indices is not None and reference is not None and number(sync) == float(tolerance),
            "missing_sample_grid_or_tolerance")
    a, b = indices
    c, d = reference
    require(0 <= a <= b and 0 <= c <= d, "invalid_plateau")
    low, high = (0, 0) if self_reference else (a - d, b - c)
    within = Fraction(max(abs(low), abs(high)), hz) <= tolerance
    return low / hz, high / hz, within


def record_timing(protocol, sync, current, anchor, *, self_reference=False, values=None):
    x, y = values if values is not None else (current["measurement"], anchor["measurement"])
    return compare_timing(grid_rule(protocol, sync), sync, x, y,
                          record_plateau(protocol, current), record_plateau(protocol, anchor),
                          self_reference=self_reference)
