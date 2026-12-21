"""Summary of first attempts in the 25 ms protocol. Run after the C35 audit."""
import csv
import json
from pathlib import Path
import sys

from . import first_attempts, whole_cost, paired_cohort, policy_observations
from .compare_c16 import windows, ROW, COUNT
from .packet_family_study import read, require, sha


def controls(root):
    """Native voltage traces, separate from the equation-based stem calculation."""
    results = {}
    for case in ('C32','C35'):
        task = root / case
        for m in ['A-S','A-RC']:
            info = read(task/m/'training.json')
            require(info['windows']==2 and info['error']=='packet_training_gap', 'unexpected rejection')
            positive, other = windows(task/m/(m+'-train'))
            diffs = [sum(x!=y for x,y in zip(a,b,strict=True))
                     for a,b in zip(zip(*ROW.iter_unpack(positive)),zip(*ROW.iter_unpack(other)),strict=True)]
            require(diffs[1]>0 and diffs[3]==0 and info['pair']['gap']==0., 'trace mismatch')
            p = read(task/'prediction.json')['A-policy']
            cause = list(map(int,p['collision'].split()))
            starts, neg = cause[1:5],cause[5:]
            require(neg==info['pair']['control'] and starts==info['evidence']['first_edges'][0],
                    'different controls or model')
            results[case+'-'+m] = dict(samples=COUNT,differences=diffs,control=neg,
                target=info['evidence']['request']['center'], nominal_starts=starts)
    return results


def additional(base):
    """These inputs were selected to diagnose false positives. Do not pool them."""
    rows = []
    for case,src,variant in [('C29','D418','D-translate'),('C31','D428','D-displaced')]:
        root = base/src
        require(sha(root/'summary.json')==read(root/'manifest.json')['summary.json'], 'diagnostic hash')
        old = read(base/case/'D-RC/result.json')
        main = {tuple(x['ticks']) for x in old['classified']}
        for group,methods in read(root/'summary.json').items():
            ticks = methods['D-RC']['ticks']
            require(all(v['ticks']==ticks for v in methods.values()) and tuple(ticks) not in main,
                    'guard overlaps test')
            require(methods['D-RC']['graph']==old['graph'], 'changed D-RC')
            rows.append(dict(case=case,archive=src,condition=group,ticks=ticks,
                         spikes={m:methods[m]['spikes'] for m in ['D-RC','D-full',variant,'A-coupled']}))
    return rows


def stem_contribution(base, dest):
    """One omission per changed stem setting, training only, no search or replacement."""
    import subprocess
    from .common_temporal_allocation import training_controls

    cases = {}
    for case in ('C32','C35'):
        task = base / case
        saved = json.loads(read(task/'A-policy/training.json')['model'])
        source = saved['request']
        origin = read(task/'A-S/training.json')['evidence']['request']
        require(source['unit_links']==origin['unit_links'], 'changed paths')
        target = tuple(source['center'])
        rows = [target]+[x.ticks for x in training_controls(target)]
        require(len(rows)==8 and list(rows[2])==saved['collision_input'],'training inputs')
        variants = {'trained':source,'initial':origin}
        for k in ('gain','turn_on'):
            if source[k]!=origin[k]:
                variants['restore_'+k]=dict(source,**{k:origin[k]})
        results = {}
        for label,params in variants.items():
            settings = [*source['unit_links'],params['gain'],params['turn_on'],saved['threshold']]
            raw = ''.join(' '.join(map(str,row))+'\n' for row in [settings,*rows])
            s = subprocess.check_output([dest/'replay_c18_axon'],input=raw,text=True,timeout=60)
            v = [line.split() for line in s.splitlines()]
            require(len(v)==8 and all(len(x)==10 for x in v),'missing fronts')
            peaks = [float(x[1]) for x in v]
            rises = [list(map(int,x[2:6])) for x in v]
            falls = [list(map(int,x[6:])) for x in v]
            limiter = max(range(1,8),key=peaks.__getitem__)
            gap = peaks[0]-peaks[limiter]
            results[label] = dict(ticks=rows,settings=settings,peaks=peaks,rises=rises,falls=falls,
                       first=[int(x[0]) for x in v],limiter=limiter,gap=gap,
                       matches=[k for k in range(1,8) if rises[k]==rises[0]])
        require(2 in results['initial']['matches'] and not results['trained']['matches']
                and results['trained']['gap']>0, 'stem evidence')
        cases[case] = results
    return cases


def summary(base, dest):
    attempts = first_attempts.report(base,dest,'C35')
    costs = whole_cost.series(base,dest,'C35')
    for name,obj in [('first_attempts',attempts),('whole_cost',costs)]:
        (dest/(name+'.json')).write_text(json.dumps(obj,sort_keys=True,allow_nan=False,indent=2)+'\n',
                                        encoding='utf-8')
    prior = read(base/'C32/first_attempts.json')
    require(set(attempts['designs'])==set(prior['designs'])|{'C35'}, 'cohort')
    for field in ('designs','builds'):
        require(all(attempts[field][k]==v for k,v in prior[field].items()),'history')
    info = paired_cohort.first(base)
    task = base/'C35'
    now = read(task/'summary.json')['results']
    checks = read(task/'tolerance.json')['rows']['C35']
    info['C35'] = {}
    for m in first_attempts.BASE:
        result = now[m]
        z = checks[m]
        if result['error']:
            require(z['error']==result['error'] and result['fp'] is None,'no admission')
            info['C35'][m]=None
            continue
        path = task/m/'result.json'
        data = read(path)
        require(sha(path)==z['source'] and z['onset']==result['onsets'][0] and
                z['errors']==result['fp'], 'inconsistent primary observations')
        info['C35'][m] = dict(fp=z['errors'],tick=z['onset'],threshold=z['threshold'],
                              rise=z['rise'],fall=z['fall'],symmetric=z['symmetric'],
                              decisions=[int(bool(x['spikes'])) for x in data['classified']])
    pairs = [paired_cohort.paired(info,*p) for p in paired_cohort.PAIRS]
    columns = ['left','right','common','common_negatives','extra','lost','differences',
               'median_ticks','median_symmetric_ppm']
    with (dest/'paired.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out = csv.writer(f,delimiter=';')
        out.writerow(columns)
        for p in pairs:
            out.writerow([p['left'],p['right'],len(p['common']),p['common_negatives'],
                          ' '.join(p['extra']),' '.join(p['lost']),sum(map(len,p['differences'].values())),
                          p['margins']['tick']['median'],p['margins']['symmetric']['median']])
    columns = ['method','attempts','admitted','correct_runs','fp','negatives',
               'median_latency_ms','cpu_per_success','refusal_cpu']
    with (dest/'outcomes.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out = csv.writer(f,delimiter=';')
        out.writerow(columns)
        for m in (*first_attempts.BASE,'D-policy','A-policy'):
            a = attempts['methods'][m]
            c = costs[m]
            require(a['attempts']==len(c['tasks']) and a['correct_runs']==c['correct'] and
                    a['fp']==c['fp'] and a['admitted']==c['admitted'], 'totals')
            out.writerow([m,*[a[key] for key in columns[1:7]],c['cpu_per_success'],c['refusal_cpu']])
    return dict(stem=stem_contribution(base,dest),pairs=pairs,controls=controls(base),additional=additional(base),
                choices=policy_observations.study(base,dest,('C32','C33','C34','C35')))


if __name__=='__main__':
    require(__debug__, 'run with assertions')
    print(json.dumps(summary(*map(Path,sys.argv[1:])),indent=2,sort_keys=True,allow_nan=False))
