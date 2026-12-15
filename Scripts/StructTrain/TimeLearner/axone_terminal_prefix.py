"""Timing proposal available at the fourth onset on the fixed fourth path.

NNeuronAxoneTimeLearner::FinishPresentation checks the entire recorded
window before aligning terminal onsets. Here we ask when the same timing
arithmetic becomes possible on initially identical paths. No packet
integrity, classification or training certificate follows from a prefix.
"""
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class Prefix:
    trigger: int
    onsets: tuple[tuple[int, ...], ...]

    def correction(self) -> tuple[int, ...]:
        """Path i uses event i. All paths still convey the whole packet."""
        if (type(self.trigger) is not int or type(self.onsets) is not tuple
                or len(self.onsets) != 4):
            raise ValueError('four paths and a common clock required')
        for i, times in enumerate(self.onsets):
            if (type(times) is not tuple or not i < len(times) <= 4 or
                    any(type(t) is not int or not 0 < t <= self.trigger for t in times)
                    or any(y <= x for x, y in zip(times, times[1:]))):
                raise ValueError('missing or noncausal terminal onset')
        if self.onsets[-1][-1] != self.trigger:
            raise ValueError('fourth onset is not the trigger')
        return tuple(self.trigger - times[i] for i, times in enumerate(self.onsets))


def observe(samples: Iterable[tuple[int, tuple[int, ...]]]) -> Prefix:
    """Consume consecutive ticks starting from rest, stopping at the trigger."""
    edges = [[] for _ in range(4)]
    prev = (0, 0, 0, 0)
    for expected, (tick, levels) in enumerate(samples):
        if type(tick) is not int or tick != expected:
            raise ValueError('terminal sample grid')
        if (type(levels) is not tuple or len(levels) != 4 or
                any(type(x) is not int or x not in (0, 1) for x in levels)):
            raise ValueError('four binary terminal signals required')
        if tick == 0 and any(levels):
            raise ValueError('left-censored terminal')
        for path, (last, now) in enumerate(zip(prev, levels)):
            if now and not last:
                edges[path].append(tick)
                if len(edges[path]) > 4:
                    raise ValueError('extra terminal onset')
        if len(edges[-1]) == 4:
            prefix = Prefix(tick, tuple(map(tuple, edges)))
            prefix.correction()  # All four assigned events must already exist.
            return prefix
        prev = levels
    raise ValueError('no fourth onset on fixed path')


def initial_alignment(prefix: Prefix, delays: tuple[int, ...], maximum: int):
    """One bounded integer update and all 16 predicted onsets, without clipping.

    Requires four equivalent initial paths. Transport of all events by the
    same offset on each path is a hypothesis to check in the native model.
    """
    shifts = prefix.correction()
    if (type(maximum) is not int or type(delays) is not tuple or len(delays) != 4
            or any(type(d) is not int or not 1 <= d <= maximum for d in delays)
            or len(set(delays)) != 1 or len(set(prefix.onsets)) != 1):
        raise ValueError('identical initial timing and admissible delays required')
    candidate = tuple(d + shift for d, shift in zip(delays, shifts))
    if max(candidate) > maximum:
        raise ValueError('delay exceeds bound')
    forecast = tuple(tuple(t + shift for t in path)
                     for path, shift in zip(prefix.onsets, shifts))
    return candidate, forecast
