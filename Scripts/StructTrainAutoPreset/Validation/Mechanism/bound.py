"""Reference intervention using future information. Never a deployable method."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from metrics import work,graphs,shape
from run_matrix import run
for key in ['22','37','111']:
    s=shape(graphs(work/'III'/f'{key}-A-1')[1])
    d=[int(round(x[7])) for x in __import__('metrics').rows(work/'III'/f'{key}-C-1/recommend.csv')]
    n=[max(1,x-2) for x in s['S']]
    patch={'DendriteLength':' '.join(map(str,d)), 'NumSynapse':' '.join(map(str,n)),
           'InitialSomaPotential':'0.01578144118389202 '*4+'0'}
    r=run('Mechanism2',key,'A','near',patch=patch)
    assert shape(graphs(work/'Mechanism2'/f'{key}-A-near')[0])==dict(D=d,S=n)
