"""Independent modal solution for a Dirichlet cable driven by measured synaptic input."""
from cable_time import names,chan,root,target,rates,lengths,table,np,props
import csv,math

def predict(p,drive,channel,carry):
    n=int(p['ModelMaxLength']/p['dx'])
    modes=np.arange(1,n)*np.pi/n
    dt=p['dt']
    tau=p['TauM']
    diffusion=np.pi*p['D']**2/(4*p['Ri']*p['Cm']*p['dx']**2)
    decay=1/tau+4*diffusion*np.sin(modes/2)**2
    count=round(p['ModelMaxTime']/dt) if carry else int(p['ModelMaxTime']/dt)
    if carry:assert abs(count*dt*p['TimeStep']-1)<1e-14
    projection=2/n*np.sin(modes)*np.sin((n-1)*modes)*diffusion/decay
    # Feedback changes the left boundary and the uniform leak source.
    basis=np.sin(np.outer(modes,np.arange(1,n)))
    leak=2/n*basis.sum(axis=1)*np.sin((n-1)*modes)/tau/decay
    def response(factor):
        state=np.zeros_like(factor)
        out=[]
        for x,b in zip(drive,channel-p['EL']):
            state=factor*state+(1-factor)*((x/p['Cm']+b)*projection+b*leak)
            out.append(p['EL']+sum(state))
            if not carry:state.fill(0)
        return np.array(out)
    return count,response((1-dt*decay)**count),response(np.exp(-decay*p['ModelMaxTime']))

def check():
    results=[]
    for version in ['before','reset','continuous']:
        with (root/target/(version+'-Runs.csv')).open(encoding='utf-8-sig') as f:logs=list(csv.DictReader(f))
        assert len(logs)==20
        for hz in rates:
            for length in lengths:
                runs=[r for r in logs if int(r['Hz'])==hz and float(r['length_m'])==length]
                assert [r['trial'] for r in runs]==['1','2'] and runs[0]['trace_sha256']==runs[1]['trace_sha256']
                def load(v):
                    with np.load(root/target/f'{v}-{hz}-{length:g}.npz') as raw:return dict(raw)
                a=load(version)
                ref=load('before')
                t=np.arange(hz*3//100)
                np.testing.assert_allclose(a['clock'][:,0],(t+1)/hz,rtol=0,atol=1e-14)
                assert np.array_equal(a['PGenerator.Output'][:,0],(t>=hz//200)&(t<6*hz//1000))
                for key,x in a.items():
                    if key.startswith(names[0]+'.'):assert np.array_equal(x,a[key.replace(names[0],names[1])])
                    if (version=='reset' and hz==2000) or not key.endswith(('ExcChannel.Output','.ModelMaxTime','.dt','.LTZone.Output','.SumChannelInput')):
                        assert np.array_equal(x,ref[key]),(key,version,hz)
                for name in names:
                    def col(k):return a[name+chan+'.'+k][:,0]
                    p={k:float(col(k)[0]) for k in props+['TimeStep']}
                    assert all(np.all(col(k)==v) for k,v in p.items())
                    assert p['TimeStep']==hz and p['ModelMaxTime']==1/(2000 if version=='before' else hz)
                    assert p['ModelMaxLength']==length and p['dx']==1e-5 and p['D']==2e-5
                    assert p['Cm']==250e-12 and p['Rm']==1000 and p['Ri']==1e5 and p['EL']==-.07
                    assert math.isclose(p['TauM'],p['Rm']*p['Cm']/(np.pi*p['D']),rel_tol=1e-14)
                    assert set(col('SumChannelInput'))<={p['EL'],-.77}
                    spike=a[name+'.LTZone.Output'][:,0]
                    assert set(spike)<={0.,1.}
                    np.testing.assert_array_equal(col('SumChannelInput'),p['EL']-.7*np.r_[0,spike[:-1]])
                    edges=np.flatnonzero(np.diff(np.r_[0,spike])>0)
                    assert len(edges)==int(length==3e-5 or version=='continuous')
                    drive=col('SumSynapticInput')
                    assert np.array_equal(drive,np.r_[0,a[name+'.Soma1.ExcSynapse1.Output'][:-1,0]])
                    count,pred,exact=predict(p,drive,col('SumChannelInput'),version=='continuous')
                    out=col('Output')
                    error=np.max(abs(pred-out))
                    if hz==32000 and length==2e-4 and version=='reset':
                        assert count==15 and np.max(abs(out-p['EL']))<1e-14
                    assert error<1e-12,(version,hz,length,error)
                    results.append([version,hz,name,length,p['ModelMaxTime'],p['dt'],count,count*p['dt'],
                                    max(out),int(out.argmax()),len(edges),int(edges[0]) if edges.size else '',error,max(abs(exact-out)),max(abs(out-ref[name+chan+'.Output'][:,0]))])
    return results

if __name__=='__main__':
    data=check()
    table(target+'/Comparison','variant Hz cell length_m interval_s dt_s steps integrated_s peak_au peak_tick spikes first_tick modal_error_au exact_time_error_au change_au',data)
    print(len(data),max(r[-3] for r in data))
