"""Separate a shifted input, a preceding excitation and threshold crossing in C17R."""
import csv
import json
from pathlib import Path
from check_replay import read, require, ROW


def edges(rows, signal):
    return [i for i, row in enumerate(rows)
            if row[signal] > 0 and (i == 0 or rows[i-1][signal] <= 0)]


def series(method, mode):
    base = Path(mode+'-'+method)
    data = list(read(base/'project', base/'job.json', timing=mode))
    log, = (base/'project/raw').glob('*.raw.csv')
    with log.open() as f:
        rows = [{k: float(v) for k,v in row.items()} for row in csv.DictReader(f)]
    require(len(rows) == 6400 and len(data) == 4, 'observation length')
    windows = []
    for i, (info, samples) in enumerate(data):
        curve = rows[1600*i:1600*(i+1)]
        for t, row in enumerate(curve):
            require(row['index']==i and row['tick']==t and
                    ROW.unpack_from(samples,t*ROW.size)[1:] ==
                    tuple(row[k] for k in ('source','receiver','potential','threshold')), 'tap mismatch')
        require(edges(curve,'receiver')==info['events'] and edges(curve,'zone')==info['events'],
                'trigger zone / receiver')
        windows.append((info,samples,curve))
    return windows


def main():
    report = {}
    for method in ('A','D'):
        ref = Path('HW-C17R-'+method)
        normal = list(read(ref/'project',ref/'job.json'))
        obs, free, shift = [series(method,mode) for mode in ('observe','free','shift')]
        result = []
        for i, (info,data,curve) in enumerate(obs):
            require(data==normal[i][1], 'observer changed output')
            require(info['model']==free[i][0]['model']==shift[i][0]['model'], 'model')
            if i>=2:
                for t in range(1500):
                    for k,v in shift[i][2][t+100].items():
                        if k not in ('index','tick'):
                            require(abs(v-shift[i-2][2][t][k])<=1.e-12, f'shift {method} {k} {t}')
            require(shift[i][0]['events']==[t+100*(i//2) for t in obs[i%2][0]['events']], 'shift events')
            open_row, _, trajectory = free[i]
            require(not open_row['events'] and open_row['at']<1600, 'not a silent measurement')
            crossing = next((t for t,row in enumerate(trajectory) if row['potential']>=info['theta']), None)
            require(info['events']==([] if crossing is None else [crossing]), 'first crossing')
            for t in range((crossing if crossing is not None else 1599)+1):
                require(abs(trajectory[t]['potential']-curve[t]['potential'])<=1.e-12,'pre-spike trajectory')
            offset = 100*(i//2)
            fields = ('source','stem','a1','b1','a2','b2','a3','b3','a4','b4') if method=='A' else (
                'source','in1_1','in25_1','in113_1')
            row = dict(input=info['starts'], threshold=info['theta'], normal=info['events'],
                       shift_only=shift[i][0]['events'], silent_peak=open_row['peak'],
                       peak_relative=open_row['at']-offset,
                       crossing_relative=crossing-offset if crossing is not None else None,
                       signed_gap=open_row['peak']-info['theta'],
                       pre_input=trajectory[19+offset]['potential'],
                       at_crossing=trajectory[crossing]['potential'] if crossing else None,
                       prior_sample=trajectory[crossing-1]['potential'] if crossing else None,
                       edges={k:[t-offset for t in edges(curve,k)] for k in fields})
            result.append(row)
            print(method,i,row['peak_relative'],row['crossing_relative'],row['signed_gap'],
                  row['pre_input'],row['edges'].get('stem'))
        report[method] = result
    Path('timing.json').write_text(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()
