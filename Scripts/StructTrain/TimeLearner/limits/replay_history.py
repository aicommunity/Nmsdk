"""Interventions on one recorded quartet, distinct from reassigning the stream labels."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.transfer_trial import setup, inputs, run, assemble, read_trace, check_graph, require, sha
from TimeLearner.limits.protocol import completions, assign, YES
from TimeLearner.limits.areas import table


def read(path):
    return json.loads(path.read_bytes())


def study(a):
    fit, model, root, cmd, template = setup(a)
    original = read(a.reference/'mixed.json')
    ref = a.reference/'mixed'
    end = a.end
    n = end+501
    seq = [t for t in original['kept'] if t < n]
    def truth(t, allow):
        return completions(fit['target'], t, fit['rule'], embedded=allow)
    record, = (r for r in truth(seq, True) if r['end'] == end and r['label'] == YES)
    quartet = tuple(record['quartet'])
    inserted = [t for t in seq if end-500 < t < end and t not in quartet]
    require(len(inserted)<=1 and (inserted or not a.both),'unexpected insertion count')
    extra = inserted[0] if inserted else None
    previous = max(t for t in seq if t < end-500)
    require(fit['binary'] == a.binary_sha and quartet[0] == end-500 and
            dict(record, quartet=list(quartet)) in read(ref/'embedded.json')['truth'], 'wrong assignment')
    def one(case):
        name, remove = case
        folder = root/name
        ticks = [t for t in seq if t not in remove]
        if cmd:
            assemble(a.source/'project/network', ticks, folder, template, stream_samples=n)
            check_graph(folder, model, fit['method'])
            run(cmd, folder, n/20000, 12000)
        graph = check_graph(folder, model, fit['method'])
        r, v = read_trace(folder, ticks, n)
        until = min(remove, default=n)
        with (folder/'Signals/trace.csv').open() as f, (ref/'Signals/trace.csv').open() as g:
            first = list(islice(f, until+1))
            require(len(first) == until+1 and first == list(islice(g, until+1)), 'prefix mismatch')
        events = r['events']
        local = [s for s in events if end <= s < n]
        row = dict(model=fit['model'], source=fit['name'], trial=name, end=end, quartet=quartet,
                   insertion=extra, predecessor=previous, omitted=remove, identical_ticks=until,
                   events=local, earlier=[s for s in events if end-500 <= s < end],
                   max_in_window=max(v[end:]), threshold=fit['threshold'],
                   trace=r['recording'], graph=graph, plan=sha(a.reference/'mixed.json'))
        for label, allow in [('whole',False), ('embedded',True)]:
            valid = [item['end'] for item in truth(ticks, allow) if item['label'] == YES]
            result = assign(valid, events)
            row[label] = 'absent' if end not in valid else 'miss' if end in result['missed'] else 'hit'
            row[label+'_extra'] = [s for s in result['extra'] if end <= s < n]
        return row
    cases = [('reference', [])]
    if inserted:
        cases.append(('insertion', [extra]))
    cases.append(('predecessor', [previous]))
    if a.both:
        cases.append(('both', [previous, extra]))
    with ThreadPoolExecutor(a.jobs) as pool:
        return list(pool.map(one, cases))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    inputs(parser)
    parser.add_argument('reference', type=Path)
    parser.add_argument('end', type=int)
    parser.add_argument('results', type=Path)
    parser.add_argument('--both', action='store_true')
    args = parser.parse_args()
    table(args.results, study(args))
