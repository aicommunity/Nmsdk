"""Second physical, non-inferential check for L01 on a clean worker after training was frozen."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import io
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.series_fit import require,verify,sha,read,write,command,record
from TimeLearner.limits.series_test import options,measurement
from TimeLearner.limits.transfer_trial import plain
from TimeLearner.limits.areas import table


def one(name,exe,loader):
    spec,arm=next((s,k) for s,k in read(Path('tasks.json')) if s['name']+k==name)
    original=Path(name)
    root=Path('rebuild-'+name)
    require(spec['nodes'][arm]==17 and read(Path(name+'.frozen'))==record(original,spec,arm),'parent')
    spec['nodes'][arm]=4
    if exe and not root.exists():
        with open(root.name+'.log','xb') as f:
            subprocess.run(command(spec,arm,exe,root),stdout=f,stderr=subprocess.STDOUT,check=True)
    data=record(root,spec,arm)
    parent=read(Path(name+'.frozen'))
    require(all(data[k]==parent[k] for k in ('graph','model','threshold','signal','windows')),
            'training differed')
    inputs=read(Path('grid')/name/'summary.json')['chosen']
    cases={'center':inputs['target']['ticks'],'limiter':inputs['strongest_negative']['ticks']}
    args=options(root.name,'recheck',exe,loader)
    _,responses=plain(args,lambda f:cases.items())
    paths=list((Path('grid')/('probe-'+name)).glob('*/result.json'))
    rows=[]
    for key,(item,v) in responses.items():
        ref,=[read(p) for p in paths if not p.parent.name.endswith('_measure') and
              read(p)['input']['ticks']==item['ticks']]
        require(ref['events']==item['events'] and ref['recording']==item['recording'],'changed response')
        rows.append(dict(source=name,case=key,inputs=' '.join(map(str,item['ticks'])),
                         events=' '.join(map(str,item['events'])),model=data['model'],
                         signal=data['signal'],recording=item['recording']))
    if arm[0]=='A':
        relative=Path('flow-'+name)
        source=read(relative/'mixed.json')
        flow=measurement(root.name,'flow',dict(seed=source['seed']),exe,loader)
        require(sha(relative/'mixed/Signals/trace.csv')==flow[0]['recording'] and
                all(read(relative/'mixed'/(p+'.json'))==
                    read(Path('flow-'+root.name)/'mixed'/(p+'.json')) for p in ('whole','embedded')),
                'different stream')
        rows.append(dict(source=name,case='stream',inputs=len(source['kept']),events=flow[0]['spikes'],
                         model=data['model'],signal=data['signal'],recording=flow[0]['recording']))
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('--exe',type=Path)
    p.add_argument('--loader',nargs=2,default=[])
    a=p.parse_args()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda name:one(name,a.exe,a.loader),['L01AT2','L01DT2']))
    table(a.out,[row for block in results for row in block])
    print('matched training, graphs, 4 isolated cases and 20 s continuous signal')
