"""Diagnose threshold errors on open, frozen graphs in ordinary NeuroModeler projects."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.grid_probe import confirm, verify, properties, assemble, ROOT
from TimeLearner.limits.plain_trial import check_graph, signature
from TimeLearner.limits.transfer_trial import run, runtime
from TimeLearner.limits.independent import read, write, require, sha


def without_threshold(path):
    values, links = signature(path)
    del values['Model.Neuron.LTZone.Threshold']
    return values, links


def probe(source, summary, dest, executable, loader):
    fit = verify(source)
    model = json.loads(properties(source / 'project')['PacketModel'])
    require(fit['success'] and fit['model'] == summary['model']
            and fit['threshold'] == summary['threshold'], 'wrong graph or threshold')
    command = runtime(executable, fit['binary'], dest, loader)
    template = ROOT / 'Bin/Configs/SpikeSamples/StructTrain/Packet25' / ('C3-' + fit['method'])
    low, high = summary['low'], summary['high']
    middle = (low + high) / 2
    reference = source / 'project/network'
    evidence = []
    observed = set()
    for key in ('target', 'weakest_positive', 'strongest_negative'):
        row = summary['chosen'][key]
        ticks = tuple(row['ticks'])
        if ticks in observed:
            continue
        observed.add(ticks)
        for tag, theta in [('working', fit['threshold']), ('middle', middle), ('silent', .99)]:
            folder = dest / (key + '-' + tag)
            expected = dict(model, threshold=theta)
            if command:
                assemble(reference, row['ticks'], folder, template)
                if tag != 'working':
                    for filename in ('Model_00.xml', 'Parameters_00.xml'):
                        tree = ET.parse(folder / filename)
                        par = tree.find('Model/Components/Neuron/Components/LTZone/Parameters/Threshold')
                        par.text = format(theta, '.17g')
                        tree.write(folder / filename, encoding='utf-8')
                frozen = without_threshold(folder / 'Model_00.xml')
                before = check_graph(folder, expected, fit['method'])
                run(command, folder)
                require(before == check_graph(folder, expected, fit['method'])
                        and frozen == without_threshold(folder / 'Model_00.xml'), 'saved graph changed')
            graph = check_graph(folder, expected, fit['method'])
            if tag != 'working':
                require(without_threshold(folder / 'Model_00.xml') ==
                        without_threshold(dest / (key + '-working') / 'Model_00.xml'), 'non-threshold edit')
            first = ('early' if row['early'] >= theta else 'hit' if row['late'] >= theta
                     else 'late' if row['tail'] >= theta else 'silent')
            spikes, error = confirm(folder, dict(row, first=first), tag == 'silent')
            data = dict(name=source.name, case=key, ticks=row['ticks'], label=row['label'],
                        rule=fit['rule'], mode=tag, threshold=theta, low=low, high=high,
                        graph=graph, model=fit['model'], binary=fit['binary'], events=spikes,
                        error=error, recording=sha(folder / 'Signals/trace.csv'))
            if command:
                write(folder / 'result.json', data)
            require(data == read(folder / 'result.json'), 'trace changed')
            evidence.append(data)
            print(source.name, key, tag, spikes, flush=True)
    if command:
        write(dest / 'observations.json', evidence)
    require(evidence == read(dest / 'observations.json'), 'incomplete observations')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('grids', type=Path)
    parser.add_argument('sources', type=Path, nargs='+')
    parser.add_argument('--exe', type=Path)
    parser.add_argument('--loader', nargs=2)
    parser.add_argument('--jobs', type=int, default=1)
    args = parser.parse_args()
    require(len({s.name for s in args.sources}) == len(args.sources), 'duplicate source')
    grids = read(args.grids)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(lambda p: probe(p, grids[p.name], Path('threshold-' + p.name).resolve(),
                                      args.exe, args.loader), args.sources))
