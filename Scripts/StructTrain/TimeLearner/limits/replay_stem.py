"""Directly record the two limiting inputs of a rejected axonal fit; never admit it."""
import argparse
import gzip
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from tempfile import TemporaryDirectory
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.areas import table
from TimeLearner.limits.labelled_reader import HEADER, SAMPLE, N, verify, properties
from TimeLearner.limits.plain_trial import check_graph, signature, trace
from TimeLearner.limits.stem_probe import ROOT, assemble, instrument, read_signals, require, sha, write
from TimeLearner.limits.transfer_trial import run, runtime


def read(path):
    return json.loads(path.read_bytes())


def source(folder, success):
    fit = verify(folder)
    lock = read(folder.with_suffix('.frozen'))
    require(fit['method'] == 'A' and fit['rule'] == 'exact' and fit['success'] == success and
            lock['signal'] == fit['signal'] and lock['binary'] == fit['binary'] and
            lock['task'] == sha(folder/'job.json') and
            lock['parameters'] == sha(folder/'project/Parameters_00.xml') and
            lock['state'] == ('model' if success else 'gap'), 'not a frozen exact fit')
    props = properties(folder/'project')
    if success:
        network = folder/'project/network'
        require(lock['files'] == {n: sha(network/n) for n in
                                  ('Model_00.xml', 'Parameters_00.xml', 'connections.json')},
                'reference network changed')
        return fit, lock, json.loads(props['PacketModel'])
    evidence = json.loads(props['PacketEvidence'])
    require(not props['PacketModel'] and props['PacketError'] == 'packet_training_gap' and
            evidence['request']['threshold'] == .99, 'not a suppressed measurement')
    return fit, lock, evidence


def use_waveform(folder):
    """Diagnostic intervention. Change only the four receiver synapses."""
    original, edges = signature(folder/'Model_00.xml')
    changed = set()
    for name in ('Model_00.xml', 'Parameters_00.xml'):
        tree = ET.parse(folder/name)
        for k in range(1, 5):
            part = f'Dendrite{k}_1'
            root = tree.find('Model/Components/Neuron/Components/'+part+'/Components/ExcSynapse1/Parameters')
            flag = root.find('UsePulseSignal')
            require(flag.text == '1' and float(root.findtext('PulseAmplitude')) == 1 and
                    float(root.findtext('TypicalPulseDuration')) == .001, 'input mode')
            flag.text = '0'
            changed.add(f'Model.Neuron.{part}.ExcSynapse1.UsePulseSignal')
        tree.write(folder/name, encoding='utf-8')
    after, wires = signature(folder/'Model_00.xml')
    require(wires == edges and original.keys() == after.keys() and
            {k for k in original if original[k] != after[k]} == changed, 'non-mode edit')


def intervention(evidence, mode):
    q = dict(evidence['request'])
    if mode=='gain':
        q['gain'] = 2.
    elif mode=='threshold':
        q['turn_on'] = .02
    elif mode in ('third','both'):
        e = evidence['passes'][evidence['selected']]['observations']
        p = e[evidence['stability']['weakest']]['arrivals']
        n = e[evidence['stability']['limiter']]['arrivals']
        lengths = q['unit_links'].copy()
        for i in ([2] if mode=='third' else [1,2]):
            diff = (n[i][i]-n[3][-1])-(p[i][i]-p[3][-1])
            require(diff, 'no differential arrival')
            lengths[i] += 1 if diff>0 else -1
        require(all(a>b>0 for a,b in zip(lengths,lengths[1:])), 'invalid length')
        q['unit_links'] = lengths
    return q


