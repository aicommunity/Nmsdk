"""Reconstruct the first open generalization experiments from archived projects.

Run on a server with the four worker directories, the frozen case declarations,
the selected maps, and the two grid/probe pairs in the working directory.
"""
import json
from pathlib import Path
import sys
import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.areas import table
from TimeLearner.limits.independent import read, require
from TimeLearner.limits.repeat_open import observe, verify, properties
from TimeLearner.limits.threshold_pair import probe
from TimeLearner.packet_project_reader import observation
from TimeLearner.common_temporal_comparison import physical_events


def history(folder):
    task = read(folder / 'job.json')
    traces, model, _, _ = observation(folder / 'project', folder / 'job.json')
    windows = task['inputs']['windows']
    require(len(traces) == len(windows) == 6 and
            [x+100 for x in windows[0]] == windows[4] == windows[2][1:], 'timing design')
    events = [physical_events(r, ticks, model['threshold']) for r, ticks in zip(traces, windows)]
    require(events[4] == [x+100 for x in events[0]] and
            all(abs(a-b) < 1e-12 for a,b in zip(traces[0].potential[:-100], traces[4].potential[100:])),
            'shift without history')
    return [dict(method=task['method'], case=i, ticks=t, events=e,
                 relative=[k-t[-1] for k in e]) for i,(t,e) in enumerate(zip(windows,events))]


def check_cases(root):
    cases = read(root / 'cases.json')
    grids = read(root / 'open_grid.json')
    records, checks, timing = [], [], []
    for node in [4,11,12,17]:
        directory = root / ('n' + str(node))
        for phase in ('replay','fresh','contact'):
            for report in sorted((directory / phase).glob('L*.repeat.json')):
                name = report.name.split('.')[0]
                spec, arm, original = cases[name]
                saved = read(report)
                path = report.parent / name
                current = observe(path, spec, arm, node, saved['binary'])
                differences = [k for k in ('state','windows','signal','model','graph','threshold')
                               if current.get(k) != original.get(k)]
                require(saved == dict(current, differences=differences), 'changed result ' + name)
                changed = phase == 'contact' and original['state'] == 'packet_first_contact_unavailable'
                require((changed and current['windows'] > 0) or not differences, 'regression ' + name)
                row = dict(node=node, phase=phase, case=name, state=current['state'], previous=original['state'],
                           windows=current['windows'], binary=current['binary'], cpu=current['cpu'],
                           wall=current['wall'], differences=','.join(differences))
                if current['windows']:
                    fit = verify(path)
                    evidence = json.loads(properties(path / 'project')['PacketEvidence'])
                    req = evidence['request']
                    low, high = (fit['measurement'][k] for k in ('low','high'))
                    row.update(low=low, high=high, gap=high-low, threshold=fit['threshold'],
                               weak=fit['weak'], limiter=fit['limiter'], inherited=evidence['stability'].get('inherited_tip'),
                               site=req.get('site'), length=req.get('length'), tip=req.get('tip'),
                               passes=len(evidence.get('passes',[])), signal=fit['signal'], model=fit['model'])
                records.append(row)
        for dest in sorted(directory.glob('threshold-L*')):
            name = dest.name.split('-')[1]
            probe(directory/'replay'/name, grids[name], dest, None, None)
            checks.extend(read(dest/'observations.json'))
        for folder in sorted(directory.glob('history-?')):
            timing.extend(history(folder))
    for phase, count in [('replay',19),('fresh',11),('contact',7)]:
        names = [r['case'] for r in records if r['phase'] == phase]
        require(len(names) == len(set(names)) == count, phase + ' coverage')
    require(len({x['name'] for x in checks}) == 10 and len(timing) == 12, 'incomplete controls')
    return records, checks, timing


def check_maps(root):
    result = []
    for node, name in [(17,'L05DT2'), (12,'L18DT2')]:
        source = root / ('n' + str(node)) / 'contact' / name
        folder = root / ('grid-' + name)
        dest = root / ('probe-' + name)
        for script, args in [('fixed_grid.py', [source, folder]), ('grid_probe.py',[source,folder,dest])]:
            subprocess.run([sys.executable,'-B',str(Path(__file__).with_name(script)),*args],check=True)
        s = read(folder/'summary.json')
        result.append(dict(name=name, threshold=s['threshold'], low=s['low'], high=s['high'],
                           margin=s['fixed_margin'], max_error=s['max_error'],
                           physical=len(list(dest.glob('*/result.json'))), **s['counts']))
    return result


if __name__ == '__main__':
    root, dest = map(Path, sys.argv[1:])
    records, checks, timing = check_cases(root)
    maps = check_maps(root)
    dest.mkdir()
    for name,rows in [('cases',records),('thresholds',checks),('timing',timing),('maps',maps)]:
        table(dest/(name+'.csv'), rows)
        print(name,len(rows))
