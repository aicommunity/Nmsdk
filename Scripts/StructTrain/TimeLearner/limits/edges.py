"""Translation, variable ends, missing and additional stimuli. No threshold fitting."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require
from TimeLearner.limits.protocol import label_distance,completions,score,YES,NO,MIN_ISI
from TimeLearner.limits.transfer_trial import inputs,plain,report


def diff(t):
    return [b-a for a,b in zip(t,t[1:])]


def distance(t,x):
    return max(abs((t[-1]-a)-(x[-1]-b)) for a,b in zip(t[:-1],x[:-1]))


def cases(fit):
    t = fit['target']
    yield 'nominal',t
    b = [v+60 for v in t]
    yield 'translated',b
    for i,edge in [(0,'first'),(3,'last')]:
        for dx in [-10,10,30 if i==3 else -30]:
            x = b.copy()
            x[i] += dx
            if min(diff(x))>=MIN_ISI:
                yield edge+str(dx),x
    for i in range(4):
        yield 'remove'+str(i+1),b[:i]+b[i+1:]
    i = diff(b).index(max(diff(b)))
    x = sorted(b+[(b[i]+b[i+1])//2])
    yield 'extra',x
    # Change duration so that even an embedded quartet is outside both tolerances.
    y = x[:-1]+[x[-1]+30]
    require(all(distance(t,y[:j]+y[j+1:])>=30 for j in range(5)),'accidental target')
    yield 'extraFoil',y
    if t[1:3]==[273,430] and fit['method']=='D':
        for name,tail in [('nominal',[580]),('shifted',[610]),('missing',[])]:
            yield 'prefix_'+name,[80,237,327]+tail


def evaluate(args):
    fit,records = plain(args,cases)
    t = fit['target']
    base,v = records['nominal']
    r,u = records['translated']
    require(u[60:]==v[:-60] and r['events']==[e+60 for e in base['events']],'translation mismatch')
    for key in ('','prefix_'):
        if key+'nominal' not in records:
            continue
        a,b,c = ('translated','last30','remove4') if not key else (
                'prefix_nominal','prefix_shifted','prefix_missing')
        require(records[a][1][:580]==records[b][1][:580]==records[c][1][:580],'noncausal trajectory')
    for name,(result,voltage) in records.items():
        x,s = result['ticks'],result['events']
        d = distance(t,x) if len(x)==4 else None
        whole = label_distance(d,fit['rule']) if d is not None else NO
        embedded = whole
        if len(x)==5:
            embedded = YES if any(c['label']==YES for c in completions(
                       t,x,fit['rule'],embedded=True)) else NO
        end = x[-1] if len(x)>=4 else 580
        yield dict(source=fit['name'],rule=fit['rule'],case=name,ticks=' '.join(map(str,x)),
                   span=x[-1]-x[0],isi=' '.join(map(str,diff(x))),distance=d,
                   whole=whole,embedded=embedded,events=' '.join(map(str,s)),peak=result['peak'],
                   at=result['at'],theta=result['threshold'],prior_max=max(voltage[:end]),
                   early_counts=' '.join(str(sum(e<end+q for e in s)) for q in (-1,0,1)),
                   correct_whole=score(whole,end,s)['correct'],correct_embedded=score(embedded,end,s)['correct'])


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    inputs(p)
    args = p.parse_args()
    report(args,evaluate(args))
