"""Audit open continuation trials. Reuse maps only for identical physical networks."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.check_parameters import (read,saved,network,verify,replay,table,
                                                 properties,design,require)


def same(a,b):
    # 'center' in a blinded proposal is the neutral initialization clock.
    # Require the same external target, every physical parameter and every edge.
    def physical(p):
        q=dict(saved(p)['request'])
        if 'unit_links' in q:
            q.pop('center')
        return q
    return (network(a)==network(b) and physical(a)==physical(b)
            and verify(a)['target']==verify(b)['target'])


def audit(root,dest,selected=('L20AT3','L20AT2','L09DT2','L09DT3')):
    data,passes=[],[]
    prior=read(root/'open_grid.json')
    available={}
    def metrics(p,name,mode,node,s,source,origin):
        f=verify(p)
        n=s['counts']
        require(s['threshold']==f['threshold'] and s['rule']==f['rule'],'map threshold or rule')
        e=saved(p)
        entry=dict(case=name,arm=mode,node=node,scope=mode[-2:] if mode else '',
                   title=mode[:-2] or 'base',assigned=f['target'],source=origin,
                   model=f['model'],graph_source=source,selected=e.get('selected'),
                   seconds=f['wall'],cpu=read(p/'project/usage.json')['cpu'],windows=f['windows'],
                   presentations=e.get('presentations',0),threshold=f['threshold'],
                   train=(f['train']['high']-f['train']['low'])/(f['train']['high']+f['train']['low']),
                   positive=s['positive'],negative=s['negative'],miss=s['positive']-n.get('accept_hit',0),
                   false=s['negative']-n.get('reject_silent',0),early=n.get('reject_early',0),
                   gap=s['high']-s['low'],margin=s['fixed_margin'],binary=f['binary'],request=e['request'])
        data.append(entry)
    def verified_map(p,g,c):
        replay('fixed_grid',p,g)
        replay('grid_probe',p,g,c)
        result=read(g/'summary.json')
        require(result['model']==saved(p)['sha256'],'map model')
        available[p.name]=(p,result)
        return result
    for name in selected:
        p=root/'parent'/name
        f=verify(p)
        require(f['success'] and prior[name]['model']==f['model'],'unmatched parent')
        metrics(p,name,'',f['node'],prior[name],name,f['model'])
        ref=root/'refs'/name
        original=ref/read(ref/'grid/summary.json')['source']
        require(verify(original)['success'] and saved(original)['origin']==f['model'],'wrong reference')
        verified_map(original,ref/'grid',ref/'probes')
        paths={d.name.split('-')[1]:d for d in root.glob('n*/paired/'+name+'-*') if d.is_dir()}
        options=['fixed40','joint40','structure40','fixed20','joint20','fixed11','joint11']
        require(set(paths)==set(options),'missing trial for '+name)
        budget=set()
        for option in options:
            d=paths[option]
            base=d.parent.parent
            current=verify(d)
            e=saved(d)
            model=read(d/'job.json')
            link=model['calibration']['continuation']
            require(current['success'] and current['target']==f['target'] and
                    (current['method'],current['rule'])==(f['method'],f['rule']) and
                    design(model)[0]==design(read(p/'job.json'))[0] and
                    link['model']==saved(p) and link['source']==properties(p/'project')['PacketCalibration'] and
                    link['mode']+str(link['scope'])+str(link['rank'])==option,'different arm')
            budget.add((current['windows'],e['presentations']))
            for i,stage in enumerate(e['passes']):
                if i==0:
                    for raw,obs in zip(f['observations'],stage['observations']):
                        require(raw['ticks']==obs['source'] and
                                all(abs(raw[t]-obs[t])<1e-10 for t in ('early','late','tail')),'zero probe')
                passes.append(dict(case=name,arm=option,step=i,purpose=stage['purpose'],
                                   chosen=e['selected']==i,score=stage['score'],request=stage['request']))
            replay('reopen_pair',d,base/('cold-'+d.name),current['binary'])
            g=base/'map-paired'/d.name
            if g.exists():
                s=verified_map(d,g,base/'confirm-paired'/d.name)
                key=d.name
            else:
                found=[(key,s) for key,(a,s) in available.items() if same(a,d)]
                require(bool(found),'missing identical map '+d.name)
                key,s=found[0]
            metrics(d,name,option,current['node'],s,key,f['model'])
        require(len(budget)==1,'unequal exposure')
    dest.mkdir()
    table(dest/'learning.csv',data)
    table(dest/'steps.csv',passes)
    print('compared',len(data),'passes',len(passes),'maps',len(available))


if __name__=='__main__':
    audit(*map(Path,sys.argv[1:]))
