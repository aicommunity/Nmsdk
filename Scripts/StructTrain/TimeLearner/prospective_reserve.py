"""Report C27's registered comparison without guessing a free peak after reset."""
from pathlib import Path
import json
import sys
from .paired_reserve import distances
from .whole_cost import fields
from .packet_family_study import require, read, digest


def contrast(folder,methods):
    if not all(methods):
        return dict(pair=methods,status='no joint admission')
    records=[read(folder/m/'result.json') for m in methods]
    fits=[read(folder/m/'training.json') for m in methods]
    panel=[row['ticks'] for row in records[0]['classified']]
    require(len(panel)==33 and all(r['complete'] and r['cold_equal'] and
            r['admission']==digest(f['proof']) and [v['ticks'] for v in r['classified']]==panel
            for f,r in zip(fits,records)),'scope')
    if any(r['false_positives'] or len(r['target']['spikes'])!=1 or
           r['target']['spikes'][0]<520 for r in records):
        return dict(pair=methods,status='decision error',errors=[r['false_positives'] for r in records],
                    responses=[r['target']['spikes'] for r in records])
    d,a=[distances(folder,m,panel) for m in methods]
    delay=[r['target']['spikes'][0] for r in records]
    return dict(pair=methods,status='scored',D=d,A=a,spikes=delay,
                dendrite_earlier=delay[0]<delay[1],target_larger=a['target']>d['target'],
                negative_larger=a['negative']>d['negative'])


def check(folder):
    fits={m:read(folder/m/'training.json') for m in read(folder/'experiment.json')['methods']}
    def available(m):
        return m in fits and not fits[m]['error']
    def structural(m,alt):
        if available(m):return m
        if fits[m]['error']!='packet_training_gap' or not available(alt):return None
        fit=json.loads(fits[alt]['model'])
        if alt=='D-first' and fit['selected_baseline']!=9:return None
        require(fields(alt,fit)['non_nominal']==0,'parameters changed')
        return alt
    full=[m if available(m) else None for m in ('D-full','A-full')]
    physical=[structural('D-S','D-first'),structural('A-S','A-coupled')]
    return dict(full=contrast(folder,full),structural=contrast(folder,physical),
                failures={m:v['error'] for m,v in fits.items() if v['error']})


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1])),allow_nan=False,sort_keys=True,indent=2))
