"""Additional Simulink runs spanning the time interval printed in Fig. 10."""
from matlab_results import Run
from matlab_results import discover,events
from recurrent_results import np,sys,json,Path,root,digest,table,read_rows,measured

def analyze(base,calibrated=False):
    manifest=[];settings=[];trains={};late=[];phase=[];windows=[];control=[]
    batches=['oldhalf','newhalf'] if calibrated else ['oldlong','newlong']
    for group in batches:
        old=group==batches[0]
        version=2015 if old else 2021
        for sim in discover(base/group):
            assert sim.hz==0 and sim.mode.endswith('_long')
            if calibrated:
                assert 'T345' in sim.mode or 'T350' in sim.mode
                prior=Run(base/('oldlong' if old else 'newlong')/sim.base.name,sim.mode.replace('T345','T35').replace('T350','T35'),0)
            else:
                prior=Run(base/('ceur2015' if old else 'n05tol')/sim.base.name,sim.mode.replace('_long','_tol'),0)
            assert digest(sim.base.parent/'NeuroMatlab/NeuroModelerLibrary.mdl')==digest(prior.base.parent/'NeuroMatlab/NeuroModelerLibrary.mdl')
            assert sim.ports==prior.ports
            signals=sim.verify()
            assert all(r[-1] for r in signals)
            manifest.extend(signals)
            period=34.5 if 'T345' in sim.mode else 35 if 'T35' in sim.mode else 20
            t,x=sim.read('Two-output Pulse Generator')
            on,off=measured(t,x)
            on=on[on<14.5-1.e-10];off=off[off<14.5-1.e-10]
            assert t[-1]==14.5
            assert np.allclose(on,np.arange(150,14500,period)*.001,rtol=0,atol=1.e-9)
            assert np.allclose(off-on,.001,rtol=0,atol=1.e-9)
            for rep,(a,b) in enumerate(zip(prior.folders,sim.folders),1):
                u=read_rows(a/'masks.csv');v=read_rows(b/'masks.csv')
                assert len(u)==len(v)
                pairs=[(l,r) for l,r in zip(u,v) if l!=r]
                if calibrated:
                    assert len(pairs)==4
                    assert all(p['Mask']==q['Mask'] and p['Block']==q['Block'] for p,q in pairs)
                    delta={p['Mask']:(float(p['Value']),float(q['Value'])) for p,q in pairs}
                    p2=200 if old else 20
                    assert delta==dict(P1=(35.,2*period),P2=(p2,2*p2),PW=(1.,2.),ST=(.001,.0005)),delta
                else:
                    pair,=pairs
                    assert pair[0]['Mask']==pair[1]['Mask']=='OOff1' and float(pair[1]['Value'])==14.5
                first,=read_rows(a/'settings.csv');now,=read_rows(b/'settings.csv')
                if calibrated:
                    meta=json.loads(first['Metadata'])
                    assert meta['MaxStepSize']==.001
                    meta['MaxStepSize']=.0005
                    assert json.loads(now['Metadata'])==meta
                    first['Metadata']=now['Metadata']
                assert all(now[k]==first[k] for k in first if k!='Mode'),(now,first)
                settings.append([sim.key,rep,now['Version'],now['Solver'],now['RelTol'],period,
                                 on[0],on[-1],len(on),t[-1],digest(b/'masks.csv'),len(signals)])
            for uid,block in [('Motor','Size3 Cell'),('Renshaw','Simple Cell')]:
                for suffix in ['', '1']:
                    k=1 if suffix else 0 if old or 'open' in sim.mode else 2
                    if 'open' in sim.mode:k=0
                    times,levels=sim.read(block+suffix)
                    assert times[-1]==14.5
                    ev=events(times,levels)*1000
                    key=(version,period,k,uid)
                    if key in trains:assert np.array_equal(trains[key],ev)
                    else:
                        trains[key]=ev
                        if calibrated and period==35:
                            ts,vs=prior.read(block+suffix)
                            oldev=events(ts,vs)*1000
                            n=min(len(oldev),len(ev))
                            delta=np.abs(oldev[:n]-ev[:n])
                            different=np.flatnonzero(delta>1e-6)
                            ix=different[0]+1 if len(different) else n+1 if len(oldev)!=len(ev) else ''
                            over=np.flatnonzero(delta>.25)
                            i=int(over[0]) if len(over) else None
                            control.append([version,k,uid,len(oldev),len(ev),ix,
                                            max(delta) if n and len(oldev)==len(ev) else '',
                                            i+1 if i is not None else '',
                                            oldev[i] if i is not None else '',ev[i] if i is not None else ''])
    assert (len(manifest),len(settings),len(trains))==(38,12,20)
    # Convert the frame edges (x=16 and 457) using the end ticks.
    scale,=read_rows(root/'Results/2015/Figure10-Scale.csv')
    x0=float(scale['grid_first_px']);x1=float(scale['grid_last_px'])
    left=13900+(16-x0)*480/(x1-x0)
    right=13900+(457-x0)*480/(x1-x0)
    px=(float(scale['last_input_px'])-float(scale['first_input_px']))/13
    start=(16-float(scale['first_input_px']))/px
    stop=(457-float(scale['first_input_px']))/px
    if calibrated:
        points=read_rows(root/'Results/2015/Source-Positions.csv')
        grid=[float(p['x_px']) for p in points if p['trace']=='grid']
        signal=[float(p['x_px']) for p in points if p['trace']=='input']
        left,right=[13900+(x-grid[0])*480/(grid[-1]-grid[0]) for x in (33,947)]
        start,stop=[(x-signal[0])/np.diff(signal).mean() for x in (33,947)]
    for (version,period,k,uid),data in trains.items():
        if uid!='Motor' or k==0:continue
        fronts=np.arange(150,14500,period)
        def count(s,e):
            def n(seq):return int(np.count_nonzero((seq>=s)&(seq<e)))
            return [n(fronts)]+[n(trains[version,period,key,cell]) for key in [k,0] for cell in ['Motor','Renshaw']]
        values=count(left,right)
        late.append([version,period,k,left,right,*values,values[0:2]==[14,7] and values[3]==21])
        pairs=[]
        for i,u in enumerate(fronts):
            s=u+start*period;e=u+stop*period
            if s<150 or e>14500:continue
            v=count(s,e)
            assert v[0]==14
            m=v[1]==7 and v[3]==21
            windows.append([version,period,k,i+1,s,e,*v,m])
            pairs.append((v[1],v[3],m))
        a,b,c=zip(*pairs)
        phase.append([version,period,k,len(pairs),min(a),max(a),min(b),max(b),sum(c)])
    direct='MATLAB/Direct/'+('Scale-' if calibrated else 'Long-')
    figure='Results/2015/Figure10-'+('Calibrated-' if calibrated else '')
    if calibrated:
        assert len(control)==10
        table(figure+'Step','version return_ksi cell events_1ms events_0p5ms first_changed_index max_aligned_delta_ms first_over_0p25_index old_ms new_ms',control)
    table(direct+'Repeat','series signal bytes first_sha256 second_sha256 identical',manifest)
    table(direct+'Solver','series repeat version solver reltol period_ms first_s last_s inputs stop_s mask_sha256 signals',settings)
    labels='start_ms stop_ms inputs motor renshaw motor_open renshaw_open match'
    table(figure+'Late','version period_ms return_ksi '+labels,late)
    table(figure+'Extended','version period_ms return_ksi first_input_index '+labels,windows)
    table(figure+'Extended-Range','version period_ms return_ksi windows motor_min motor_max open_min open_max match_both',phase)
    for x in late:print(*x[:3],*x[5:])
    print(len(windows),'windows,',sum(x[-1] for x in phase),'joint matches')
if __name__=='__main__':analyze(Path(sys.argv[1]),'--calibrated' in sys.argv[2:])
