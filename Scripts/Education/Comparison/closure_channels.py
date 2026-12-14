"""Independent check of single-cell integration with all relay edges held fixed.

For y' + a(t)y = b(t) use an integrating factor and Gaussian quadrature.
Partition on the measured network events, each feedback edge and all zeros
of clipped synaptic conductance. No model or timestep is fitted to output.
"""
from closure_analysis import source,rates,table,cells,decode,sample,checksum,np,Path,report
from forced_conductance import law
from math import exp,log

def synapse(times,k):
    start=np.r_[0.,times]
    u=np.arange(len(start))%2
    tau=np.where(u,.001,.01)
    x=[0.];cuts=[]
    for j,(a,b) in enumerate(zip(start,np.r_[times,1.])):
        y=u[j]+(x[-1]-u[j])*exp((a-b)/tau[j])
        if (x[-1]-1/k)*(y-1/k)<0:
            cuts.append(a+tau[j]*log((x[-1]-u[j])/(1/k-u[j])))
        x.append(y)
    x=np.array(x[:-1])
    def at(t):
        j=np.searchsorted(start,t,side='right')-1
        z=k*(u[j]+(x[j]-u[j])*np.exp((start[j]-t)/tau[j]))
        return 4.e-8*np.maximum(z*(1.-z),0.)
    return at,np.array(cuts)

class Mesh:
    def __init__(self,hz,points,order):
        grid=np.arange(hz+1)/hz
        self.t=np.unique(np.r_[grid,points])
        h=np.diff(self.t)
        self.h=h[:,None]
        self.center=self.t[:-1]+.5*h
        self.tick=np.searchsorted(grid,self.center,side='right')-1
        self.grid=np.searchsorted(self.t,grid)
        z,w=np.polynomial.legendre.leggauss(order)
        self.nodes=self.t[:-1,None]+self.h*((z+1)*.5)
        self.weights=w*.5
        # Integrate each Lagrange basis function to the internal nodes.
        # The Legendre expansion avoids solving a monomial Vandermonde system.
        leg=np.polynomial.legendre
        prim=np.array([leg.legval(z,leg.legint(coef,lbnd=-1)) for coef in np.eye(order)])
        self.Q=(prim.T*(2*np.arange(order)+1)/4)@leg.legvander(z,order-1).T*w
        assert np.max(abs(self.Q.sum(axis=1)-(z+1)*.5))<1e-14

    def solve(self,a,b):
        # x(0)=0. Reconstruct the solution at both interval ends and all inner nodes.
        h=self.h
        aa=np.broadcast_to(a,self.nodes.shape)
        full=np.cumsum(h[:,0]*(aa@self.weights))
        assert full[-1]<300
        left=np.r_[0.,full[:-1]]
        local=h*(aa@self.Q.T)
        drive=b*np.exp(local)
        increment=h[:,0]*(drive@self.weights)
        end=np.r_[0.,np.cumsum(np.exp(left)*increment)*np.exp(-full)]
        inside=(end[:-1,None]+h*(drive@self.Q.T))*np.exp(-local)
        return end,inside


def train(q,cell,hz):
    a,b=decode(sample(q,cell),hz)
    out=np.empty(len(a)+len(b))
    out[::2]=a;out[1::2]=b
    return out

