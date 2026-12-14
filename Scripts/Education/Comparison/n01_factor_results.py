"""Direct N01 factor measurements. Preserve failures and compare identical clocks only."""
from n01_factors import dest,design,load,json,np
from n01_body_study import folder,rows,trace,relay_events,events,checksum,table,target
from itertools import combinations

rate=32000
fields=('body_au','filter_au')
def series(b):
    g=b['group']
    base=load(g,dict(id=b['baseline'],Ns=1),rate)
    yield 'Base',base
    repeat=rows(dest/'Repeat.csv')
    for c in b['cases']:
        uid=c['id']
        with np.load(dest/f'{g}-{uid}-{rate}.npz') as raw:x=dict(raw)
        log=[r for r in repeat if (r['group'],r['cell'])==(g,uid)]
        assert [r['trial'] for r in log]==['1','2'] and {r['numeric_sha256'] for r in log}=={checksum(x)}
        assert np.array_equal(x['end_s'],base['end_s']) and np.array_equal(x['input'],base['input'])
        if uid!='OpenLoop':
            for key in (['ref_event','ref_offset_s','ref_filter_au','ref_body_au','ref_level'] if uid=='Profile'
                        else ['on_s','off_s','level','filter_au','body_au']):
                assert np.array_equal(x[key],base[key]),(key,uid)
        yield uid,x

def metrics(t,x,y,pre):
    d=np.abs(x-y)
    k=d.argmax()
    bad=np.flatnonzero(d>.0005)
    return [d[k],t[k],np.sqrt(np.mean(d*d)),max(d[pre]),t[bad[0]] if len(bad) else None,len(bad)]

def main():
    pairs=[]; effects=[]; timing=[]; solver=[]; spike=[]; feedback=[]
    spec=json.loads((dest/'Grid.json').read_text())
    assert spec==design()
    for b in spec['batches']:
        g=b['group'];mid=f"{b['matlab_index']:03d}"
        sid,=[r['sid'] for r in rows(target/'Blocks.csv') if r['source']==mid and r['cell']==b['cases'][0]['matlab_cell']]
        def port(k):return trace(mid,'x'+sid+'_'+str(k),9)
        st,sy=port(2)
        me=events(st,sy,50)
        start=b['cases'][0]['stimulus']['start']
        records=dict(series(b))
        base=records['Base']
        t=base['end_s']
        pb,ab=relay_events(base,rate)
        for tag,x in records.items():
            pe,ae=relay_events(x,rate)
            first=min(pb[0],ab[0],pe[0],ae[0],me[0])
            before=(t>=start)&(t<first-1/rate)
            pa=1000*abs(pe-ae) if len(pe)==len(ae) else None
            timing.append([g,tag,len(pe),len(ae),1000*(pe[0]-ae[0]),
                           max(pa) if pa is not None else None,np.argmax(pa)+1 if pa is not None else None,
                           x['level'][-1],x['ref_level'][-1]])
            for key,k in zip(fields,[0,3]):
                p=x[key];a=x['ref_'+key]
                pairs.append([g,tag,key,*metrics(t,p,a,before)])
                if tag=='OpenLoop':
                    for model,v,w,ev in [('PulseLib',p,base[key],pb),('Article',a,base['ref_'+key],ab)]:
                        diff=np.abs(v-w)
                        first_tick=np.flatnonzero(diff>1e-10)[0]
                        assert np.all(diff[t<ev[0]]<1.e-10)
                        feedback.append([g,model,key,ev[0],t[first_tick],diff[first_tick],max(diff)])
                for model,prefix,ev,original in [('PulseLib','',pe,pb),('Article','ref_',ae,ab)]:
                    if tag!='Base' and tag!='OpenLoop' and (tag=='Profile')!=(model=='PulseLib'):continue
                    y=x[prefix+key]
                    if tag!='Base':
                        effects.append([g,tag,model,key,*metrics(t,y,base[prefix+key],before)])
                    if tag=='OpenLoop':continue
                    u,v=port(k)
                    assert np.array_equal(st,u)
                    yq=np.interp(u,np.r_[0,t],np.r_[0,y])
                    solver.append([g,tag,model,key,*metrics(u,yq,v,(u>=start)&(u<first-1/rate))])
                    if k==0:
                        gap=max(abs(ev-me))*1000 if len(ev)==len(me) else None
                        spike.append([g,tag,model,len(ev),len(me),1000*(ev[0]-me[0]),gap,
                                      1000*(ev[0]-original[0]),max(abs(ev-original))*1000 if len(ev)==len(original) else None])
    path=folder+'Factors/'
    head='signal maximum_au worst_s rms_au before_au first_outside_s outside'
    table(path+'Pairs','group variant '+head,pairs)
    table(path+'Effects','group variant model '+head,effects)
    table(path+'MATLAB','group variant model '+head,solver)
    table(path+'Onsets','group variant model count matlab_count first_ms max_ms first_change_ms max_change_ms',spike)
    table(path+'Feedback','group model signal first_spike_s first_change_s difference_au max_au',feedback)
    table(path+'Timing','group variant native article first_ms maximum_ms worst_spike native_final article_final',timing)
    for r in pairs:
        if r[2]=='body_au':print(r[0],r[1],*[round(v,8) for v in r[3:7]])

if __name__=='__main__':
    main()
