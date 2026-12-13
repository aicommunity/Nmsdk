"""Validate original Simulink Ion System records and compare resistance selectors."""
import csv,gzip,hashlib,sys
from pathlib import Path
import numpy as np

base=Path(sys.argv[1])
out=Path('Docs/Audit/Neuron-Models-Comparison/Results/IonLibrary')
out.mkdir(parents=True,exist_ok=True)
params=np.loadtxt(base/'params.csv',delimiter=',')
assert params.shape==(22,7)
assert set(params[:,0])=={0,5e-8}
rows=[]
trace=[]
for index,(g,e,rm,c,fb,rf,threshold) in enumerate(params,1):
    p,q=[base/f'Ion{index}-{i}.csv' for i in (1,2)]
    assert p.read_bytes()==q.read_bytes()
    t,x=np.loadtxt(p,delimiter=',').T
    assert t[0]==0 and abs(t[-1]-.02)<1e-14 and x[0]==0 and np.all(np.diff(t)>0)
    assert (e,rm,c,rf,threshold)==(-1,1e7,1e-9,3e6,0)
    def solution(r):
        scale=1+g*r
        return (fb-e)*np.expm1(-scale**2*t/(r*c))/scale
    a,b=solution(rm),solution(rf)
    err_a=max(abs(x-a))
    err_b=max(abs(x-b))
    assert min(err_a,err_b)<2e-11 and max(err_a,err_b)>.01
    inferred=rf if err_b<err_a else rm
    assert inferred==(rf if fb>0 else rm)
    # Compare only the choice of R. Hold RestingResistance equal to Rm.
    native=rf if abs(fb)>=.001 else rm
    midpoint=rf if fb!=0 else rm
    rows.append([index,g,fb,threshold,inferred,native,midpoint,err_a,err_b,
                 max(abs(x-solution(native))),max(abs(x-solution(midpoint))),
                 x[-1],len(x),hashlib.sha256(p.read_bytes()).hexdigest()])
    trace.extend(zip([index]*len(t),t,x,a,b))
with (out/'Selection.csv').open('w',newline='') as f:
    csv.writer(f,lineterminator='\n').writerows([
        'id conductance feedback threshold inferred_R native_rule_R midpoint_rule_R err_Rm err_RFm native_rule_error midpoint_rule_error final_au samples sha256'.split(),*rows])
with (out/'Traces.csv.gz').open('wb') as f,gzip.GzipFile(fileobj=f,mode='wb',mtime=0) as stream:
    np.savetxt(stream,trace,delimiter=',',header='id,time_s,sim_au,Rm_au,RFm_au',comments='')
print(len(trace),max(min(r[7:9]) for r in rows),[sum(r[k]!=r[4] for r in rows) for k in (5,6)])
