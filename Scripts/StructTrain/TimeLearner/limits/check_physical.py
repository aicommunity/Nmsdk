"""Compare every recorded double after converting v1/v2 replay to unlabelled v3."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.check_replay import read, digest, ROW, require
from TimeLearner.packet_project_reader import observation
from TimeLearner.common_temporal_comparison import physical_events as physical_events_from_row


def check(case, folder, reference):
    task = json.loads((folder/'job.json').read_bytes())
    rows, model, _, _ = observation(folder/'project', folder/'job.json')
    history = case.startswith('C17R-')
    indices = [0,1,2,3] if history else [0,1,6]
    originals = list(read(reference/'project', reference/'job.json'))
    require(len(rows) >= len(indices), 'missing controls')
    for i, trace in enumerate(rows):
        ticks = task['inputs']['windows'][i]
        events = physical_events_from_row(trace, ticks, model['threshold'])
        samples = b''.join(ROW.pack(t,x,y,v,trace.threshold) for t,x,y,v in zip(
            trace.time, trace.source, trace.output, trace.potential))
        canonical = None
        if i < len(indices):
            canonical = indices[i]
            meta, expected = originals[canonical]
            require(meta['model'] == digest(task['model'].encode()) and
                    meta['starts'] == ticks and events == meta['events'] and
                    expected == samples, f'{folder} window {i} differs from {reference} #{canonical}')
        yield dict(case=case, folder=folder.name, index=i, source=reference.name,
                   reference=canonical, ticks=ticks, events=events, signal_sha=digest(samples),
                   model=digest(task['model'].encode()), binary=task['binary'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('prefix')
    parser.add_argument('cases', nargs='+')
    args = parser.parse_args()
    for case in args.cases:
        ref = ('HW-' if case.startswith('C17R-') else 'W-')+case
        for row in check(case, Path(args.prefix+'-'+case), Path(ref)):
            print(json.dumps(row,sort_keys=True))


if __name__ == '__main__':
    main()
