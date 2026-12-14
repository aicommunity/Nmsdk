"""Two directly connected UNet neurons in each branch. No predictor or signal replay."""
import json
import sys
from pathlib import Path
import numpy as np
from linked_grid import (inertia, oscillation, out, read, table, root, anchors,
                         matlab, metrics, events, check, checksum, relay_events)

folder = out / 'Direct'
base = folder.relative_to(root).as_posix() + '/'


def prepare(d, b, hz):
    oscillation.prepare(d, b, hz)
    ini = d / 'project.ini'
    data = ini.read_bytes()
    mark = b'<MaxCalculationModelTime>'
    if b'FractionalModelTime' not in data:
        check(data.count(mark) == 1, d)
        ini.write_bytes(data.replace(mark, b'<FractionalModelTime>1</FractionalModelTime>' + mark))
    doc = inertia.read(d / 'Model_00.xml')
    # FractionalModelTime advances by 1/hz, without integer microsecond truncation.
    from native import setp
    setp(doc.find('Model/Components/PGenerator'), Delay=(round(.15*hz)-.1)/hz)
    links = doc.find('Model/Links')
    for row in list(links):
        src = row.find('Item')
        if src.get('Name') in ('GeneratorTrace', 'OutputPotential') or 'Synapse' in src.text:
            for dest in row.findall('Connector'):
                if dest.text == 'Recorder':
                    row.remove(dest)
            if not row.findall('Connector'):
                links.remove(row)
    links.set('Size', str(len(links)))
    oscillation.midpoint.store_pair(doc, d)


def traces(raw, b, hz):
    check(np.allclose(raw['clock'][:,0], (raw['tick'][:,0]+1)/hz, atol=1e-9, rtol=0), 'clock')
    pulse = raw['PGenerator.Output'][:, 0]
    check(np.array_equal(np.flatnonzero(pulse), np.arange(round(.15*hz), round(.151*hz))), 'pulse')
    for c in b['cases']:
        uid = c['id']
        for k, src in enumerate(c['sources']):
            values = pulse if src == 'PGenerator' else raw[src+'.Signal'][:, 0]
            if src.endswith('B'):
                values = np.r_[0., values[:-1]]
            check(np.array_equal(values, raw['Mux'+uid+'.OutputMatrixData'][:, k]), (uid, src))
        parts = [raw[f'N{uid}.Soma{j}.{sign}Channel.Output'][:, 0]
                 for j in range(1, c['Ns']+1) for sign in ('Exc', 'Inh')]
        zone = 'N'+uid+'.LTZone.'
        on, off = raw[zone+'SwitchOffset'].T
        level = raw[zone+'Output'][:, 0]
        check(np.array_equal((on >= 0).astype(int)-(off >= 0).astype(int), np.diff(level, prepend=0)), uid)
        v, spike, offset = raw[uid+'.Output'].T
        signal = raw[uid+'.Signal'][:, 0]
        check(np.array_equal(np.diff(signal, prepend=0) > 0, spike > 0), uid)
        yield uid, dict(body_au=sum(parts)/c['Ns'], ref_body_au=v, on_s=on, off_s=off,
                        ref_event=spike, ref_offset_s=offset, level=level, ref_level=signal, input=pulse)


def run(work, hz, pair):
    spec = json.loads((out/'Pairs.json').read_text())
    b = spec['batches'][0]
    b['cases'] = [x for x in b['cases'] if x['id'].startswith(pair)]
    check(len(b['cases']) == 2, pair)
    b['hz'] = [hz]
    b['group'] = pair
    dest = folder / f'{pair}-{hz}'
    dest.mkdir(parents=True, exist_ok=True)
    file = dest / 'Protocol.json'
    file.write_text(json.dumps(spec, indent=2)+'\n')
    inertia.run(work, file, dest, prepare, traces)


def report():
    result = []
    summary = []
    for r in anchors():
        if r['group'] != 'Pairs':
            continue
        c = r['case']
        pair = c[:-1]
        for dest in [out / 'Pairs', *sorted(folder.glob(pair+'-*'))]:
            name = 'Pairs' if dest.name == 'Pairs' else pair
            hz = 128000 if name == 'Pairs' else int(dest.name.split('-')[1])
            with np.load(dest/f'{name}-{c}-{hz}.npz') as raw:
                trials = [x for x in read((dest.relative_to(root)/'Repeat').as_posix()) if x['cell']==c]
                check([x['trial'] for x in trials] == ['1','2'] and
                      {x['numeric_sha256'] for x in trials} == {checksum(raw)}, (c,hz))
                data = dict(raw)
            check(np.array_equal(np.flatnonzero(data['input']), np.arange(round(.15*hz), round(.151*hz))), c)
            from linked_curves import validate_inputs
            validate_inputs(r,data,hz,False)
            grid = np.arange(hz+1)/hz
            data['end_s'] = grid[1:]
            p, a = relay_events(data,hz)
            for e in [7,9]:
                t, y = matlab(r,e,3)
                trains = [events(*matlab(r,e,1)),p,a]
                check(len(set(map(len,trains)))==1 and len(p)>1, (c,hz))
                signals = [(t,y/int(r['Ns'])),(grid,np.r_[0,data['body_au']]),(grid,np.r_[0,data['ref_body_au']])]
                gaps = []
                errors = []
                rates = [1/np.mean(np.diff(v)) for v in trains]
                spread = 100*(max(rates)/min(rates)-1)
                for k,i,j in [('MP',0,1),('MA',0,2),('PA',1,2)]:
                    gap = 1000*max(abs(trains[i]-trains[j]))
                    values = metrics(*signals[i],*signals[j])
                    result.append([c,hz,e,k,len(p),gap,rates[i],rates[j],*values])
                    gaps.append(gap)
                    errors.append(values[0])
                if name == 'Pairs':
                    ref, = [v for v in read('Results/LinkedCurves/Grid/Comparison')
                            if v['group']=='Pairs' and v['cell']==c and int(v['e'])==e]
                    check(np.allclose(errors, [float(ref[k]) for k in ('MP','MA','PA')],rtol=0,atol=1e-12),c)
                summary.append([c,hz,e,len(p),max(gaps),spread,*errors,max(errors),
                                max(gaps)<=.25 and spread<=1, max(errors)<=.0005])
    table(base+'Comparison','cell Hz e count event_ms spread_pct MP MA PA maximum_au pass_time pass_curve',summary)
    table(base+'Pairs','cell Hz e pair count event_ms left_Hz right_Hz maximum_au at_ms first_over_ms rms_right_grid_au peak_delta_au peak_left_ms peak_right_ms max_left_grid_au max_right_grid_au',result)
    for x in summary:
        if x[2]==7:print(x[0],x[1],x[3],*[float(v) for v in x[4:9]])

if __name__ == '__main__':
    if len(sys.argv)==1: report()
    else: run(Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
