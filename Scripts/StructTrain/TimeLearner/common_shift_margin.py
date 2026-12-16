"""First-crossing diagnostic on a development panel, without changing calibration.

All peaks refer to the same subthreshold response model or silent recordings.
No inference about repeat discharges or test admission is made here.
"""
from dataclasses import dataclass
from math import isfinite

from .common_temporal_comparison import digest, near_target, packet, read_panel, require

_TOL = 4.e-10


@dataclass(frozen=True)
class ShiftMargin:
    lower: float
    upper: float
    shift_peak: float
    limiting: tuple
    midpoint: float
    midpoint_margin: float
    fixed_margin: float

    @property
    def midpoint_separates(self):
        return self.midpoint_margin > _TOL

    @property
    def fixed_separates(self):
        return self.fixed_margin > _TOL


def _packet(ticks):
    require(type(ticks) is tuple and len(ticks) == 4 and
            all(type(t) is int for t in ticks), "pulse times")
    row = packet(ticks)
    row.identities()
    return row


def _peak(x):
    require(type(x) is float and isfinite(x) and 0. <= x < 1., "silent peak")
    return x


def _peaks(rows, size, target):
    peaks = {}
    for ticks, value in rows:
        row = _packet(ticks)
        require(ticks[0] == target.ticks[0] and row != target and row not in peaks,
                "misaligned or repeated input")
        peaks[row] = _peak(value)
    require(len(peaks) == size, "missing or extra response")
    return peaks


def _shifts(center):
    return tuple(sorted(center[:i] + (center[i] + step,) + center[i+1:]
                        for i in (1, 2) for step in (-1, 1)))


def assess(center, *, early, late, fixed, panel, shifts):
    """Check a fixed threshold and the panel midpoint against single-tick shifts.

    Both collections contain (ticks, peak) pairs, where peak covers the whole
    negative window. Early excludes the last input tick, late includes it.
    Positive signed margins require a strict gap on both sides. A midpoint
    exists only if the original panel can be separated from the target.
    """
    goal = _packet(center)
    _peak(early)
    _peak(late)
    require(type(fixed) is float and 0. < fixed <= 1., "fixed threshold")
    negatives = _peaks(panel, 16, goal)
    require(sum(near_target(row, goal) for row in negatives) == 8, "negative strata")
    adjacent = _peaks(shifts, 4, goal)
    require({row.ticks for row in adjacent} == set(_shifts(center)), "single-tick shifts")
    for row in adjacent.keys() & negatives.keys():
        require(abs(adjacent[row] - negatives[row]) <= _TOL, "inconsistent overlap")

    lower = max(early, *negatives.values())
    require(late - lower > 2. * _TOL, "unresolved panel gap")
    midpoint = (late + lower) / 2.
    peak = max(adjacent.values())
    limiting = tuple(sorted(row.ticks for row, value in adjacent.items()
                            if peak - value <= _TOL))

    def margin(level):
        return min(late - level, level - max(lower, peak))

    return ShiftMargin(lower, late, peak, limiting, midpoint, margin(midpoint), margin(fixed))


@dataclass(frozen=True)
class DevelopmentPanel:
    """Freeze tick identities before reading any response.

    The original roster is in generation order: eight near, eight far.
    The two panels share twelve rows. Extra controls never set a level.
    This is a development comparison, independent of the test split.
    """
    center: tuple
    original: tuple
    controls: tuple = ()

    def __post_init__(self):
        goal = _packet(self.center)
        require(type(self.original) is tuple and len(self.original) == 16
                and type(self.controls) is tuple, "ordered development inputs")
        used = {self.center}
        for i, ticks in enumerate(self.original + self.shifts + self.controls):
            row = _packet(ticks)
            require(ticks[0] == self.center[0] and ticks not in used,
                    "misaligned or overlapping roles")
            used.add(ticks)
            if i < 16:
                require(near_target(row, goal) == (i < 8), "generation order")

    @property
    def shifts(self):
        return _shifts(self.center)

    @property
    def removed(self):
        return self.original[4:8]

    @property
    def modified(self):
        return self.original[:4] + self.shifts + self.original[8:]

    @property
    def fingerprint(self):
        return digest(["development-four-shifts-v1", self.center,
                       self.original, self.modified, self.controls])


@dataclass(frozen=True)
class DevelopmentResponse:
    """One peak per input in the union of both panels and all controls.

    Adapters bind the target, model and prior roster to verified data.
    Acquisition order is immaterial once the panel has been frozen.
    """
    method: str
    fingerprint: str
    center: tuple
    early: float
    late: float
    fixed: float
    peaks: tuple


@dataclass(frozen=True)
class PanelAssessment:
    level: ShiftMargin
    original_crossings: int
    shift_crossings: int
    removed_margin: float
    control_margins: tuple
    minimum_margin: float

    @property
    def separates(self):
        return self.minimum_margin > _TOL


@dataclass(frozen=True)
class PanelChange:
    original: PanelAssessment
    modified: PanelAssessment


