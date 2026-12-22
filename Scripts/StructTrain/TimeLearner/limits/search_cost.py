"""Audit time comparisons made on the same servers with isolated subprocess accounting."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.search_fit import decision,read,sha,require
from TimeLearner.limits.labelled_reader import verify
from TimeLearner.limits.areas import table


def work(path):
    for spec,a,arms in read(path):
        for mode in arms:
            k=spec['name']+a+'-'+mode
            name=Path(k)
            prior=Path('G'+k[1:])
            d=decision(spec,a,mode)
            require(d==read(Path(k+'.frozen')) and d['state']=='model','invalid pair')
            f=verify(name)
            old=verify(prior)
            require(all(old[x]==f[x] for x in ('signal','measurement','model','threshold','observations')),
                    'non-reproducible result')
            u=read(name/'project/usage.json')
            yield dict(name=k,source=prior.name,node=u['node'],cpu=u['cpu'],wall=u['wall'],signal=f['signal'],
                       model=f['model'],threshold=f['threshold'],graph=d['graph'],other_node=old['node'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dest',type=Path)
    p.add_argument('tasks',type=Path,nargs='+')
    a=p.parse_args()
    table(a.dest,[r for path in a.tasks for r in work(path)])
