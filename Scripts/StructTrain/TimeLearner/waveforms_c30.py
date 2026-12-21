"""Direct pairwise checks of stored NeuroModeler waveforms."""
from pathlib import Path
import json,sys
from itertools import chain
from .compare_c16 import windows
from .packet_family_study import PHASES,read,require


def series(folder,m):
    r=read(folder/m/'training.json')
    phases=['train']
    if not r['error']:
        require(read(folder/m/'result.json')['complete'],'recognition incomplete')
        phases.extend(PHASES)
    return chain.from_iterable(windows(folder/m/(m+'-'+p)) for p in phases)


def compare(folder,a,b):
    if (folder/a/'result.json').exists():
        x,y=(read(folder/m/'result.json')['classified'] for m in (a,b))
        require([z['ticks'] for z in x]==[z['ticks'] for z in y] and len(x)==33,'panel')
    else:
        z,w=(read(folder/m/'training.json')['pair'] for m in (a,b))
        require(z['control']==w['control'],'training comparison')
    same=[r==s for r,s in zip(series(folder,a),series(folder,b),strict=True)]
    require(len(same)==(85 if (folder/a/'result.json').exists() else 2),'length')
    return dict(equal=sum(same),total=len(same))


def verify(folder):
    pairs=[('A-S',m) for m in ('A-RC','A-full','A-coupled')]
    pairs.append(('D-S','D-fixed'))
    for m in ('D-RC','D-full'):
        if (folder/m/'result.json').exists() and (folder/'D-staged/result.json').exists():
            pairs.append((m,'D-staged'))
    return {a+' vs '+b:compare(folder,a,b) for a,b in pairs}


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),indent=2,sort_keys=True))
