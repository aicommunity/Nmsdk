"""Separate recording and integration on nested grids without moving a single event."""
from n01_body_study import batches,cases,load,rows,trace,target,folder,table,np,relay_events
from n01_profiles import folder as profiles,checksum

path=folder+'Sampling/'
directory=target/'Sampling'

def components(t,y,grid,z):
    # L is linear interpolation. Decompose y-L(z) = y-L(Ry) + L(Ry-z).
    # At coincident solver times retain both observations for the total error.
    sampled=np.interp(grid,t,y)
    loss=y-np.interp(t,grid,sampled)
    rest=np.interp(t,grid,sampled-z)
    total=y-np.interp(t,grid,z)
    np.testing.assert_allclose(total,loss+rest,rtol=0,atol=1e-12)
    return total,loss,rest

def peak(t,parts):
    total,loss,rest=parts
    j=abs(total).argmax()
    return [t[j],total[j],loss[j],rest[j],max(abs(loss)),max(abs(rest)),
            np.sqrt(np.mean(total**2)),np.sqrt(np.mean(loss**2)),np.sqrt(np.mean(rest**2))]

def profile(g,uid,hz):
    src=profiles if hz==32000 else directory/'Profile'
    with np.load(src/f'{g}-{uid}-{hz}.npz') as data:x=dict(data)
    checks=[r['numeric_sha256'] for r in rows(src/'Repeat.csv') if (r['group'],r['cell'])==(g,uid)]
    assert checks==[checksum(x)]*2
    return x

def analysis():
    decimated=[];solver=[];switches=[]
    for b in batches:
        g=b['group'];mid=f"{b['matlab_index']:03d}"
        for c in b['cases']:
            uid=c['id']
            sid,=[r['sid'] for r in rows(target/'Blocks.csv') if r['source']==mid and r['cell']==c['matlab_cell']]
            high=load(g,c,256000) if (g,uid) in cases else None
            if high:hp=profile(g,uid,256000)
            for hz in ([32000,64000,128000,256000] if high else [32000]):
                x=load(g,c,hz)
                grid=np.r_[0,x['end_s']]
                models={'Midpoint':x['body_au'],'Article':x['ref_body_au']}
                if hz in (32000,256000):
                    p=profile(g,uid,hz)
                    np.testing.assert_array_equal(grid[1:],p['end_s'])
                    models['Profile']=p['body_au']
                if high and hz<256000:
                    t=np.r_[0,high['end_s']]
                    stride=256000//hz
                    np.testing.assert_array_equal(t[::stride],grid)
                    pe,ae=relay_events(high,256000)
                    sources=[('Midpoint',high['body_au'],pe),('Article',high['ref_body_au'],ae)]
                    if hz==32000:
                        events,_=relay_events(dict(high,**hp),256000)
                        assert len(events)==len(pe)
                        sources.append(('Profile',hp['body_au'],events))
                    for name,signal,on in sources:
                        y=np.r_[0,signal]
                        z=np.r_[0,models[name]]
                        parts=components(t,y,grid,z)
                        total,loss,rest=parts
                        np.testing.assert_array_equal(loss[::stride],0.)
                        np.testing.assert_array_equal(rest[::stride],y[::stride]-z)
                        j=abs(loss).argmax()
                        tag=[g,uid,hz,name]
                        decimated.append(tag+peak(t,parts)+[t[j],min(abs(on-t[j]))*1000])
                        for i,s in enumerate(on,1):
                            k=np.searchsorted(grid,s,side='right')
                            a=(k-1)*stride
                            w=slice(a,a+stride+1)
                            q=a+abs(loss[w]).argmax()
                            switches.append(tag+[i,s,grid[k-1],grid[k],t[q],loss[q],rest[q],total[q]])
                for e in [7,9]:
                    t,y=trace(mid,'x'+sid+'_0',e)
                    assert grid[0]==t[0] and grid[-1]==t[-1] and np.all(np.diff(grid)>0)
                    assert max(abs(np.diff(y)[np.diff(t)==0]),default=0)<1e-9
                    for name,v in models.items():
                        solver.append([g,uid,hz,name,e]+peak(t,components(t,y,grid,np.r_[0,v])))
    return decimated,switches,solver

if __name__=='__main__':
    directory.mkdir(exist_ok=True)
    d,s,m=analysis()
    prefix='group cell Hz model '
    maxima='worst_s total_au sampling_au residual_au max_sampling_au max_residual_au rms_total_au rms_sampling_au rms_residual_au'
    table(path+'Decimation',prefix+maxima+' sampling_worst_s nearest_onset_ms',d)
    table(path+'Onsets',prefix+'number onset_s left_s right_s peak_s sampling_au residual_au total_au',s)
    table(path+'Solver',prefix+'e '+maxima,m)
    print(len(d),len(s),len(m))
