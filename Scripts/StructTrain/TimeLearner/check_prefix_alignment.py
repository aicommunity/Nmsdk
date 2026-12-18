"""D319. Read already opened traces without changing learned parameters or the native output.
Run as python3 -m Scripts.StructTrain.TimeLearner.check_prefix_alignment from the directory of the six archives.
"""
import json
import math
from pathlib import Path
from .packet_project_reader import observation, read
from .packet_project_worker import sha


def assess(src, center, slot):
    manifest = read(src / 'manifest.json')
    x, y, radius = center
    rows = []
    for i in range(3):
        part = src / 'projects' / ('D-part'+str(i))
        for path, digest in manifest.items():
            if path.startswith('projects/'+part.name):
                assert sha(src/path) == digest
        batch, *_ = observation(part, part.with_suffix('.json'))
        rows.extend(batch)
    assert len(rows) == 33 and all(u.slot == i for i, u in enumerate(rows))
    results = {}
    for shift in (-1, 0, 1):
        # Record both channels on the same displaced time axis. Fixed taps
        # and a misregistered voltage-only trace have the same residual error.
        fixed, aligned = [], []
        for u in rows:
            origin = next(k for k in range(2, 60) if k-shift > 0 and u.source[k-shift] > 0
                          and u.source[k-shift-1] == 0)
            assert origin == 20+shift
            def distance(start):
                return math.hypot(u.potential[start+470-shift]-x,
                                  u.potential[start+490-shift]-y)
            fixed.append(distance(20))
            aligned.append(distance(origin))
        def score(d):
            return dict(target=d[slot] < radius,
                        false_matches=sum(v < radius for i,v in enumerate(d) if i != slot),
                        target_distance=d[slot],
                        nearest_negative=min(v for i,v in enumerate(d) if i != slot))
        results[str(shift)] = dict(fixed=score(fixed), aligned=score(aligned))
    a = results['0']['aligned']
    assert all(r['aligned'] == a for r in results.values())
    # Reverse triangle inequality, two independent bounded errors, fixed reference.
    allowance = min(radius-a['target_distance'],a['nearest_negative']-radius)/math.sqrt(2)
    return dict(manifest=sha(src/'manifest.json'), radius=radius, slot=slot,
                shifts=results, absolute_bound_per_sample=allowance)


def main():
    history = read(Path('Development11/prefix_archive.json'))
    assert sha(Path('Development11/prefix_archive.json')) == read(
        Path('Development11/manifest.json'))['prefix_archive.json']
    results = {}
    for name in ('C6','C7','C8S','C9R','C10','C11'):
        if name == 'C11':
            prefix = read(Path('C11/reader/D-model.json'))['prefix']
            center = [prefix[k] for k in ('v1','v2','radius')]
            slot = read(Path('C11/reader/D-result.json'))['prefix']['target_slot']
        else:
            center = history[name]['trace']['prefix'][:3]
            slot = history[name]['target']
        results[name] = assess(Path(name),center,slot)
    print(json.dumps(results,sort_keys=True,allow_nan=False,indent=2))


if __name__ == '__main__':
    main()
