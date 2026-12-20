# D332. Maximise adjacent-sample difference under fixed margin constraints.
from scipy.optimize import linprog
from pathlib import Path
import numpy as np
rows=[x.split() for x in Path('D.txt').read_text().splitlines()]
v=np.array([list(map(float,x[2:])) for x in rows if x[0]=='linear'])
origin=v[0]
grad=(v[1:]-origin)/.1
state=[float(x) for x in rows[0][1:]]
m,d,r=state[5:8]
bounds=[(1000*(.98-m),1000*(1.02-m)),(1000*(.96-d),1000*(1.04-d)),(max(-20,1000*(r/86e6-1)),30)]
result=linprog(-grad[:,-1]*1.e8,A_ub=-grad[:,:9].T*1.e8,b_ub=origin[:9]*1.e8,bounds=bounds,method='highs')
assert result.success
a,b=[np.array(x[4:],float) for x in rows if x[0]=='parts']
print('difference',*(a-b),'sum',sum(a-b))
best=origin[-1]-result.fun/1.e8
print('adjacent',origin[-1],best)
print('optimizer',*result.x)
print('active inequalities',np.where(result.slack<1.e-6)[0].tolist())
if best>0:
    # One proposal just past the zero crossing. No second direction.
    step=result.x*((-origin[-1]+min(best/2,1.5e-7))/(best-origin[-1]))
    Path('proposal.txt').write_text(' '.join(map(str,step))+'\n')
