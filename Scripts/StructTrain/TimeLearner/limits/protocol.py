"""Label physical inputs separately from the simulator. Time is in 20 kHz ticks."""
from dataclasses import dataclass
from itertools import combinations

VERSION = 'packet25-fixed-v2'
HZ, WIDTH, MIN_ISI, SPAN = 20000, 20, 40, 500
ACCEPT, REJECT = 10, 30
MAX_LATENCY = 500
EXACT, TOLERANT = 'exact', 'tolerant'
YES, NO, UNGRADED = 'accept', 'reject', 'ungraded'


def validate_times(times, gap=MIN_ISI):
    times = tuple(times)
    if not times or any(type(t) is not int or t <= 0 for t in times):
        raise ValueError('positive integer ticks required')
    if any(b-a < gap for a, b in zip(times, times[1:])):
        raise ValueError('invalid inter-onset interval')
    return times


def fixed(times):
    t = validate_times(times)
    if len(t) != 4 or t[0] != 20 or t[-1] != 520:
        raise ValueError('expected (20, t2, t3, 520)')
    return t


def label_distance(d, rule):
    if type(d) is not int or d < 0:
        raise ValueError('invalid distance')
    if rule == EXACT:
        return YES if d == 0 else NO
    if rule == TOLERANT:
        return YES if d <= ACCEPT else NO if d >= REJECT else UNGRADED
    raise ValueError('unknown rule')


def classify(target, times, rule):
    t, x = fixed(target), fixed(times)
    d = max(abs(t[1]-x[1]), abs(t[2]-x[2]))
    return d, label_distance(d, rule)


@dataclass(frozen=True)
class Example:
    target_id: str
    ticks: tuple
    role: str
    origin: str
    distance: int
    label: str


def allocation(target_id, target, rule, rows, excluded=()):
    """Reader only. One row per (role, generator description, physical input)."""
    t = fixed(target)
    forbidden = {tuple(x-x0 for x in xs) for xs in excluded for x0 in [xs[0]]}
    if not target_id or tuple(x-t[0] for x in t) in forbidden:
        raise ValueError('missing or previously used target')
    result = []
    for role, origin, sample in rows:
        if role not in ('train', 'calibration', 'test') or not origin:
            raise ValueError('role or origin')
        sample = fixed(sample)
        key = tuple(x-sample[0] for x in sample)
        if key in forbidden or (sample == t and role != 'train'):
            raise ValueError('reused input or target outside training')
        forbidden.add(key)
        d, label = classify(t, sample, rule)
        if label == UNGRADED and role != 'test':
            raise ValueError('ungraded input used to fit model')
        result.append(Example(target_id, sample, role, origin, d, label))
    return tuple(result)


def score(label, end, spikes, *, latency=MAX_LATENCY):
    """First correct response is assigned once. Early, late and repeated events survive."""
    if label not in (YES, NO, UNGRADED) or type(end) is not int or end < 0:
        raise ValueError('response contract')
    spikes = _events(spikes)
    if type(latency) is not int or latency < 0:
        raise ValueError('latency')
    early = [t for t in spikes if t < end]
    valid = [t for t in spikes if end <= t <= end+latency]
    late = [t for t in spikes if t > end+latency]
    correct = None if label == UNGRADED else (not spikes if label == NO else
                                              len(valid) == len(spikes) == 1)
    return dict(correct=correct, early=early, in_window=valid, late=late,
                repeated=len(spikes)>1, missed=label == YES and not valid,
                false_response=label == NO and bool(spikes))


def _events(values):
    seq = tuple(values)
    if any(type(t) is not int or t < 0 for t in seq) or any(b <= a for a,b in zip(seq,seq[1:])):
        raise ValueError('unordered or invalid events')
    return seq


def completions(target, times, rule, *, embedded):
    """Find only quartets spanning 500 ticks. Collapse ties by minimum distance."""
    t = fixed(target)
    label_distance(0, rule)
    times = validate_times(times, WIDTH+1)
    positions = {t: i for i,t in enumerate(times)}
    found = []
    for i, first in enumerate(times):
        j = positions.get(first+SPAN)
        if j is None or j-i < 3 or (not embedded and j-i != 3):
            continue
        candidates = []
        for u,v in combinations(times[i+1:j], 2):
            if min(u-first, v-u, first+SPAN-v) < MIN_ISI:
                continue
            d, label = classify(t, (20, 20+u-first, 20+v-first, 520), rule)
            candidates.append((d, u, v, label))
        if candidates:
            d,u,v,label = min(candidates)
            found.append(dict(end=first+SPAN, label=label, distance=d,
                              quartet=(first,u,v,first+SPAN), alternatives=len(candidates)))
    return found


def assign(ends, spikes, latency=MAX_LATENCY):
    """Order-preserving maximum matching with minimum latency, earliest ends on ties.

    All admissible edges are retained. For equal window lengths, crossing two
    matched edges can always be uncrossed without changing total latency.
    """
    ends, spikes = _events(ends), _events(spikes)
    if type(latency) is not int or latency < 0:
        raise ValueError('latency')
    edges = [(e,s) for e in ends for s in spikes if 0 <= s-e <= latency]
    previous = [(0,0,())]*(len(spikes)+1)
    for end in ends:
        row = [(0,0,())]
        for j, spike in enumerate(spikes):
            options = [previous[j+1],row[-1]]
            if 0 <= spike-end <= latency:
                count, cost, pairs = previous[j]
                options.append((count-1, cost+spike-end, pairs+((end,spike),)))
            row.append(min(options))
        previous = row
    matched = previous[-1][2]
    assigned_ends = {e for e,_ in matched}
    assigned_spikes = {s for _,s in matched}
    return dict(pairs=matched, missed=[e for e in ends if e not in assigned_ends],
                extra=[s for s in spikes if s not in assigned_spikes], candidates=edges)
