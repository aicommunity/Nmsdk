"""One continuous physical recording per predefined input, without classifier resets."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
from statistics import median
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require
from TimeLearner.packet_project_worker import write,sha
from TimeLearner.limits.protocol import completions,assign,YES,UNGRADED,HZ,MIN_ISI
from TimeLearner.limits.plain_project import assemble
from TimeLearner.limits.plain_trial import check_graph
from TimeLearner.limits.transfer_trial import inputs,setup,run,read_trace,report


def stream(target,mode,seconds,seed):
    n = seconds*HZ
    # Draw once for all receivers. Noise and packet scheduling use independent sequences.
    rate = dict(clean=0,mixed=20,noise=20,pauses=0,weak=5,strong=40)[mode]
    rng = random.Random(seed)
    jitter = random.Random(seed+1)
    noise = []
    if rate:
        t = 0.
        while True:
            t += rng.expovariate(rate/HZ)
            if t>=n-1100:
                break
            noise.append(1+int(t))
    planned = []
    if mode!='noise':
        for k in range(4*seconds):
            start = 1800+5000*k+(jitter.randint(-1500,1500) if mode=='pauses' else 0)
            planned.append([start+v-target[0] for v in target])
    events = sorted(noise+[x for row in planned for x in row])
    kept,dropped = [],[]
    for tick in events:
        (dropped if kept and tick-kept[-1]<MIN_ISI else kept).append(tick)
    return dict(seed=seed,mode=mode,n=n,rate=rate,planned=planned,noise=noise,
                kept=kept,dropped=dropped)


def evaluate(fit,plan,embedded,events):
    truth = completions(fit['target'],plan['kept'],fit['rule'],embedded=embedded)
    valid = [item['end'] for item in truth if item['label']==YES]
    planted = {row[-1] for row in plan['planned']}
    # A replacement quartet ending at the same tick is not the original packet.
    surviving = {row[-1] for row in plan['planned'] if all(t in plan['kept'] for t in row)
                 and (embedded or sum(row[0]<=t<=row[-1] for t in plan['kept'])==4)}
    require(surviving<=set(valid),'incorrect planted labels')
    result = assign(valid,events)
    matches = {e:s for e,s in result['pairs']}
    alternate = assign(sorted(planted),events)
    delay = [s-e for e,s in result['pairs']]
    competing = [(e,s) for e,s in result['candidates'] if matches.get(e)!=s]
    repeated = [s for s in result['extra'] if any(0<=s-e<=500 for e in matches)]
    return dict(truth=truth,valid=valid,planned=sorted(planted),surviving=sorted(surviving),
                planned_matches=alternate,actual=result,competing=competing,repeat=repeated),dict(
                policy='embedded' if embedded else 'whole',injected=len(planted),
                planned_hit=len(alternate['pairs']),retained=len(surviving),retained_hit=len(surviving&set(matches)),
                accidental=len(valid)-len(surviving),ambiguous=len(competing),
                grey=sum(c['label']==UNGRADED for c in truth),actual=len(valid),hit=len(matches),
                miss=len(result['missed']),extra=len(result['extra']),repeat=len(repeated),
                per_s=len(result['extra'])*HZ/plan['n'],median_ms=median(delay)/20 if delay else '',
                max_ms=max(delay)/20 if delay else '')


def measure(args):
    fit,model,root,command,template = setup(args)
    plans = [stream(fit['target'],mode,args.seconds,args.seed) for mode in args.modes]
    require(len(set(args.modes))==len(plans),'duplicate stream')
    def keep(path,record):
        if command:
            write(path,record)
        require(json.loads(path.read_bytes())==json.loads(json.dumps(record)),'replay mismatch '+str(path))
    for plan in plans:
        keep(root/(plan['mode']+'.json'),plan)
    def one(plan):
        folder = root/plan['mode']
        seq = plan['kept']
        if command:
            assemble(args.source/'project/network',seq,folder,template,stream_samples=plan['n'])
            before = check_graph(folder,model,fit['method'])
            run(command,folder,args.seconds,limit=600*args.seconds)
            require(before==check_graph(folder,model,fit['method']),'saved graph changed')
        graph = check_graph(folder,model,fit['method'])
        r,_ = read_trace(folder,seq,plan['n'])
        rows = []
        for embedded in (False,True):
            details,metrics = evaluate(fit,plan,embedded,r['events'])
            keep(folder/(metrics['policy']+'.json'),dict(events=r['events'],**details))
            rows.append(dict(source=fit['name'],mode=plan['mode'],seconds=args.seconds,
                             requested=plan['rate'],noise=len(plan['noise']),lost=len(plan['dropped']),
                             input_hz=len(seq)/args.seconds,spikes=len(r['events']),**metrics,
                             design=sha(root/(plan['mode']+'.json')),graph=graph,model=fit['model'],
                             binary=args.binary_sha,recording=r['recording']))
        print(plan['mode'],rows[0]['spikes'],rows[1]['hit'],rows[1]['extra'],flush=True)
        return rows
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows = [r for pair in pool.map(one,plans) for r in pair]
    require(len({r['graph'] for r in rows})==1,'stream graph')
    return rows


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    inputs(p)
    p.add_argument('--seconds',type=int,choices=[1,20,100],default=20)
    p.add_argument('--seed',type=int,default=22122026)
    p.add_argument('--modes',nargs='+',default=['clean','mixed','noise','pauses'])
    args = p.parse_args()
    report(args,measure(args))
