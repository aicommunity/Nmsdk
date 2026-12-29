"""Audit every growth step separately from the end-point response checks."""
from pathlib import Path
import csv
import json
import sys
import numpy as np
from equations import Branch, TICKS, MODEL, TOL, predict, read_paths, read_trials


def need(test, what):
    if not test:
        raise ValueError(what)


def check(folder, u04):
    mode, index = folder.name[0], int(folder.name[2])
    own = f'refP{index}'
    times = (120, 320, 220, 420, 120)
    lags = (500, 520-times[index-1], 0, 460, 520-times[index], 0)
    axon = mode in 'AH'
    initial = [Branch(12 if i<3 else 73, t, 1+(t+2)//4 if mode in 'FR' else 1, 1, int(axon))
               for i, t in enumerate(lags)]
    state = initial
    with (folder/'growth.tsv').open() as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    n = len(rows)//6
    need(len(rows)==6*n and 1 <= n <= 20, 'step count')
    pulse = np.zeros(TICKS, dtype=np.uint8)
    pulse[20:40] = 1
    levels = dict.fromkeys((12,73), pulse.tobytes())
    steps, max_err = [], 0.
    visits = [[] for _ in initial]
    stops = [''] * 6
    edits = [[0,0,0], [0,0,0]]
    with (folder/'probes.tsv').open() as f:
        for i in range(1,n+1):
            batch = rows[6*(i-1):6*i]
            data = [next(f).rstrip().split('\t') for _ in range(TICKS)]
            need(all(a[0]==f'step{i}' for a in data), 'probe id')
            actual = np.array([a[1:] for a in data], dtype=float)
            need(actual.shape==(TICKS,11) and np.isfinite(actual).all() and
                 np.array_equal(actual[:,0],np.arange(TICKS)) and
                 np.array_equal(actual[:,1],pulse) and np.array_equal(actual[:,2],pulse)
                 and not actual[:,4].any(), 'probe levels')
            v, somas = predict(state, levels)
            err = max(float(np.max(abs(actual[:,3]-v))),float(np.max(abs(actual[:,5:].T-somas))))
            need(err<=TOL, f'probe physics {folder.name} step {i} error {err}')
            max_err=max(max_err,err)
            ticks = np.argmax(actual[:,5:],axis=0)
            peaks = np.max(actual[:,5:],axis=0)
            offsets = ticks-ticks[2]-np.array(lags)
            deviation = abs(peaks/peaks[2]-1)
            new = []
            for j,(row,p) in enumerate(zip(batch,state,strict=True)):
                fields = [int(row[k]) for k in ('address','lag','d','s','a')]
                need(int(row['step'])==i and int(row['path'])==j+1 and fields==list(p), 'path history')
                need(float(row['peak'])==peaks[j] and int(row['peak_tick'])==ticks[j], 'observed peak')
                q = Branch(*fields[:2],*[int(row[k]) for k in ('new_d','new_s','new_a')])
                need(1<=q.length<=144 and 1<=q.contacts<=8 and
                     (1<=q.delay<=641 if axon else q.delay==0), 'bounds')
                need(mode in 'SRH' or q.contacts==1, 'frozen synapses')
                need(mode not in 'IF' or p==q, 'control changed')
                need(mode!='A' or q.length==1, 'axon-only dendrite changed')
                need(q.target_lag or p==q, 'reference changed')
                delta = np.subtract(q[2:],p[2:])
                for k,change in enumerate(delta.tolist()):
                    edits[int(change<0)][k]+=abs(change)
                decision=row['decision']
                if decision=='held':
                    need(stops[j] and p==q, 'reactivated path')
                else:
                    need(not stops[j], 'double stop')
                    cost = max(0,abs(int(offsets[j]))-(0 if axon else 2)) + deviation[j]/(1.+deviation[j])
                    visits[j].append((cost,p))
                    if decision=='time':
                        need(abs(delta[0])<=16 and abs(delta[2])<=64 and delta[1]==0 and
                             int(offsets[j])*(4*delta[0]+delta[2])<0, 'wrong timing change')
                    elif decision=='contact':
                        need(list(delta)==[0,1,0] and peaks[j]<peaks[2], 'wrong contact change')
                    else:
                        need(decision in ('fixed','budget','aligned','no_gain','crossing','limit','cycle'),
                             'stop reason')
                        need(q==min(visits[j],key=lambda t:t[0])[1], 'not best measured state')
                        stops[j]=decision
                new.append(q)
            steps.append(dict(step=i, max_error_ticks=int(max(abs(offsets))),
                              max_amp_error_pct=100*float(max(deviation)), error=err,
                              counts=np.sum(np.array(state)[:,2:],axis=0).tolist()))
            state=new
        need(not f.readline() and all(stops),'incomplete growth')
    need(read_paths(folder/'paths.tsv')==state, 'final state')
    trials, fires = read_trials(folder/'trace.tsv')
    final = trials['pulse']
    need(np.array_equal(final[:,0],pulse) and np.array_equal(final[:,1],pulse), 'final probe')
    for j,p in enumerate(state):
        need(p in [x for _,x in visits[j]],'unmeasured choice')
    cold = (folder/'cold.tsv').read_bytes().splitlines()
    with (folder/'trace.tsv').open('rb') as f:
        target = [line.rstrip() for line in f if line.startswith((own+'\t').encode())]
    need(len(cold)==TICKS and cold==target,'cold reload')
    if mode=='F':
        previous=u04/f'm{index:02d}.threshold'
        need(previous.read_bytes()==(folder/'threshold.tsv').read_bytes(),'U04 threshold')
        with (u04/f'm{index:02d}.tsv').open() as f:
            old=csv.DictReader(f,delimiter='\t')
            compared=0
            for r in old:
                label=r['trial']
                if label in trials:
                    now=trials[label][int(r['tick'])]
                    need([float(r[k]) for k in ['a','b','v','out']+[f'soma{j}' for j in range(1,7)]]==list(now),
                         'U04 trace mismatch')
                    compared+=1
            need(compared==len(trials)*TICKS,'U04 missing trial')
    return dict(presentations=n, probe_error=max_err, steps=steps, stops=stops, edits=edits,
                checks=len(trials), firing=len(fires), reload=1,
                total=n+len(trials)+len(fires)+1, final=[list(p) for p in state])


def main(root):
    u04=Path('../U04/work/series03')
    models={p.name:check(p,u04) for p in sorted(root.iterdir()) if p.is_dir() and MODEL.fullmatch(p.name)}
    need(models,'empty')
    result={'models':models,'probes':sum(m['presentations'] for m in models.values()),
            'total':sum(m['total'] for m in models.values()),
            'max_error':max(m['probe_error'] for m in models.values())}
    print('models',len(models),'probes',result['probes'],'total',result['total'],'max error',result['max_error'])
    for k in 'IFDSRAH':
        group=[m for name,m in models.items() if name[0]==k]
        if not group:
            continue
        print(k,'probes',[m['presentations'] for m in group],'edits +/-',np.sum([m['edits'] for m in group],axis=0).tolist(),
              'stops',sorted(set(s for m in group for s in m['stops'])))
    with (root/'growth.json').open('x') as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write('\n')


if __name__=='__main__':
    main(Path(sys.argv[1]))
