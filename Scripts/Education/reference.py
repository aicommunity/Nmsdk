"""Independent check in milliseconds, using analytic transmitter and RK4.
Run from SDK root. Graph ordinates are marker centres in the original PDF rasters.
"""
import math
import csv
import sys
from pathlib import Path
from projects import groups

def published(group,name,n,d,k):
    if group.startswith('Fig6'):
        y=[[70.5,291,376,424],[372,482,525,551],[472,545,574,593],[523,577,600,614]][n-1][d]
        return (218.8-y)/6.496
    if group.startswith('Fig7'):
        y=[644,539.5,444,362,294,237,186.5,145,113,83][k-1]
        return (560.5-y)/2.710
    if group.startswith('Fig8'):
        y=[[609,548,439,302.5],[600,504,342.5,141]][n-1][d]
        return (625.5-y)/20.16
    return (124.4-(98 if name=='IaF' else 87.5))/5.58-70

def simulate(case,dt=0.01,ksi=False):
    name,n,d,k,mode,gain=case
    # Positive deflection of the distal segment in mV, followed by d passive stages.
    # For Fig. 5 the two feedback paths are kept separate.
    v=[-30. if mode in (2,3) else 0.] + [0.]*(d+1)
    firing=False
    def potential(y):
        return -70 + y[d]/n + y[-1]
    def derivative(t,y):
        rho=1-math.exp(-t) if t<=1 else (1-math.exp(-1))*math.exp((1-t)/5)
        if ksi:rho=4*rho*(1-rho)
        if mode==2:
            return [(140*rho-y[0])/10,0.]
        a=0.5*k*gain*rho
        fb=2000 if firing else 0
        return [((1000-y[0])*a-y[0]-fb)*(1+a)/10] + [(y[i-1]-y[i])/10 for i in range(1,d+1)] + [(-fb-y[-1])/10]
    def step(t,h):
        def add(vec,factor):
            return [x+factor*b for x,b in zip(v,vec)]
        b=derivative(t,v)
        c=derivative(t+h/2,add(b,h/2))
        e=derivative(t+h/2,add(c,h/2))
        f=derivative(t+h,add(e,h))
        return [x+(a+2*b+2*c+d)*h/6 for x,a,b,c,d in zip(v,b,c,e,f)]
    if mode in (2,3):
        v[0]*=math.exp(-10)
    event=None
    peak=-1000
    for i in range(round(90/dt)):
        t=i*dt
        u=step(t,dt)
        if mode!=1 and ((not firing and potential(u)>=-55) or (firing and potential(u)<=-100)):
            left,right=0.,dt
            for _ in range(28):
                h=(left+right)/2
                if (potential(step(t,h))>=(-100 if firing else -55)) != firing:right=h
                else:left=h
            if mode==0:return t+right
            if event is None:event=t+right
            v=step(t,right)
            if mode==2:v[0]=-30.
            else:firing=not firing
            u=step(t+right,dt-right)
        v=u
        if mode==1 or (event is not None and t>5):
            peak=max(peak,potential(v))
    assert mode==1 or event is not None
    return peak

if __name__=='__main__':
    with Path(sys.argv[1]).open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['group','cell','unit','published_approx','independent','difference'])
        for group,cases in groups.items():
            for case in cases:
                ref=published(group,*case[:4])
                value=simulate(case)
                writer.writerow([group,case[0],'ms' if case[4]==0 else 'mV',round(ref,3),round(value,6),round(value-ref,3)])
