"""Audit effective g in each forced native cell using a separate piecewise Gaussian rule."""
from native_forced import (jobs,drive,Path,np,sys,digest,exe,checksum,table,report,
                           json)
from native import read
from math import exp,log

channels={'Motor':'NMotor.Dendrite1_3.InhSynapse1','Renshaw':'NRenshaw.Soma1.ExcSynapse1'}

def law(times,hz,k):
    # Reconstruct concentration from the preceding input event, never from a grid value.
    start=np.r_[0.,times]
    u=np.arange(len(start))%2
    tau=np.where(u,.001,.01)
    rho=[0.]
    cuts=[]
    for j,(a,b) in enumerate(zip(start,np.r_[times,1.])):
        x=rho[-1]
        y=u[j]+(x-u[j])*exp((a-b)/tau[j])
        if (x-1/k)*(y-1/k)<0:
            t=a+tau[j]*log((x-u[j])/(1/k-u[j]))
            assert a<t<b
            cuts.append(t)
        rho.append(y)
    rho=np.array(rho[:-1])
    def at(t):
        j=np.searchsorted(start,t,side='right')-1
        z=k*(u[j]+(rho[j]-u[j])*np.exp((start[j]-t)/tau[j]))
        return 4.e-8*np.maximum(z*(1.-z),0.)
    grid=np.arange(hz+1)/hz
    parts=np.unique(np.r_[grid,times,cuts])
    length=np.diff(parts)
    center=parts[:-1]+length*.5
    owner=(center*hz).astype(int)
    nodes,weights=np.polynomial.legendre.leggauss(12)
    total=sum(weight*at(center+node*.5*length) for node,weight in zip(nodes,weights))
    avg=np.bincount(owner,weights=.5*hz*length*total,minlength=hz)
    flags=np.zeros(hz,dtype=int)
    flags[(times*hz).astype(int)]|=1
    flags[(np.array(cuts)*hz).astype(int)]|=2
    return at((np.arange(hz)+.5)/hz),avg,flags,len(cuts)

def monitor(dest,src,main):
    runs=[];parts=[];effects=[]
    version=digest(exe)
    for batch,name,b,hz,events,waves in jobs(src):
        results={}
        for mode in ['middle','mean']:
            use=mode=='mean'
            path=dest/batch/str(hz)/mode
            marker=path/'checked.json'
            if marker.exists():
                with np.load(path/'states.npz') as data:q=dict(data)
            else:
                if path.exists():raise FileExistsError(path)
                q=drive(path,b,hz,waves['Renshaw'],forward=waves['Motor'],mean_return=use,mean_forward=use,monitor=True)
                np.savez_compressed(path/'states.npz',**q)
            with np.load(main/batch/str(hz)/mode/'1/states.npz') as raw:
                assert len(raw)==33 and set(q)-set(raw)=={channels['Renshaw']+'.Output'}
                assert all(np.array_equal(raw[key],q[key]) for key in raw)
            stamp=[batch,hz,mode,version,checksum(q),digest(path/'trace.tsv')]
            if marker.exists():assert stamp==json.loads(marker.read_text())
            else:marker.write_text(json.dumps(stamp))
            results[mode]=q
            for key,ident in channels.items():
                for fname in ['Model_00.xml','Parameters_00.xml']:
                    tree=read(path/fname)
                    node=tree.find('Model/Components/'+ident.replace('.','/Components/'))
                    for field,value in dict(Resistance=1e8,Weight=1,UsePresynapticInhibition=1,UseClippedInhibition=1,
                        SecretionTC=.001,DissociationTC=.01,UseMeanConductance=int(use),
                        InhibitionCoeff=b['return_ksi'] if key=='Motor' else 2).items():
                        assert float(node.findtext('Parameters/'+field))==value,(batch,ident,field)
        for key,ident in channels.items():
            presyn='Motor' if key=='Renshaw' else 'Renshaw'
            k=b['return_ksi'] if key=='Motor' else 2
            mid,avg,flags,ncut=law(events[presyn],hz,k)
            actual=[results[m][ident+'.Output'][:,0] for m in ['middle','mean']]
            for label,x,y in zip(['middle','mean'],actual,[mid,avg]):
                err=np.max(abs(x-y))
                assert err<1.e-18,(batch,hz,key,label,err)
                q=results[label]
                runs.append([batch,hz,key,k,label,hz,err,np.max(x),version,checksum(q),
                             digest(dest/batch/str(hz)/label/'trace.tsv')])
            delta=abs(actual[0]-actual[1])
            for flag,label in enumerate(['smooth','edge','zero','edge_zero']):
                mask=flags==flag
                parts.append([batch,hz,key,k,label,ncut,int(mask.sum()),delta[mask].sum()/hz,
                              delta[mask].sum()/delta.sum(),delta[mask].max(initial=0.)])
            for field in [ident+'.Output',ident.replace('Synapse1','Channel')+'.Output',
                          'N'+key+'.LTZone.OutputPotential','N'+key+'.LTZone.SwitchOffset','N'+key+'.LTZone.Output']:
                x,y=[results[mode][field] for mode in ('middle','mean')]
                for tol in ([0.,.0005] if 'Channel.' in field or 'Potential' in field else [0.]):
                    diff=np.max(abs(x-y),axis=1)
                    ids=np.flatnonzero(diff>tol)
                    effects.append([batch,hz,key,field,tol,len(ids),(ids[0]+1)/hz if len(ids) else '',
                                    '' if 'SwitchOffset' in field else diff.max()])
        print(batch,hz,'complete',flush=True)
    assert len(runs)==28
    table(report+'/Conductance','batch Hz cell k mode samples max_abs_error_S peak_S exe_sha256 arrays_sha256 trace_sha256',runs)
    table(report+'/Contributions','batch Hz cell k type total_zero_crossings ticks area_S_s fraction peak_S',parts)
    table(report+'/Propagation','batch Hz cell signal threshold changed first_tick_end_s maximum',effects)

if __name__=='__main__':monitor(*[Path(p).resolve() for p in sys.argv[1:]])
