"""High-precision check of the N05 Renshaw cell with a prescribed motor train.

This is not a third C++ neuron or a Simulink run. Driven, single soma only.
All operations after input conversion use Decimal. Time is in seconds.
"""
from decimal import Decimal as D, localcontext
import gzip,csv,hashlib,time
from open_response import (read_rows,folder,directory,group,block,dest,key,stats,table,np,Path,sys,assess)
from open_report import read_output
from frame_results import write_spikes

zero=D(0);one=D(1);half=D('.5')
def motor(tolerance,binary):
    series=key+('-tol'+str(tolerance) if tolerance!=7 else '')
    prefix={7:'Scale',9:'Precision',11:'Open35'}[tolerance]
    source,=[p['key'] for p in read_rows(dest/'Ports/016/ports.csv')
             if p['block'].partition('/')[2].strip()=='Size3 Cell' and p['port']=='1']
    rec,=[r for r in read_rows(dest/(prefix+'-Repeat.csv')) if r['signal']==source and r['series']==series]
    with gzip.open(dest/'Signals'/series/(source+'.csv.gz'),'rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==rec['first_sha256']==rec['second_sha256']
        f.seek(0)
        edges=[];level=0
        for line in f:
            t,x=line.decode().strip().split(',')
            x=D(x)
            assert x in (0,1)
            if x!=level:
                edges.append((D.from_float(float(t)) if binary else D(t),x))
                level=x
    assert len(edges) in (1255,1256) and all(t<u for (t,_),(u,_) in zip(edges,edges[1:]))
    return edges

def evaluate(p,x):
    val=p[-1]
    for q in reversed(p[:-1]):val=val*x+q
    return val

def simulate(edges,params,degree,cap,epsilon):
    p={k:D(str(v)) for k,v in params.items() if not isinstance(v,bool)}
    assert params['UsePresynapticInhibition'] and params['ZeroInitialChannels'] and params['UseGeneratorInertia']
    assert p['InhibitionCoeff']==2
    inputs=list(edges)+[(D('14.5'),zero)]
    t=rho=neg=pos=filt=low=zero
    high=False
    spikes=[];steps=cuts=halvings=0
    worst=zero
    for end,level in inputs:
        assert t<end
        tau=p['SecretionTC'] if low else p['DissociationTC']
        edge=None
        if (rho-half)*(low-half)<0:
            when=t+tau*((rho-low)/(half-low)).ln()
            if t<when<end:edge=when
        while t<end:
            # At the zero of the clipped parabola only one of its two
            # analytic branches may be used for a Taylor expansion.
            limit=edge if edge is not None else end
            active=rho<half or (rho==half and not low)
            R=p['FeedbackResistance'] if high else p['MembraneResistance']
            fb=p['FeedbackCoefficient'] if high else zero
            a=p['NegativeRestPotential']-fb
            b=p['PositiveRestPotential']-fb
            length=min(cap,limit-t)
            while True:
                assert length>epsilon
                H=length/(R*p['MembraneCapacity']);F=length/p['GeneratorTimeConstant']
                d=rho-low
                if active:
                    # S=1+R*g = c0+c1*exp(-u)+c2*exp(-2u), u=elapsed/tau.
                    k=8*R/p['SynapseResistance']
                    c0=one+k*low*(1-2*low)
                    c1=k*d*(1-4*low)
                    c2=-2*k*d*d
                    v=[c0+c1+c2]
                    vv=[v[0]*v[0]]
                    d1,d2,d3,d4=2*c0*c1,c1*c1+2*c0*c2,2*c1*c2,c2*c2
                    f=one;u=-length/tau
                    for i in range(1,degree):
                        f=f*u/i
                        v.append(f*(c1+c2*(2**i)))
                        vv.append(f*(d1+d2*(2**i)+d3*(3**i)+d4*(4**i)))
                A=[neg];B=[pos];Z=[filt]
                for i in range(degree):
                    slope=(a*v[i]-sum((vv[j]*A[i-j] for j in range(i+1)),zero)
                           if active else (a if i==0 else zero)-A[i])
                    A.append(H*slope/(i+1))
                    B.append(H*((b if i==0 else zero)-B[i])/(i+1))
                    Z.append(F*(A[i]+B[i]-Z[i])/(i+1))
                threshold=p['ThresholdOff'] if high else p['ThresholdOn']
                # Monotonicity or exclusion bound on the polynomial on [0,1].
                # Subdivide if an interior touch could be hidden by endpoints.
                dist=abs(Z[0]-threshold)
                change=sum(map(abs,Z[1:]),zero)
                if dist>change or abs(Z[1])>sum((j*abs(Z[j]) for j in range(2,len(Z))),zero):break
                length/=2;halvings+=1
            worst=max(worst,abs(A[-1]),abs(B[-1]),abs(Z[-1]))
            z=sum(Z,zero)
            switched=z<=threshold if high else z>=threshold
            if switched:
                l=zero;r=one
                while (r-l)*length>epsilon:
                    mid=(l+r)/2
                    probe=evaluate(Z,mid)
                    if (probe<=threshold if high else probe>=threshold):r=mid
                    else:l=mid
                length*=r
                neg,pos,filt=evaluate(A,r),evaluate(B,r),evaluate(Z,r)
                high=not high
            else:
                neg,pos,filt=sum(A,zero),sum(B,zero),z
            t+=length
            if abs(limit-t)<=epsilon:t=limit
            assert t<=limit
            rho=low+(rho-low)*(-length/tau).exp()
            if edge is not None and t==edge:
                edge=None;rho=half;cuts+=1
            if switched:spikes.append(t)
            steps+=1
        low=level
    assert t==D('14.5')
    return spikes,[steps,cuts,halvings,str(worst)]

def run(base):
    base.mkdir(exist_ok=True,parents=True)
    b=block()
    q=b['cases'][1]
    assert q['id']=='Renshaw' and (q['Ns'],q['Nd'],q['Nsyn'],q['Mode'],q['Gain'])==(1,0,1,0,1)
    results=[];data={};raw=[];summary=[]
    profiles=[('A',32,18,200,23),('B',40,23,125,30),('C',50,27,100,36)]
    for tol,kind,config in [(11,'text',p) for p in profiles]+[(t,k,profiles[1]) for t,k in [(11,'double'),(9,'text'),(7,'text')]]:
        tag,precision,order,us,digits=config
        uid=f'{tol}-{kind}-{tag}'
        edges=motor(tol,kind=='double')
        start=time.monotonic()
        with localcontext() as ctx:
            ctx.prec=precision
            series,details=simulate(edges,q['properties'],order,D(us)/1000000,D(10)**-digits)
        data[uid]=np.array([float(t) for t in series[::2]])
        payload=''.join(str(t)+'\n' for t in series).encode()
        raw.extend([[uid,i+1,int(i%2==0),str(t)] for i,t in enumerate(series)])
        results.append([uid,tol,kind,precision,order,us,digits,*details,len(data[uid]),hashlib.sha256(payload).hexdigest()])
        (base/(uid+'.txt')).write_bytes(payload)
        print(uid,details,len(data[uid]),round(time.monotonic()-start,1),flush=True)
    table(directory+'/Decimal','id RelTolExponent input digits order max_step_us root_digits steps cuts halvings max_last_term rises times_sha256',results)
    table(directory+'/Decimal-Edges','id index level time_s',raw)
    from open_response import inputs,rates
    sim=inputs()
    for ref,seq in data.items():
        if not ref.endswith('-B'):continue
        model='ode'+ref.split('-')[0]
        def compare(name,events):summary.append([ref,name,*assess(seq,events,.15,14.5)])
        compare(model,sim[model]['Renshaw'][0])
        if ref=='11-text-B':
            for other,x in data.items():
                if ref!=other:compare(other,x)
        for hz in rates if model=='ode11' else [128000]:
            result=read_output(gzip.decompress((base.parent/f'{model}-{hz}.txt.gz').read_bytes()),hz)[0]
            compare(str(hz),result['Renshaw'][0])
    table(directory+'/Decimal-Comparison','reference other '+stats,summary)
    for row in summary:print(*row[:4],row[10],row[11])
if __name__=='__main__':run(Path(sys.argv[1]))
