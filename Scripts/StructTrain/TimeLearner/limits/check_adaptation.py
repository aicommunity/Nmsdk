"""Audit open single-chain search and teacher extensions using recorded signals."""
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.areas import table
from TimeLearner.limits.independent import read, require
from TimeLearner.limits.repeat_open import observe, verify, properties
from TimeLearner.limits.edge_calibration import augment


def reconstruct(root):
    records, paths, maps = [], [], []
    for phase in ('moves','calibration','corner'):
        cases = read(root/'cases.json')
        if phase != 'moves':
            cases = json.loads(json.dumps(dict(augment(cases,phase=='corner'))))
        for node in [4,11,12,17]:
            base = root/('n'+str(node))
            directory = base/phase
            if phase != 'moves' and directory.exists():
                require(read(directory/'calibrated.json')==cases,'altered teacher panel')
            for report in sorted(directory.glob('L*.repeat.json')):
                name = report.name.split('.')[0]
                spec,arm,ref = cases[name]
                saved = read(report)
                path = directory/name
                row = observe(path,spec,arm,node,saved['binary'])
                fields = ('state','windows','signal','model','graph','threshold')
                diff = [k for k in fields if row.get(k)!=ref.get(k)]
                require(saved==dict(row,differences=diff),'changed report '+name)
                fit = verify(path)
                require(fit['target']==spec['target'],'wrong assessment target')
                ev = json.loads(properties(path/'project')['PacketEvidence'])
                req = ev['request']
                m = fit['measurement']
                key = dict(phase=phase,case=name,node=node)
                passes = ev.get('passes',[])
                records.append(dict(**key,state=row['state'],original=ref['state'],
                    changes=','.join(diff),windows=row['windows'],passes=len(passes),
                    site=req.get('site'),length=req.get('length'),tip=req.get('tip'),
                    low=m['low'],high=m['high'],gap=m['high']-m['low'],threshold=fit['threshold'],
                    weak=fit['weak'],limiter=fit['limiter'],cpu=row['cpu'],wall=row['wall'],
                    signal=row['signal'],model=row['model'],binary=row['binary']))
                for i,p in enumerate(passes):
                    q = p['request']
                    paths.append(dict(**key,step=i,purpose=p['purpose'],site=q.get('site'),
                                      length=q.get('length'),tip=q.get('tip'),score=p['score'],
                                      selected=req==q))
                folder = base/('map-'+phase+'-'+name)
                if not folder.exists():
                    continue
                dest = base/('confirm-'+phase+'-'+name)
                for script,args in [('fixed_grid.py',[path,folder]),('grid_probe.py',[path,folder,dest])]:
                    subprocess.run([sys.executable,'-B',Path(__file__).with_name(script),*args],check=True)
                s = read(folder/'summary.json')
                require(s['model']==row['model'] and s['threshold']==fit['threshold'],'different model')
                maps.append(dict(**key,threshold=s['threshold'],low=s['low'],high=s['high'],
                    margin=s['fixed_margin'],max_error=s['max_error'],physical=len(list(dest.glob('*/result.json'))),
                    positive=s['positive'],negative=s['negative'],**s['counts']))
    for phase,n in [('moves',7),('calibration',8),('corner',2)]:
        names = [r['case'] for r in records if r['phase']==phase]
        require(len(names)==len(set(names))==n,phase+' coverage')
    require(len(maps)==8 and all(m['physical']>0 for m in maps),'incomplete validation')
    return records,paths,maps


if __name__=='__main__':
    root,dest = map(Path,sys.argv[1:])
    records,paths,maps = reconstruct(root)
    dest.mkdir()
    for name,rows in [('cases',records),('passes',paths),('maps',maps)]:
        table(dest/(name+'.csv'),rows)
        print(name,len(rows))
