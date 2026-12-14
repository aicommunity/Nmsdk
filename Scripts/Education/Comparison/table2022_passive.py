"""Passive response by integrating factors and explicit convolution, time in ms."""
from table2022_results import *
import math

def passive(k,ksi,order):
    # For q = 1 + R G, dz/dt = q(q-1)/10 - q^2 z/10 in the stimulated channel.
    # z is the negative ionic contribution relative to its resting value -1.
    nodes,weights=np.polynomial.legendre.leggauss(order)
    nodes=(nodes+1)/2
    weights=weights/2
    h=1/32
    v=np.array([1.,1.,1.,1.])*np.exp(-50)
    for i in range(1,4):
        v[i]=sum(50**j/math.factorial(j) for j in range(i+1))*v[0]
    trace=[]
    for start,stop,tau,poly in [(0,1,1,np.array([1.,-1.])),(1,100,5,np.array([0.,-np.expm1(-1.)]))]:
        # rho(s) = poly[0] + poly[1] exp(-s/tau), s reset at the falling edge.
        if ksi:poly=4*(np.r_[poly,0]-np.convolve(poly,poly))
        q=poly*k/2
        q[0]+=1
        sq=np.convolve(q,q)
        ticks=np.arange(0,stop-start,h)
        def primitive(t):
            r=sq[0]*t
            for i,c in enumerate(sq[1:],1):
                r=r-c*tau/i*np.expm1(-i*t/tau)
            return r/10
        end=h*np.r_[nodes,1.][None,:]
        point=ticks[:,None]+end
        sub=ticks[:,None,None]+end[:,:,None]*nodes
        a=np.polynomial.polynomial.polyval(np.exp(-sub/tau),q)
        decay=np.exp(primitive(ticks)[:,None]-primitive(point))
        source=(np.exp(primitive(sub)-primitive(point)[:,:,None])*a*(a-1)*weights).sum(axis=2)*end/10
        x=h/10
        transition=np.array([[np.exp(-x)*(x**(i-j)/math.factorial(i-j) if i>=j else 0)
                              for j in range(1,4)] for i in range(1,4)])
        kernels=np.array([weights*x*np.exp(-x*(1-nodes))*(x*(1-nodes))**i/math.factorial(i)
                          for i in range(3)])
        for coef,add in zip(decay,source):
            first=coef*v[0]+add
            v[1:]=transition@v[1:]+kernels@first[:-1]
            v[0]=first[-1]
            trace.append(v.copy())
    return np.array(trace)

def check():
    data=matlab()
    results=[]
    analytic={}
    raw={}
    for b in batches:
        group=b['group']
        if group[:4] not in ('Fig6','Fig7'):continue
        with np.load(dest/'Cpp'/f'{group}-32000.npz') as src:cpp=dict(src)
        for profile,c in cases(b):
            tag=c['id']
            k=c['Nsyn']
            ns,nd=c['Ns'],c['Nd']
            t,u,ev=sim_case(data,group,c,profile)
            assert not ev.size
            times=np.arange(1,3201)/32.
            def voltage(order):
                key=profile,k,order
                if key not in analytic:analytic[key]=passive(k,profile=='C3',order)
                # Positive contribution and undriven soma transients from zero start.
                z=(500+times)/10
                cascade=np.exp(-z)*sum(z**i/math.factorial(i) for i in range(nd+1))
                return -.07+(analytic[key][:,nd]-.93*cascade+.07*(ns-1)*np.exp(-z))/ns
            x=voltage(8)
            raw[group+'_'+profile+'_'+tag]=x
            signals=dict(cpp_case(cpp,32000,c,profile))
            def err(v):return max(abs(x-v))
            results.append([profile,group,tag,x.max(),times[x.argmax()],err(voltage(4)),err(np.interp(times,t,u)),
                            *[err(signals[impl][1][-3200:]) for impl in ['Article','Bio','BioMidpoint','Bio2','Bio2Midpoint']]])
    assert len(results)==len(raw)==52
    np.savez_compressed(dest/'Passive.npz',**raw)
    table(result+'/Passive','profile group case peak_au time_ms quadrature_au matlab_au reference_au bio_au midpoint_au bio2_au midpoint2_au',results)
    for profile in ['C2','C3']:
        print(profile,np.max([row[5:] for row in results if row[0]==profile],axis=0))
if __name__=='__main__':check()