def compute(q,hz,key,method,n):
    motor=key=='Motor'
    spikes=train(q,key,hz)
    other=train(q,'Renshaw' if motor else 'Motor',hz)
    external=np.flatnonzero(np.diff(q['PGenerator.Output'][:,0],prepend=0.))/hz
    assert len(external)==86
    ext,extzeros=synapse(external,.2)
    assert not len(extzeros)
    incoming,zeros=synapse(other,2.)
    mesh=Mesh(hz,np.r_[spikes,other,external,zeros],n)
    tick=mesh.tick
    fired=(np.searchsorted(spikes,mesh.center)%2)[:,None]
    fb=fired*(1. if motor else 1.7)
    r=np.where(fired,1.e8,1.e7)
    middle,average,_,_=law(other,hz,2.)
    held=middle if method=='middle-loop' else average
    extmid=ext((np.arange(hz)+.5)/hz)
    if motor:
        assert np.max(abs(extmid-q['NMotor.Dendrite1_3.ExcSynapse1.Output'][:,0]))<1e-18
        assert np.max(abs(held-q['NMotor.Dendrite1_3.InhSynapse1.Output'][:,0]))<1e-18
    zero=0.
    def channel(drive,g,soma):
        resistance=r if soma else 1.e7
        scale=1.+resistance*g
        rate=scale/(resistance*1.e-9)
        return mesh.solve(rate*scale,(drive-(fb if soma else 0.))*rate)
    points=np.unique(np.r_[mesh.grid,np.searchsorted(mesh.t,spikes)])
    def step(v,soma):
        x=v[mesh.grid]
        if not soma:return .5*(x[tick]+x[tick+1])[:,None]
        # At a soma switch the native channel interpolates the upstream drive
        # at the middle of each fragment of this tick.
        ts=mesh.t[points]
        centers=.5*(ts[1:]+ts[:-1])
        values=np.interp(centers,mesh.t[mesh.grid],x)
        return values[np.searchsorted(ts,mesh.center)-1,None]
    # Background body segments have no synapses.
    static=[channel(d,zero,True) for d in (-1.,1.)] if motor else []
    dynamic=incoming(mesh.nodes)
    external_g=ext(mesh.nodes) if motor else zero
    observed={};predicted={}
    for mode in ('continuous','external','held','chain','linear'):
        # Replace factors in causal order. Keep the same exact switching times throughout.
        if mode!='linear':
            g=dynamic if mode in ('continuous','external') else held[tick,None]
            gx=external_g if mode=='continuous' else extmid[tick,None]
            body=[]
            for typ,d,syn in [('Exc',-1.,gx if motor else g),('Inh',1.,g if motor else zero)]:
                if motor:
                    x,xi=channel(d,syn,False)
                    prefix='NMotor.Dendrite1_3.'+typ+'Channel.Output'
                    observed[prefix]=q[prefix][:,0]
                    predicted[mode,prefix]=x[mesh.grid[1:]]
                    for seg in (2,1,0):
                        drive=step(x,seg==0) if mode=='chain' else xi
                        x,xi=channel(drive,zero,seg==0)
                        if seg==0:break
                else:x,xi=channel(d,syn,True)
                prefix='N'+key+'.Soma1.'+typ+'Channel.Output'
                observed[prefix]=q[prefix][:,0]
                predicted[mode,prefix]=x[mesh.grid[1:]]
                body.append((x,xi))
            body_end,body_inside=[sum(w[j] for w in body+[v for v in static for _ in range(2)])/(3 if motor else 1)
                                  for j in (0,1)]
        if mode=='linear':
            # The relay only uses grid endpoints and its own switching times.
            drive=np.interp(mesh.nodes,mesh.t[points],body_end[points])
        else:drive=body_inside
        pot,_=mesh.solve(200.,200.*drive)
        prefix='N'+key+'.LTZone.OutputPotential'
        observed[prefix]=q[prefix][:,0]
        predicted[mode,prefix]=pot[mesh.grid[1:]]
        predicted[mode,'relay']=pot[np.searchsorted(mesh.t,spikes)]
    observed['relay']=np.where(np.arange(len(spikes))%2,0.,.001)
    return observed,predicted,spikes

def audit(hz,method,key,dest,orders=(4,6)):
    path,expected=source(hz,method)
    with np.load(path) as a:q=dict(a)
    assert checksum(q)==expected
    actual,low,t=compute(q,hz,key,method,orders[0])
    _,high,_=compute(q,hz,key,method,orders[1])
    results=[];edges=[];signals={'switches_s':t,'tick_s':(np.arange(hz)+1)/hz}
    assert abs(q['clock'][-1,0]-hz*(1000000//hz)*1.e-6)<1.e-12
    assert np.array_equal(q['tick'][:,0],np.arange(hz))
    for label,y in actual.items():
        modes=[k for k,l in high if l==label]
        delta=max(np.max(abs(low[k,label]-high[k,label])) for k in modes)
        err=np.max(abs(high[modes[-1],label]-y))
        assert delta<1e-12 and err<5e-11,(key,label,err,delta)
        prior=None
        signals['measured-'+label]=y
        for mode in modes:
            x=high[mode,label]
            signals[mode+'-'+label]=x
            d=x-y
            diff=np.flatnonzero(abs(d)>1e-10)
            peak=np.argmax(abs(d))
            stamp=t if label=='relay' else signals['tick_s']
            change=x-prior if prior is not None else None
            results.append([hz,method,key,label,mode,len(y),np.max(abs(d)),np.sqrt(np.mean(d*d)),
                            stamp[peak],stamp[diff[0]] if len(diff) else '',
                            np.max(abs(change)) if prior is not None else '',
                            np.sqrt(np.mean(change*change)) if prior is not None else '',
                            np.max(abs(x-low[mode,label]))])
            prior=x
            if label=='relay':
                edges.extend([[hz,method,key,mode,i+1,int(i%2==0),ts,y[i],x[i],d[i]] for i,ts in enumerate(t)])
        if label=='relay':
            print(hz,method,key,'residual',*[f'{np.max(abs(high[k,label]-y)):.4g}' for k in modes],flush=True)
    file=dest/f'{hz}-{method}-{key}.npz'
    np.savez_compressed(file,**signals)
    with np.load(file) as data:assert checksum(data)==checksum(signals)
    return results,edges,[hz,method,key,len(signals),q['clock'][-1,0],expected,checksum(signals),file.name]

def audit_all(dest):
    dest.mkdir(exist_ok=False,parents=True)
    results=[];events=[];inputs=[]
    for hz in rates:
        for mode in ('middle-loop','mean-loop'):
            for key in cells:
                r,e,b=audit(hz,mode,key,dest)
                results.extend(r);events.extend(e);inputs.append(b)
    prefix=report+'/Channels/'
    table(prefix+'Comparison','Hz schedule cell output variant samples max_au rms_au at_max_s first_over_1em10_s change_max_au change_rms_au quadrature_gap_au',results)
    table(prefix+'Thresholds','Hz schedule cell variant index high t_s threshold_au predicted_au residual_au',events)
    table(prefix+'Arrays','Hz schedule cell arrays clock_end_s source_sha256 check_sha256 file',inputs)

if __name__=='__main__':
    import sys
    audit_all(Path(sys.argv[1]))