def _change(plan, response):
    roster = plan.original + plan.shifts + plan.controls
    values = _peaks(response.peaks, len(roster), _packet(plan.center))
    peaks = {row.ticks: x for row, x in values.items()}
    require(peaks.keys() == set(roster), "development roster mismatch")

    def evaluate(group):
        level = assess(plan.center, early=response.early, late=response.late,
                       fixed=response.fixed, panel=[(t, peaks[t]) for t in group],
                       shifts=[(t, peaks[t]) for t in plan.shifts])
        h = level.midpoint
        require(all(abs(h-x) > _TOL for x in peaks.values()), "unresolved crossing")
        return PanelAssessment(
            level, sum(peaks[t] >= h for t in plan.original),
            sum(peaks[t] >= h for t in plan.shifts),
            h - max(peaks[t] for t in plan.removed),
            tuple(h - peaks[t] for t in plan.controls),
            min(response.late - h, h - max(response.early, *peaks.values())))

    return PanelChange(evaluate(plan.original), evaluate(plan.modified))


def assess_pair(plan: DevelopmentPanel, *, dendrite: DevelopmentResponse,
                axone: DevelopmentResponse) -> dict[str, PanelChange]:
    """Compare two models on identical inputs without refitting either."""
    pair = {"dendrite": dendrite, "axone": axone}
    for method, response in pair.items():
        require(response.method == method and response.fingerprint == plan.fingerprint
                and _packet(response.center).ticks == plan.center, "development binding")
    return {method: _change(plan, response) for method, response in pair.items()}


@dataclass(frozen=True)
class RecordedInterval:
    """One development estimate. Slot zero is the early target bound."""
    fingerprint: str
    graph: str
    recordings: tuple
    runs: tuple
    early: float
    lower: float
    upper: float
    limiting_slots: tuple
    midpoint: float
    crossing: int


def recorded_interval(plan: DevelopmentPanel, *, fingerprint, graph, traces):
    """Measure the modified panel in fresh, individually reset windows.

    Supply the previously committed fingerprint and native graph identity
    separately from the audited traces. Only this development protocol
    fixes the target at slot zero and requires one process per input.
    The crossing is a forecast on the silent trace, not an observed spike.
    """
    require(plan.fingerprint == fingerprint, "development fingerprint")
    panel = tuple(packet(ticks) for ticks in (plan.center,) + plan.modified)
    return _recorded(panel, fingerprint, graph, tuple(traces))


def _recorded(panel, fingerprint, graph, rows):
    reports = read_panel(panel, rows, graph, 1.)
    require(all(not r["spikes"] for r in reports), "active reference")
    ordered = sorted(rows, key=lambda row: row.slot)
    recordings = tuple(row.recording for row in ordered)
    runs = tuple(row.run for row in ordered)
    require(len(set(recordings)) == len(set(runs)) == len(panel),
            "reused development window")

    early = _peak(reports[0]["before"])
    upper = _peak(reports[0]["after"])
    bounds = [early] + [_peak(max(r["before"], r["after"])) for r in reports[1:]]
    lower = max(bounds)
    require(upper - lower > 2. * _TOL, "unresolved recorded gap")
    limiting = tuple(i for i, value in enumerate(bounds) if lower - value <= _TOL)
    midpoint = (lower + upper) / 2.
    crossing = next(t for t, value in enumerate(ordered[0].potential)
                    if value >= midpoint)
    return RecordedInterval(fingerprint, graph, recordings, runs, early, lower,
                            upper, limiting, midpoint, crossing)


@dataclass(frozen=True)
class CrossingRange:
    """Thresholds preserving the first crossing on a silent development trace.

    Both ranges are open on the left and closed on the right (v >= threshold).
    Radii are suprema, not guarantees at the endpoints. There is no estimate
    of what happens after a spike or on inputs outside the released roster.
    """
    separation: RecordedInterval
    lower: float
    upper: float
    preceding_peak_tick: int

    @property
    def relative_separation(self):
        x = self.separation
        return min(x.upper - x.midpoint, x.midpoint - x.lower) / x.midpoint

    @property
    def relative_timing(self):
        level = self.separation.midpoint
        return min(self.upper - level, level - self.lower) / level


def recorded_crossing(roster, *, fingerprint, graph, traces):
    """Use only the 17 released inputs, in their committed binary64 order.

    Slot zero is the target, followed by four nearby foils, the four
    one-tick shifts in lexicographic order, and eight distant foils.
    The input fingerprint covers the supplied roster, not the construction
    history or excluded packets of a DevelopmentPanel.
    """
    require(type(roster) is tuple and len(roster) == 17, "crossing roster")
    panel = tuple(_packet(t) for t in roster)
    require(len(set(panel)) == 17 and roster[5:9] == _shifts(roster[0]),
            "crossing shifts or duplicate")
    require(all(p.ticks[0] == roster[0][0] and near_target(p, panel[0]) == (i <= 8)
                for i, p in enumerate(panel)), "crossing strata")
    require(digest([p.identities()[0] for p in panel]) == fingerprint,
            "crossing fingerprint")
    rows = tuple(traces)
    interval = _recorded(panel, fingerprint, graph, rows)
    potential = next(r.potential for r in rows if r.slot == 0)
    k = interval.crossing
    previous = max(range(k), key=potential.__getitem__)
    # A threshold below the response at k may allow an earlier crossing.
    # Equality at k is allowed, so a valid midpoint can have zero timing radius.
    lower = max(interval.lower, potential[previous])
    upper = potential[k]
    require(lower < interval.midpoint <= upper <= interval.upper, "crossing interval")
    return CrossingRange(interval, lower, upper, previous)
