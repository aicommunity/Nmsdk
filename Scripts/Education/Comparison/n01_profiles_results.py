"""Report both gains and losses of accuracy when changing just the LTZone component."""
from n01_profiles import folder,design,checksum,rows,np,json,load
from n01_body_study import folder as path,target,trace,relay_events,events,table

def main():
    spec=json.loads((folder/'Grid.json').read_text())
    assert spec==design()
    logs=rows(folder/'Repeat.csv')
    timing=[];errors=[];differences=[]
    for b in spec['batches']:
        g=b['group'];mid=f"{b['matlab_index']:03d}"
        for c in b['cases']:
            uid=c['id']
            sid,=[r['sid'] for r in rows(target/'Blocks.csv') if r['source']==mid and r['cell']==c['matlab_cell']]
            base=load(g,c,32000)
            with np.load(folder/f'{g}-{uid}-32000.npz') as raw:p=dict(raw)
            checks=[r for r in logs if (r['group'],r['cell'])==(g,uid)]
            assert [r['trial'] for r in checks]==['1','2'] and {r['numeric_sha256'] for r in checks}=={checksum(p)}
            t=base['end_s']
            assert np.array_equal(t,p['end_s']) and np.array_equal(base['input'],p['input'])
            pb,a=relay_events(base,32000)
            pp,_=relay_events(dict(base,**p),32000)
            for e in [7,9]:
                def port(k):return trace(mid,'x'+sid+'_'+str(k),e)
                u,y=port(2)
                m=events(u,y,50)
                assert len(m)==len(pp)==len(pb)==len(a)>1
                fall=events(u[u>=m[0]],-y[u>=m[0]],-50)
                assert len(m)==len(fall)
                for variant,x,v in [('Midpoint',base,pb),('Profile',p,pp)]:
                    tag=[g,uid,e,variant]
                    delta=abs(m-v)*1000
                    gap=np.ptp(np.stack([m,v,a]),axis=0)*1000
                    rates=[(len(k)-1)/(k[-1]-k[0]) for k in [m,v,a]]
                    spread=100*(max(rates)/min(rates)-1)
                    mask=x['off_s']>=0
                    ends=t[mask]-1/32000+x['off_s'][mask]
                    assert len(ends)==len(m)
                    width=1000*abs((ends-v)-(fall-m))
                    timing.append(tag+[len(m),delta[0],max(delta),1000*max(abs(v-a)),max(gap),spread,
                                       max(width),max(gap)<=.25 and spread<=1])
                    for k,name in [(0,'body_au'),(3,'filter_au')]:
                        tt,mat=port(k)
                        assert np.array_equal(u,tt)
                        article=base['ref_'+name]
                        def sample(z):return np.interp(u,np.r_[0,t],np.r_[0,z])
                        native=sample(x[name])
                        diff=abs(mat-native)
                        allpairs=np.ptp(np.stack([mat,native,sample(article)]),axis=0)
                        pre=(u>=c['stimulus']['start'])&(u<min(m[0],v[0],a[0])-1/32000)
                        errors.append(tag+[name,max(diff),np.sqrt(np.mean(diff**2)),max(diff[pre]),
                                           max(abs(x[name]-article)),max(allpairs),max(allpairs)<=.0005])
                for i,(before,after) in enumerate(zip(pb,pp),1):
                    differences.append([g,uid,e,i,m[i-1],before,after,a[i-1],(after-before)*1000])
    assert len(timing)==44 and len(errors)==88
    label=path+'Factors/All/'
    head='group cell e zone '
    table(label+'Timing',head+'count first_ms max_ms native_article_ms three_ms frequency_pct width_ms pass_events',timing)
    table(label+'Curves',head+'signal maximum_au rms_au before_au native_article_au three_au pass_curve',errors)
    table(label+'Events','group cell e event MATLAB_s Midpoint_s Profile_s Article_s change_ms',differences)
    for e in [7,9]:
        for zone in ['Midpoint','Profile']:
            a=[r for r in timing if r[2:4]==[e,zone]]
            b=[r for r in errors if r[2:5]==[e,zone,'body_au']]
            print(e,zone,sum(r[-1] for r in a),sum(r[4] for r in a),*[max(r[k] for r in a) for k in (6,7,8,10)],
                  *[max(r[k] for r in b) for k in (5,8,9)])
if __name__=='__main__':
    main()
