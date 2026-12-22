"""Separate changes in R and C on the same L09 geometry. No independent targets."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.cycle_allocate import require,sha,read,write
from TimeLearner.limits.fixed_grid import encode,verify,properties
from TimeLearner.limits.check_local_variation import signals,table,NO,YES,classify

BASE='L09DT3-single40'
BOTH='L09DT3-joint20'
CASES={'base':BASE,'R':'R','C':'C','RC':BOTH}


def build(exe):
    base=Path('models')/BASE
    fit=verify(base)
    ref=read(Path('maps')/BASE/'source.json')
    require(sha(exe)==ref['exe']==read(Path('maps')/BOTH/'source.json')['exe'],'map executable')
    for factor in ('R','C'):
        model=json.loads(properties(base/'project')['PacketModel'])
        if factor=='R':
            model['request']['contact_ohms']=[86000000,86000000,85140000,85140000]
        else:
            model['request']['receiver_scales']=[1,1,.99,.99]
        # Only potential traces are used. Thresholds are set independently below.
        line=encode(fit,model)
        d=Path('maps')/factor
        d.mkdir()
        (d/'model.txt').write_text(line)
        result=subprocess.run([exe.resolve()],input=line.encode(),stdout=subprocess.PIPE,timeout=900,check=True)
        with gzip.open(d/'peaks.gz','xb') as f:
            f.write(result.stdout)
        write(d/'source.json',dict(data=sha(d/'peaks.gz'),exe=sha(exe),origin=fit['model'],factor=factor))


def read_map(k,fit):
    d=Path('maps')/CASES[k]
    ref=read(d/'source.json')
    require(sha(d/'peaks.gz')==ref['data'] and ref['exe']==read(Path('maps')/BASE/'source.json')['exe'],
            'different reference')
    if k in ('R','C'):
        require(ref['origin']==fit['model'] and ref['factor']==k,'origin')
        model=json.loads(properties(Path('models')/BASE/'project')['PacketModel'])
        final=json.loads(properties(Path('models')/BOTH/'project')['PacketModel'])
        key='contact_ohms' if k=='R' else 'receiver_scales'
        model['request'][key]=final['request'][key]
        require(encode(fit,model)==(d/'model.txt').read_text(),'intervention mismatch')
    peaks={}
    with gzip.open(d/'peaks.gz','rt') as f:
        for i in range(60,441):
            for j in range(i+40,481):
                x,y,e,v,t,_=next(f).split()
                require((int(x),int(y))==(i,j),'grid')
                peaks[i,j]=tuple(map(float,(e,v,t)))
        require(not f.read(),'extent')
    return peaks


def compute(a):
    parent=verify(Path('models')/BASE)
    trained=verify(Path('models')/BOTH)
    examples=lambda f:{tuple(x['ticks'][1:3]):x['label'] for x in f['observations']}
    sample=examples(parent)
    require(sample==examples(trained) and len(sample)==13,'calibration set')
    results=[]
    controls=[]
    maps={}
    for k in CASES:
        peaks=read_map(k,parent)
        if k=='base':
            labels={p:classify(parent['target'],[20,*p,520],parent['rule'])[1] for p in peaks}
            require(all(labels[p]==label for p,label in sample.items()),'teaching label')
            pos=[p for p,v in labels.items() if v==YES]
            neg=[p for p,v in labels.items() if v==NO]
            require(len(pos)==273 and len(neg)==70883,'geometry')
        def reject(p):
            return peaks[p][0] if labels[p]==YES else max(peaks[p])
        def late(p):
            return peaks[p][1]
        lower=max(sample,key=reject)
        upper=min((p for p,v in sample.items() if v==YES),key=late)
        low,high=reject(lower),late(upper)
        theta=(high+low)/2
        require(high>low and max(map(reject,pos))<theta,'early or overlapping evidence')
        if k in ('base','RC'):
            require(abs(theta-(parent if k=='base' else trained)['threshold'])<1e-10,'old threshold')
        cap=min(map(late,pos))
        false={p for p in neg if reject(p)>=theta}
        misses={p for p in pos if late(p)<theta}
        persistent={p for p in neg if reject(p)>=cap}
        lim=(max(reject(p) for p in neg if p not in persistent)+cap)/2
        require(max(map(reject,pos))<lim<=cap and {p for p in neg if reject(p)>=lim}==persistent,'boundary')
        row=dict(factor=k,low=low,high=high,theta=theta,calibration_margin=(high-low)/(high+low),
                 lower=lower,upper=upper,miss=len(misses),false=len(false),diagnostic=lim,
                 minimum_false=len(persistent),cap=cap)
        results.append(row)
        maps[k]=(persistent,peaks,row,false)
    changed=maps['base'][0]^maps['RC'][0]
    nominal=maps['base'][3]^maps['RC'][3]
    require(len(nominal)==4 and nominal.isdisjoint(changed),'nominal errors')
    require(len(changed)==4,'different boundary inputs')
    for k,(persist,peaks,row,false) in maps.items():
        row['different_from_RC']=len(maps['RC'][3]^false)
        row['different_at_limit_from_RC']=len(maps['RC'][0]^persist)
        row['removed']=len(maps['base'][3]-false)
        row['added']=len(false-maps['base'][3])
        row['removed_at_limit']=len(maps['base'][0]-persist)
        row['added_at_limit']=len(persist-maps['base'][0])
        if a.grid:
            print(row,flush=True)
            continue
        levels={k:row['diagnostic']}
        samples=[(k,f'p{i}_{j}',[20,i,j,520],False) for i,j in sorted(changed)]
        if k in ('R','C'):
            levels[k+'_cal']=row['theta']
            samples.extend([(k+'_cal',f'n{i}_{j}',[20,i,j,520],False) for i,j in sorted(nominal)])
            samples.extend([(k,s,[20,*row[s],520],True) for s in ('upper','lower')])
        src=BOTH if k=='RC' else BASE
        batch=signals(a,src,samples,levels,Path('factors')/k)
        for t,tag,ticks,quiet in samples:
            _,record,v,_=batch[t,tag,quiet]
            q=tuple(ticks[1:3])
            if quiet:
                error=max(abs(x-y) for x,y in zip(peaks[q],(max(v[:520]),max(v[520:1021]),max(v[1021:]))))
                require(error<1e-10,'diagnostic maxima')
            else:
                error=None
                require(labels[q]==NO and bool(record['events'])==(q in (persist if t==k else false)),'boundary response')
            controls.append(dict(factor=k,sample=tag,measurement=int(quiet),t2=q[0],t3=q[1],
                        theta=.99 if quiet else levels[t],error=error,events=record['events'],
                        recording=record['recording']))
    if not a.grid:
        table(a.destination/'factors.csv',results)
        table(a.destination/'factor_controls.csv',controls)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--exe',type=Path)
    modes.add_argument('--grid',type=Path)
    p.add_argument('--loader',nargs=2)
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('destination',type=Path)
    args=p.parse_args()
    if args.grid:
        build(args.grid)
    if args.exe:
        Path('factors').mkdir()
    compute(args)
