"""L09. Traceable applicability table. Do not mix the panel, map and flow denominators."""
from collections import defaultdict
from statistics import median
from TimeLearner.common_temporal_comparison import require


def radius(values):
    observed=[v for v in values if v is not None]
    return median(observed) if observed else None


def bounds(rows,isolated,transferred):
    out=defaultdict(list)
    attempts=rows['attempts']
    grids={g['source']:g for g in rows['grid']}
    traces={(x['source'],x['policy']):x for x in rows['streams']}
    for r in attempts:
        name=r['source']
        method=r['method']
        row=dict(source=name,method=method,version=r['version'],rule=r['rule'],isi_ticks=r['intervals'],
                 group=r['group'],state=r['state'],node_train=r['node'],
                 node_control=11 if name in transferred else r['node'],
                 train_seconds_cpu=r['cpu'],train_seconds_wall=r['wall'],windows=r.get('physical'),
                 proposals=r.get('proposals'),edits=r.get('edits'),threshold=r.get('threshold'),
                 training_low=r.get('low'),training_high=r.get('high'),model=r.get('model'),
                 evidence=f"n{r['node']}/{name}/project",solved=r['solved'])
        out['conditions'].append(row)
        if not r['controlled']:
            row.update(node_control=None)
            continue
        g=grids[name]
        require(g['hit']<=g['positive'] and g['false']<=g['negative'] and r['graph'],
                'invalid map or missing graph')
        row.update(n_pos=r['n_positive'],miss=r['miss'],positive_errors=r['pos_error'],repeat=r['repeat'],
                   delay_ms=r['repeat_delay'],n_neg=r['n_negative'],false=r['fp'],graph=r['graph'],
                   correct_map=g['strict'],map_pos=g['positive'],map_fail=g['response_failures'],
                   map_neg=g['negative'],map_false=g['false'],premature=g['premature'],
                   accept_ms=g['accept_ms'],reject_ms=g['reject_ms'],ppm=g['margin_ppm'],
                   optimal_ppm=g['best_margin_ppm'],calibration='overlap' if g['low']>=g['high'] else
                   'separated' if g['low']<r['threshold']<=g['high'] else 'outside')
        if not isolated:
            for policy in ('embedded','whole'):
                t=traces[name,policy]
                metrics={k:t[k] for k in ('actual','miss','extra','per_s','median_ms','seconds','ambiguous')}
                metrics['reference_met']=int(t['hit']>=.8*t['actual'] and t['per_s']<=.1)
                row.update({policy+'_'+k:v for k,v in metrics.items()})
    for arm in sorted({r['arm'] for r in attempts}):
        group=[r for r in attempts if r['arm']==arm]
        for kind in ('all','1','2','3','long'):
            cases=[r for r in group if kind=='all' or kind==r['group']]
            if not cases:
                continue
            valid=[r for r in cases if r['controlled']]
            g=[grids[r['source']] for r in valid]
            out['areas'].append(dict(arm=arm,group=kind,assigned=len(cases),tested=len(valid),
                   min_isi=min(r['shortest'] for r in cases),max_isi=max(r['shortest'] for r in cases),
                   solved=sum(r['solved'] for r in valid),strict=sum(q['strict'] for q in g),
                   panel_only=sum(r['solved'] and not q['strict'] for r,q in zip(valid,g)),
                   overlap=sum(q['best_margin_ppm']<=0 for q in g),
                   no_reject_radius=sum(q['reject_ms'] is None for q in g),
                   median_accept_ms=radius(q['accept_ms'] for q in g),
                   median_reject_ms=radius(q['reject_ms'] for q in g),
                   below_0_5=sum(q['margin_ppm']<5000 for q in g),below_1=sum(q['margin_ppm']<10000 for q in g)))
    expected={n for n in grids if n[:3] in ('L01','L02') and n[4]=='T'}
    for part in ('edge','history','variation','step'):
        require({r['source'] for r in rows[part]}==expected,'missing '+part)
    for n in sorted(expected):
        variation=[r for r in rows['variation'] if r['source']==n and r['trial'].startswith('draw')]
        require(len(variation)==16 and len({r['trial'] for r in variation})==8,'draws')
        changed={r['trial'] for r in variation if not r['correct']}
        step=[r for r in rows['step'] if r['source']==n and r['trial']=='step2' and not r['silent']]
        hist=[r for r in rows['history'] if r['source']==n and not r['silent']]
        edge=[r for r in rows['edge'] if r['source']==n]
        out['stress'].append(dict(source=n,draws=8,failed=len(changed),
             failed_40khz=' '.join(r['sample'] for r in step if not r['correct']),
             history_errors=' '.join(r['case'] for r in hist if r['missed'] or r['extra']),
             wrong_whole=' '.join(r['case'] for r in edge if r['correct_whole'] is False),
             wrong_embedded=' '.join(r['case'] for r in edge if r['correct_embedded'] is False)))
    return out
