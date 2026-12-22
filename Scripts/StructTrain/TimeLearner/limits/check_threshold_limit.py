"""On opened cases only: compare a displaced threshold with a loss of separation."""
import argparse
import csv
import gzip
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.cycle_allocate import read,sha,require
from TimeLearner.limits.check_local_variation import signals,table,NO,YES,score,classify
from TimeLearner.limits.transfer_trial import verify


def map_at_full_recall(src):
    folder=Path('maps')/src
    previous=read(folder/'source.json')
    fit=verify(Path('models')/src)
    raw=folder/'peaks.gz'
    require(sha(raw)==previous['data'] and previous['model']==fit['model'] and
            fit['target']==[20,182,478,520] and fit['rule']=='tolerant','wrong open map')
    unwanted={}
    required={}
    with gzip.open(raw,'rt') as f:
        for i in range(60,441):
            for j in range(i+40,481):
                x,y,e,v,t,_=next(f).split()
                key=(i,j)
                require(key==(int(x),int(y)),'map order')
                c=classify(fit['target'],[20,i,j,520],fit['rule'])[1]
                if c==YES:
                    required[key]=(float(e),float(v))
                elif c==NO:
                    unwanted[key]=max(float(e),float(v),float(t))
        require(not f.read(),'extra row')
    low=min(required,key=lambda p:required[p][1])
    top=required[low][1]
    require(len(required)==273 and len(unwanted)==70883 and
            max(u[0] for u in required.values())<fit['threshold']<=top,'infeasible baseline')
    survives={k for k,v in unwanted.items() if v>=top}
    baseline={k for k,v in unwanted.items() if v>=fit['threshold']}
    outer=max((k for k in unwanted if k not in survives),key=unwanted.get)
    inner=min(survives,key=unwanted.get)
    # Choose the middle of the last open interval to avoid dependence on rounding.
    theta=(top+unwanted[outer])/2
    require({k for k,v in unwanted.items() if v>=theta}==survives and
            max(fit['threshold'],unwanted[outer])<theta<top,'rounding')
    data=dict(model=src,baseline=fit['threshold'],nominal_false=len(baseline),
              upper=top,theta=theta,false=len(survives),excluded=len(baseline-survives),
              weakest=low,strongest_removed=outer,weakest_persistent=inner,
              positive=len(required),negative=len(unwanted))
    return data,survives,baseline


def study(a):
    rows=[]
    fields=[]
    names=['L09DT3-single40','L09DT3-joint20']
    grids=[map_at_full_recall(v) for v in names]
    differing=grids[0][1]^grids[1][1]
    original=grids[0][2]^grids[1][2]
    require(len(original)==4 and (149,469) in original,'different contrasts')
    for src,(r,survives,baseline) in zip(names,grids):
        r.update(common=len(grids[0][1]&grids[1][1]),only=len(survives-grids[1-names.index(src)][1]),
                 rejected_original_four=len(original-survives))
        fields.append(r)
    with (a.destination/'variation.csv').open(encoding='utf-8-sig') as f:
        altered={x['model']:x for x in csv.DictReader(f,delimiter=';') if x['trial']=='Rdown'}
    for src in ['A23C',*names]:
        levels={}
        cases={}
        if src in altered and src!=names[0]:
            r=altered[src]
            lo,hi=float(r['low']),float(r['high'])
            require(float(r['theta'])<lo<hi,'wrong diagnostic pair')
            levels['Rdown']=(lo+hi)/2
            pair=[(273,430),(273,431)] if src=='A23C' else [(192,480),(149,469)]
            for k,q in enumerate(pair):
                cases['Rdown',q]=not k
        if src in names:
            r,survives,_=grids[names.index(src)]
            levels['native']=r['theta']
            selected=original|{r['weakest'],r['strongest_removed'],r['weakest_persistent']}
            # At most two examples distinguishing the two limiting sets.
            selected.update(sorted(differing)[:2])
            for q in sorted(selected):
                cases['native',q]=q==r['weakest'] or q in survives
        experiments=[(t,f'p{i}_{j}',[20,i,j,520],False) for t,(i,j) in cases]
        batch=signals(a,src,experiments,levels)
        for t,tag,ticks,b in experiments:
            _,rec,_,fit=batch[t,tag,b]
            key=tuple(ticks[1:3])
            label=classify(fit['target'],ticks,fit['rule'])[1]
            require(bool(rec['events'])==cases[t,key] and label in (YES,NO),'failed physical confirmation')
            result=score(label,520,rec['events'])
            if label==YES or t=='Rdown':
                require(result['correct'],'unexpected response')
            rows.append(dict(model=src,trial=t,t2=key[0],t3=key[1],theta=levels[t],
                             label=label,events=rec['events'],correct=int(result['correct']),
                             recording=rec['recording']))
    table(a.destination/'extremes.csv',fields)
    table(a.destination/'decisions.csv',rows)
    for r in fields:
        print(r)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--exe',type=Path)
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--loader',nargs=2)
    p.add_argument('destination',type=Path)
    args=p.parse_args()
    if args.exe:
        Path('diagnosis').mkdir()
    study(args)
