"""Two existing training foils and their original targets, no calibration or test rows."""
from pathlib import Path
import json
from .common_temporal_allocation import training_controls
from .common_temporal_comparison import packet,require
rows=[]
for task in ('C23','C27'):
    q=json.loads((Path(task)/'D-S/D-S-train.json').read_bytes())
    require(q['train'] and not q['inputs'] and not q['model'],'fit')
    rows.append(tuple(q['target']))
a,b=rows
require(a[1]-b[1]==1 and b[2]-a[2]==48 and a[::3]==b[::3],'different contrast')
for task,(x,y) in zip(['C23','C27'],[(a,b),(b,a)]):
    z=(x[0],y[1],x[2],x[3])
    require(packet(z) in training_controls(x),'not a training row')
    print(task,*x)
    print(task+'-swap',*z)
