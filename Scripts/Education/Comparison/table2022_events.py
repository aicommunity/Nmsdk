"""Independent event control. Use integrating factors, passive convolution and scalar feedback."""
import math
from table2022_passive import passive
from table2022_results import *

def prestimulus(ns,nd,start):
    # Both ionic contributions enter at zero. With no synaptic input their sum is analytic.
    def baseline(t):
        k=t/10
        return -.07+.07*math.exp(-k)*(ns-1+sum(k**j/math.factorial(j) for j in range(nd+1)))/ns
    t=0.; w=0.; active=True
    count=1
    while t<start:
        steady=-4. if active else 0.
        def value(h):return steady+(w-steady)*math.exp(-h/10)
        def crosses(dt):
            u=baseline(t+dt)+value(dt)
            return u<=-.1 if active else u>=-.055
        h=min(.05,start-t)
        hit=crosses(h)
        if hit:h=bisect(h,crosses)
        w=value(h)
        t+=h
        if hit:
            active=not active
            if active:count+=1
    assert not active
    return count,w

def bisect(h,crosses):
    lo=0.
    for _ in range(37):
        mid=(lo+h)/2
        if crosses(mid):h=mid
        else:lo=mid
    return h

def direct(t,h,x,active,gain,ksi,iaf,nodes,weights):
    # q(s) is a polynomial in exp(-s/tau), with s measured from the nearest input edge.
    rising=t<1.
    k=1. if rising else .2
    fraction=math.exp(-t) if rising else -math.expm1(-1.)*math.exp(-(t-1)*.2)
    if ksi:g0,g1,g2=0.,4*fraction,-4*fraction*fraction
    elif rising:g0,g1,g2=1.,-fraction,0.
    else:g0,g1,g2=0.,fraction,0.
    if iaf:
        # Exact response of the leaky integrator to each exponential forcing term.
        decay=math.exp(-h/10)
        return x*decay+.014*sum(g*(math.exp(-j*k*h)-decay)/(.1-j*k)
                                 for j,g in enumerate((g0,g1,g2)))
    a,b,c=1+gain*g0/2,gain*g1/2,gain*g2/2
    q2=(a*a,2*a*b,2*a*c+b*b,2*b*c,c*c)
    def exponent(v):
        return .1*(q2[0]*v-sum(q2[j]*math.expm1(-j*k*v)/(j*k) for j in range(1,5)))
    final=exponent(h)
    integral=0.
    for node,weight in zip(nodes,weights):
        s=node*h
        z=math.exp(-k*s)
        q=a+z*(b+z*c)
        integral+=weight*math.exp(exponent(s)-final)*q*(q-1-2*active)
    return math.exp(-final)*x+.1*h*integral

def voltage(c,flag,chain,order):
    ns,nd=c['Ns'],c['Nd']
    iaf=c['Mode']==2
    start=c['stimulus']['start']*1000
    pre,w=(0,0.) if iaf else prestimulus(ns,nd,start)
    # For Nd=0 split the driven and remaining contributions at stimulus onset.
    initial=math.exp(-start/10)
    if iaf:x=-.03*initial
    elif not nd:
        x=initial+w/2
        w=.07*initial+w-x/ns
    else:x=0.
    active=False
    spikes=[];out=[]
    nodes,weights=np.polynomial.legendre.leggauss(order)
    nodes=((nodes+1)/2).tolist();weights=(weights/2).tolist()
    h=1/32
    for i in range(3200):
        t=i*h
        stop=t+h
        if nd:
            # Cubic Hermite interpolation of the passive chain between adjacent clock samples.
            z0=chain[i-1,nd] if i else sum(50**j/math.factorial(j) for j in range(nd+1))*initial
            z1=chain[i,nd]
            d0=h*(chain[i-1,nd-1]-z0)/10 if i else -h*initial*50**nd/math.factorial(nd)/10
            d1=h*(chain[i,nd-1]-z1)/10
        def step(dt):
            if iaf:
                xx=direct(t,dt,x,False,1,flag,True,nodes,weights)
                return xx,0.,-.07+xx
            steady=-(4 if nd else 4-2/ns)*active
            ww=steady+(w-steady)*math.exp(-dt/10)
            if nd:
                f=(t+dt-i*h)/h
                u=z0+(d0+((3*(z1-z0)-2*d0-d1)+(2*(z0-z1)+d0+d1)*f)*f)*f
                z=(start+t+dt)/10
                rest=math.exp(-z)*(.07*(ns-1)-.93*sum(z**j/math.factorial(j) for j in range(nd+1)))
                return 0.,ww,-.07+ww+(u+rest)/ns
            xx=direct(t,dt,x,active,c['Gain'],flag,False,nodes,weights)
            return xx,ww,-.07+ww+xx/ns
        def crosses(dt):
            u=step(dt)[2]
            return u<=-.1 if active else u>=-.055
        while t<stop:
            limit=stop-t
            hit=crosses(limit)
            dt=bisect(limit,crosses) if hit else limit
            x,w,u=step(dt)
            t+=dt
            if hit:
                if not active:spikes.append(t)
                if iaf:x=-.03;u=-.1
                else:active=not active
        out.append(u)
    return pre,np.array(spikes),np.array(out)

def check():
    mat=matlab()
    results=[]
    caches={}
    raw={}
    for b in batches:
        group=b['group']
        if not (group.startswith('Fig8') or group=='Fig5'):continue
        with np.load(dest/'Cpp'/f'{group}-32000.npz') as f:a=dict(f)
        for profile,c in cases(b):
            flag=profile.startswith('C3')
            def solve(order):
                key=flag,order
                if key not in caches:caches[key]=passive(1,flag,order)
                return voltage(c,flag,caches[key],order)
            pre,ev,y=solve(8)
            pre4,ev4,y4=solve(4)
            assert pre==pre4 and len(ev)==len(ev4)
            key=group+'_'+profile+'_'+c['id']
            raw[key+'_potential']=y
            raw[key+'_events_ms']=ev
            for impl,z in [('MATLAB',sim_case(mat,group,c,profile)),*cpp_case(a,32000,c,profile)]:
                t,u,e=z
                response=e[(e>=-1e-8)&(e<=100+1e-8)]
                delay=max(abs(response-ev)) if len(response)==len(ev) else None
                delta=abs(y-np.interp(np.arange(1,3201)/32,t,u))
                results.append([profile,group,c['id'],impl,pre,int(sum(e< -1e-8)),len(ev),len(response),
                                ev[0],response[0] if len(response) else None,delay,max(delta),
                                max(abs(ev-ev4)),max(abs(y-y4))])
    np.savez_compressed(dest/'Independent.npz',**raw)
    table(result+'/Events','profile group case implementation pre_python pre_other count_python count_other first_python_ms first_other_ms max_event_gap_ms max_gap_au quadrature_ms quadrature_au',results)
    for impl in ['MATLAB','Article','BioMidpoint','Bio2Midpoint']:
        x=[r for r in results if r[3]==impl]
        print(impl,len(x),sum(r[4]==r[5] and r[6]==r[7] for r in x),max(r[-4] for r in x if r[-4]!=None),max(r[-2] for r in x))
if __name__=='__main__':check()
