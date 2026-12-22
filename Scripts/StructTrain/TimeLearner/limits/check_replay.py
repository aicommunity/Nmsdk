"""Independent primary-channel comparison of the predeclared C35/C31/C17R replays."""
import csv
import gzip
import json
import math
import struct
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree

SAMPLES = 30001
ROW = struct.Struct('>5d')
CASES = {
    # events in chronological order, including empty responses
    'C35-A': ('A-full-cold', ('C', 'D', 'W'), [[632]]*6 + [[], []]),
    'C35-D': ('C35/D-full-cold', ('C', 'D', 'W'), [[544]] + [[]]*7),
    'C31-S': ('D-displaced-cold', ('D', 'W'), [[544]]*3 + [[]]),
    'C31-D': ('C31/D-full-cold', ('D', 'W'), [[544], [], [], []]),
    'C17R-A': ('A-joint-history', ('HD', 'HW'), [[636], [], [], []]),
    'C17R-D': ('D-tip-history', ('HD', 'HW'), [[544], [], [642], [642]]),
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(value):
    return sha256(value).hexdigest()


def read(folder, task, *, diagnostic=False, timing=None):
    job = json.loads(task.read_bytes())
    model = json.loads(job['model'])
    history = job.get('phase') == 'history'
    meta = json.loads((folder/'usage.json').read_bytes())
    xml = (folder/'Parameters_00.xml').read_bytes()
    props = ElementTree.fromstring(xml).find('./Model/Components/Learner/Parameters')
    require(meta['code'] == 0 and not job['train'] and meta['task'] == digest(task.read_bytes())
            and meta['parameters'] == digest(xml) and meta['binary'] == job['binary']
            and meta['node'] == job['node'] and meta['initial'] == digest((folder/'initial.json').read_bytes()),
            f'job integrity {folder}')
    require(props.findtext('PacketPhase') == 'Done' and not props.findtext('PacketError')
            and props.findtext('IsNeedToTrain') == '0' and props.findtext('PacketModel') == job['model']
            and json.loads(props.findtext('PacketInputs')) == job['inputs'], f'state {folder}')
    answers = json.loads(props.findtext('PacketResponses'))
    require(len(answers) == len(job['inputs']) == int(props.findtext('PacketWindows'))
            and sum(map(len, answers)) == int(props.findtext('PacketSpikes')), 'event count')
    raw, = meta['raw']
    with gzip.open(folder/'raw'/(raw['name']+'.gz')) as r:
        content = r.read()
    require(len(content) == raw['bytes'] and digest(content) == raw['sha'], 'trace digest')
    header, data = content.split(b'\n', 1)
    info = json.loads(header)
    require(info['samples'] == SAMPLES and info['frequency'] == 20000
            and info['version'] == (2 if history else 1)
            and info['request'] == model['request'] and info.get('timing_probe') == timing
            and (not history or info['history_ticks'] == (0 if timing == 'shift' else 100)),
            'header')
    window = struct.Struct('>ii6d' if history else '>ii5d')
    size = window.size + SAMPLES*ROW.size
    require(len(data) == size*len(answers), 'trace size')
    for i, x in enumerate(job['inputs']):
        starts = [20]+[t+100 for t in x] if history and i >= 2 else x
        if history and timing == 'shift' and i >= 2:
            starts = starts[1:]
        stage, index, level, *isi = window.unpack_from(data, i*size)
        expected = [(b-a)/20000 for a, b in zip([0]+starts, starts)]
        if diagnostic:
            expected = expected[:4]  # 2026-12-22 raw header, verify the entire waveform below
        require((stage, index, level) == (3, i, .99 if timing == 'free' else model['threshold']) and
                isi == expected + [-1.]*(len(isi)-len(expected)), f'window {i} {folder}')
        samples = data[i*size+window.size:(i+1)*size]
        require(all(type(t) is int and 0 < t <= SAMPLES-20 for t in starts)
                and all(b-a>20 for a,b in zip(starts,starts[1:])), 'unresolvable edges')
        pulses = {t+k for t in starts for k in range(20)}
        events, voltage = [], []
        previous = 0
        for t, (clock, source, out, v, theta) in enumerate(ROW.iter_unpack(samples)):
            if not (abs(clock-t/20000) < 2e-12 and source == int(t in pulses)
                    and out in (0., 1.) and math.isfinite(v) and theta == level):
                raise ValueError(f'sample {t} {folder}')
            if out and not previous:
                events.append(t)
            voltage.append(v)
            previous = out
        require(events == answers[i], 'reported and recorded events')
        yield dict(starts=starts, events=events, theta=level, peak=max(voltage),
                   at=voltage.index(max(voltage)), before=voltage[starts[-1]-1],
                   model=digest(job['model'].encode()), sample_sha=digest(samples),
                   source_sha=meta['task'], raw_sha=raw['sha'], revision=info['revision'],
                   node=meta['node'], binary=meta['binary']), samples


def compare(left, right):
    a, x = left
    b, y = right
    require(all(a[key] == b[key] for key in ('model', 'starts', 'theta', 'events')), 'model/input/decision')
    if x == y:
        return 0.
    error = 0.
    for k, (p, q) in enumerate(zip(ROW.iter_unpack(x), ROW.iter_unpack(y))):
        require(p[:3] == q[:3] and p[4] == q[4], f'source/clock/output/threshold {k}')
        error = max(error, abs(p[3]-q[3]))
        require(error <= 1e-12, f'potential {k} {p[3]} {q[3]}')
    return error


def main():
    report = []
    for case, (source, versions, expected) in CASES.items():
        path = Path('archive')/source
        originals = list(read(path, path.with_suffix('.json')))
        if case == 'C31-S':
            other = path.with_name('D-displaced-part0')
            originals.append(list(read(other, other.with_suffix('.json')))[1])
        series = []
        for v in versions:
            base = Path(v+'-'+case)
            rows = list(read(base/'project', base/'job.json'))
            require(len(rows) == len(expected), 'panel size')
            require([r[0]['events'] for r in rows] == expected, f'{base} events')
            if not series:
                series = rows
            for i, row in enumerate(rows):
                match = next((ref for ref in originals if ref[0]['starts']==row[0]['starts']), None)
                record = dict(case=case, build=v, slot=i, **row[0],
                              max_delta=compare(row, series[i]),
                              identical=row[1] == series[i][1],
                              archive_delta=compare(row, match) if match else '',
                              archive_identical=(row[1] == match[1]) if match else '')
                report.append(record)
            require(all(any(r[0]['starts']==ref[0]['starts'] for r in rows) for ref in originals), 'references')
            print(base, [r[0]['events'] for r in rows])
    archived = [r for r in report if r['archive_delta'] != '']
    pairs = [r for r in report if r['build'] != CASES[r['case']][1][0]]
    print('windows',len(report),'pairs',len(pairs),'identical',sum(r['identical'] for r in pairs),
          'archive',len(archived),'identical',sum(r['archive_identical'] for r in archived))
    with Path('replay.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=report[0])
        writer.writeheader()
        writer.writerows(report)


if __name__ == '__main__':
    main()