def pair(folder, reference, output, exe, loader, waveform, full, mode=None):
    ref, binding, model = source(reference, True)
    fit, lock, evidence = source(folder, False)
    q = intervention(evidence, mode)
    require(ref['binary'] == fit['binary'] and q['synapse_ohms'] == [86e6]*4 and
            not q.get('receiver_scales'), 'incompatible reference or electrical settings')
    network = reference/'project/network'
    template = ROOT/'Bin/Configs/SpikeSamples/StructTrain/Packet25/C3-A'
    with TemporaryDirectory() as tmp:
        probe = Path(tmp)/'reference'
        assemble(network, ref['observations'][0]['ticks'], probe, template)
        require(check_graph(probe, model, 'A') == binding['graph'], 'template graph')
    if exe:
        output.mkdir()
    cmd = runtime(exe, fit['binary'], output/'runtime', loader)
    raw, = (folder/'project/raw').glob('*.raw.gz')
    data = gzip.decompress(raw.read_bytes()).split(b'\n', 1)[1]
    size = HEADER.size + N*SAMPLE.size
    signals = []
    summary = []
    cases = [(key, fit['measurement'][key]) for key in ('upper_row', 'lower_row')]
    if full:
        cases = [(f'row{i}', i) for i in range(len(fit['observations']))]
    for key, k in cases:
        row = fit['observations'][k]
        ticks = row['ticks']
        recorded = output/key
        with TemporaryDirectory() as tmp:
            initial = recorded if cmd else Path(tmp)/key
            assemble(network, ticks, initial, template)
            check_graph(initial, model, 'A')
            instrument(initial, q)
            if waveform:
                use_waveform(initial)
            required = dict(request=dict(q, receiver_scales=[1]*4), threshold=q['threshold'])
            graph = check_graph(initial, required, 'A')
            settings, links = signature(initial/'Model_00.xml')
            provenance = dict(template=binding['model'], source=lock['signal'],
                              ticks=ticks, request=q, graph=graph, connections=len(links),
                              model=sha(initial/'Model_00.xml'), parameters=sha(initial/'Parameters_00.xml'))
            if cmd:
                (recorded/'origin.json').rename(recorded/'template.json')
                write(recorded/'origin.json', provenance)
                run(cmd, recorded)
            require(read(recorded/'origin.json') == provenance and
                    check_graph(recorded, required, 'A') == graph, 'intervention or wiring changed')
        samples = data[k*size + HEADER.size:(k+1)*size]
        time, x, y, v, h = zip(*SAMPLE.iter_unpack(samples))
        require(len(time) == N and set(h) == {.99}, 'wrong reference')
        expected = SimpleNamespace(time=time, source=x, output=y, potential=v)
        if not waveform and not mode:
            require(not trace(recorded/'Signals/trace.csv', expected, N), 'unexpected discharge')
        result, contacts, voltage = read_signals(recorded, ticks, q)
        require(not result['events'], 'not a suppressed measurement')
        if row['role'] == 'train' and not mode:
            measured = [[start for start, width in path] for path in result['paths']]
            require(measured == evidence['passes'][evidence['selected']]['observations'][k]['arrivals'],
                    'arrival mismatch')
        signals.append((result['stem'], contacts, voltage))
        summary.append(dict(source=folder.name, row=k, label=row['label'], input=ticks,
                            stem=result['stem'], paths=result['paths'], peak=result['peak'], at=result['at'],
                            max_error=max(abs(a-b) for a,b in zip(voltage,v)),
                            recording=sha(recorded/'Signals/trace.csv'), graph=graph,
                            original=fit['signal'], binary=fit['binary']))
        if mode:
            summary[-1].update(action=mode, gain=q['gain'], turn_on=q['turn_on'],
                               lengths=q['unit_links'],fronts=len(result['stem']))
    if full:
        for record, (_, _, values) in zip(summary, signals):
            record.update(early=max(values[:520]), late=max(values[520:1021]), tail=max(values[1021:]),
                          role=fit['observations'][record['row']]['role'])
        return summary
    a, b = signals
    for result in summary:
        result.update(equal_stem=int(a[0] == b[0]), equal_contacts=int(a[1] == b[1]),
                      equal_samples=sum(x == y for x,y in zip(a[2], b[2])))
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('csv', type=Path)
    parser.add_argument('sources', type=Path, nargs='+')
    parser.add_argument('--waveform', action='store_true', help='use actual pulse widths, diagnostic only')
    parser.add_argument('--change', choices=['third','both','threshold','gain'])
    parser.add_argument('--full', action='store_true', help='record all labelled rows')
    parser.add_argument('--exe', type=Path)
    parser.add_argument('--loader', nargs=2)
    parser.add_argument('--jobs', type=int, default=1)
    args = parser.parse_args()
    if args.exe:
        args.out.mkdir()
    with ThreadPoolExecutor(args.jobs) as pool:
        groups = pool.map(lambda f: pair(f, args.reference, (args.out/f.name).resolve(),
                                         args.exe, args.loader, args.waveform, args.full, args.change), args.sources)
        table(args.csv, [row for rows in groups for row in rows])
