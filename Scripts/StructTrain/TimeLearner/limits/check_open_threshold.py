"""Post-study calibration controls. Uses opened maps, never part of the independent count."""
import argparse
import gzip
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.cycle_allocate import require,sha,read
from TimeLearner.limits.check_local_variation import signals,table,NO,YES,score,classify
from TimeLearner.limits.fixed_grid import verify


def inspect(src,args):
    fit=verify(Path('models')/src)
    d=Path('maps')/src
    binding=read(d/'source.json')
    require(fit['model']==binding['model'] and binding['data']==sha(d/'peaks.gz'),'record identity')
    meta=read(d/'summary.json')
    lo,hi=meta['low'],meta['high']
    old=fit['threshold']
    mid=(lo+hi)/2
    require(0<lo<mid<hi and (old<lo or old>hi),'threshold must be outside a usable interval')
    inputs=set()
    smallest=1.
    largest=0.
    with gzip.open(d/'peaks.gz','rt') as f:
        for i in range(60,441):
            for j in range(i+40,481):
                x,y,e,v,t,_=next(f).split()
                require((i,j)==(int(x),int(y)),'map order')
                ticks=(20,i,j,520)
                label=classify(fit['target'],ticks,fit['rule'])[1]
                early,late,tail=map(float,(e,v,t))
                if label==YES:
                    largest=max(largest,early)
                    smallest=min(smallest,late)
                    if early>=old or late<old:
                        inputs.add(ticks)
                if label==NO:
                    peak=max(early,late,tail)
                    largest=max(largest,peak)
                    if peak>=old:
                        inputs.add(ticks)
        require(not f.read(),'extra row')
    require((smallest,largest)==(hi,lo),'wrong threshold interval')
    chosen=meta['chosen']
    require(chosen['weakest_positive']['late']==hi and chosen['strongest_negative']['peak']==lo,
            'different limiting input')
    full=inputs|{tuple(chosen[k]['ticks']) for k in ('weakest_positive','strongest_negative')}
    levels={'trained':old,'diagnostic':mid}
    samples=[(which,f'p{x[1]}_{x[2]}',list(x),False) for x in sorted(full) for which in levels]
    batch=signals(args,src,samples,dict(levels,trained=None))
    for which,tag,ticks,quiet in samples:
        _,r,_,_=batch[which,tag,quiet]
        label=classify(fit['target'],ticks,fit['rule'])[1]
        ok=int(score(label,520,r['events'])['correct'])
        require(ok==int(which=='diagnostic' or tuple(ticks) not in inputs),'map mismatch')
        yield dict(source=src,model=fit['model'],trial=which,theta=levels[which],low=lo,high=hi,
                   t2=ticks[1],t3=ticks[2],label=label,correct=ok,events=r['events'],signal=r['recording'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--exe',type=Path)
    p.add_argument('--loader',nargs=2)
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    if a.exe:
        Path('diagnosis').mkdir()
    rows=[]
    for src in ('G11DT3-fixed','G04AT3-base'):
        values=list(inspect(src,a))
        print(src,len(values),sum(1-v['correct'] for v in values))
        rows.extend(values)
    table(a.output,rows)
