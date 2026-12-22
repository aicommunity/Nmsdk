"""Audit two structural levels against the single-chain learner on open cases."""
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.independent import read,expected,require
from TimeLearner.limits.areas import table
from TimeLearner.limits.labelled_reader import verify,properties
from TimeLearner.limits.fork_probe import curve


def replay(program,*args):
    subprocess.run([sys.executable,'-B',Path(__file__).with_name(program+'.py'),*args],check=True)


def audit(root,dest):
    allocation=read(root/'cases.json')
    controls=[]
    isolated=[]
    trained=[]
    trials=[]
    for tag,node in [('07',11),('09',17)]:
        base=root/('n'+str(node))
        src=base/'replay'/('L'+tag+'DT2')
        fit=verify(src)
        for folder,split,join in [('pilot14','site',1),('inner14','site',51 if tag=='07' else 12),
                                  ('distal14','length',52 if tag=='07' else 13),('soma15','site',0)]:
            out=base/(folder+'-L'+tag)
            replay('fork_probe',src,out,fit['binary'],'--grid',root/'open_grid.json',
                   '--split',split,'--join',str(join))
            for row in read(out/'results.json'):
                controls.append(dict(source=fit['name'],test=folder,**row))
        out=base/('paths-L'+tag)
        replay('isolate_paths',src,out,fit['binary'])
        for row in read(out/'results.json'):
            isolated.append(dict(source=fit['name'],**row))
        spec,arm,_=allocation['L'+tag+'DT3']
        for topology in ['chain','fork','soma']:
            worker=12 if topology=='chain' else node
            base2=root/('n'+str(worker))/'native14'
            name=topology+tag
            training=base2/name
            fit=verify(training)
            require(fit['target']==spec['target'] and fit['success'],'training or target')
            job=expected(spec,arm)
            if topology!='chain':
                job['calibration']['topology']=topology
            require(dict(job,node=worker,binary=fit['binary'])==read(training/'job.json'),'assignment')
            evidence=json.loads(properties(training/'project')['PacketEvidence'])
            req=evidence['request']
            group=dict(case='L'+tag,topology=topology)
            worst=0.
            for j,step in enumerate(evidence['passes']):
                p=step['request']
                for obs in step['observations']:
                    v=curve(obs['source'],p,p['site'],int(topology=='fork'),topology!='chain')
                    worst=max(worst,abs(max(v[:520])-obs['early']),abs(max(v[520:1021])-obs['late']),
                              abs(max(v[1021:])-obs['tail']))
                trials.append(dict(**group,step=j,purpose=step['purpose'],site=p['site'],length=p['length'],
                                   tip=p['tip'],score=step['score'],selected=evidence['selected']==j))
            require(worst<1e-10,'per-step transfer')
            replay('reopen_pair',training,base2/('cold-'+name),fit['binary'])
            maps=base2/('map-'+name)
            confirm=base2/('confirm-'+name)
            replay('fixed_grid',training,maps)
            replay('grid_probe',training,maps,confirm)
            s=read(maps/'summary.json')
            use=read(training/'project/usage.json')
            trained.append(dict(**group,node=worker,site=req['site'],length=req['length'],tip=req['tip'],
                passes=len(evidence['passes']),presentations=evidence['presentations'],
                windows=fit['windows'],cpu=use['cpu'],wall=fit['wall'],train_error=worst,
                threshold=s['threshold'],low=s['low'],high=s['high'],width=s['high']-s['low'],
                rejection=s['threshold']-s['low'],acceptance=s['high']-s['threshold'],
                fixed_margin=s['fixed_margin'],grid_error=s['max_error'],physical=len(list(confirm.glob('*/result.json'))),
                positive=s['positive'],negative=s['negative'],**s['counts'],signal=fit['signal'],
                model=fit['model'],binary=fit['binary']))
    require(len({t['binary'] for t in trained})==1 and len(controls)==96 and len(isolated)==30,'coverage')
    dest.mkdir()
    for name,rows in [('controls',controls),('paths',isolated),('learning',trained),('steps',trials)]:
        table(dest/(name+'.csv'),rows)
        print(name,len(rows))


if __name__=='__main__':
    audit(*map(Path,sys.argv[1:]))
