"""Recheck open graph continuations. Compare selected models to their exact parent."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.areas import table
from TimeLearner.limits.independent import read,require
from TimeLearner.limits.labelled_reader import properties,verify,design
from TimeLearner.limits.check_wiring import replay
from TimeLearner.limits.plain_trial import signature


def saved(model):
    return json.loads(properties(model/'project')['PacketModel'])


def network(folder):
    full=folder/'project/network'
    props,links=signature(full/'Model_00.xml')
    require(props==signature(full/'Parameters_00.xml')[0],'parameter snapshot mismatch')
    return props,links


def check_graph(source,current):
    p,edges=network(source)
    q,links=network(current)
    require(edges==links and p.keys()==q.keys(),'changed connection')
    delta=[key for key,v in p.items() if q[key]!=v]
    other=[key for key in delta if not key.endswith('.LTZone.Threshold')]
    for key in other:
        require('.Dendrite' in key and ('.ExcSynapse' in key and key.endswith('.Resistance') or
                key.endswith('.ExcChannel.Capacity')),'unregistered edit '+key)
    return other


def validate(root,des):
    replay('check_origin',root/'n17/adapted/D23zero',root/'guards16')
    prior=read(root/'open_grid.json')
    summary=[]
    changes=[]
    for node,key,case in [(4,'A23','L20AT2'),(12,'A27','L20AT3'),(17,'D23','L09DT2'),(11,'D27','L09DT3')]:
        base=root/('n'+str(node))
        for kind,name in [('parents',key),('replay',case)]:
            source=base/kind/name
            parent=verify(source)
            original=read(source/'job.json')
            require(parent['success'] and parent['family']==1,'parent admission')
            sourceRows,_=design(original)
            for mode in ['',*(['zero'] if kind=='parents' else []),'R','C','RC']:
                group='adapted' if mode else kind
                current=base/group/(name+mode)
                fit=verify(current)
                project=current/'project'
                job=read(current/'job.json')
                require(fit['success'] and fit['target']==parent['target'] and
                        fit['rule']==parent['rule'] and fit['method']==parent['method'] and
                        design(job)[0]==sourceRows,'continuation task')
                entry=dict(case=name,mode=mode or 'baseline',node=fit['node'])
                diff=check_graph(source,current)
                selected=None
                evidence=json.loads(properties(project)['PacketEvidence'])
                if mode:
                    link=job['calibration']['continuation']
                    require(link['model']==saved(source) and link['mode']==mode and
                            link['source']==properties(source/'project')['PacketCalibration'],'different parent')
                    selected=evidence['selected']
                    require(bool(diff)==bool(selected),'selected edit')
                    if not selected:
                        require(fit['observations']==parent['observations'] and
                                fit['threshold']==parent['threshold'],'did not restore parent')
                    for i,stage in enumerate(evidence['passes']):
                        if not i:
                            for raw,obs in zip(parent['observations'],stage['observations']):
                                require(raw['ticks']==obs['source'] and
                                        all(abs(raw[t]-obs[t])<1e-10 for t in ['early','late','tail']),
                                        'zero transfer')
                        changes.append(dict(**entry,step=i,purpose=stage['purpose'],score=stage['score'],
                            selected=selected==i,request=stage['request']))
                if group=='replay':
                    baseline=prior[name]
                    require(baseline['model']==fit['model'] and baseline['threshold']==fit['threshold'],
                            'unmatched archived map')
                    s=baseline
                elif not mode or selected:
                    replay('reopen_pair',current,base/('cold-'+name+mode),fit['binary'])
                    grid=base/('map-'+group)/(name+mode)
                    dest=base/('confirm-'+group)/(name+mode)
                    replay('fixed_grid',current,grid)
                    replay('grid_probe',current,grid,dest)
                    s=read(grid/'summary.json')
                    if not mode:
                        baseline=s
                else:
                    s=baseline
                n=s['counts']
                errors=s['negative']-n.get('reject_silent',0)
                summary.append(dict(**entry,selected=selected,edits=len(diff),addresses=','.join(diff),
                    wall=fit['wall'],cpu=read(project/'usage.json')['cpu'],windows=fit['windows'],
                    extra_presentations=evidence.get('presentations',0),theta=fit['threshold'],
                    train_margin=(fit['train']['high']-fit['train']['low'])/(fit['train']['high']+fit['train']['low']),
                    positive=s['positive'],negative=s['negative'],miss=s['positive']-n.get('accept_hit',0),
                    false=errors,early=n.get('reject_early',0),gap=s['high']-s['low'],
                    acceptance=s['high']-s['threshold'],rejection=s['threshold']-s['low'],
                    margin=s['fixed_margin'],binary=fit['binary'],model=fit['model'],source=parent['model']))
    des.mkdir()
    table(des/'learning.csv',summary)
    table(des/'steps.csv',changes)
    print('learning',len(summary),'steps',len(changes))


if __name__=='__main__':
    validate(*map(Path,sys.argv[1:]))
