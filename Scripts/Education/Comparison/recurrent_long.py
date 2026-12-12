"""Additional Simulink runs spanning the time interval printed in Fig. 10."""
from matlab_results import Run
from matlab_results import discover,events
from recurrent_results import np,sys,json,Path,root,digest,table,read_rows,measured

def analyze(base):
    manifest=[];settings=[];trains={};late=[];phase=[];windows=[]
    for group in ['oldlong','newlong']:
        old=group=='oldlong'
        version=2015 if old else 2021
        for sim in discover(base/group):
            assert sim.hz==0 and sim.mode.endswith('_long')
            prior=Run(base/('ceur2015' if old else 'n05tol')/sim.base.name,sim.mode.replace('_long','_tol'),0)
            assert digest(sim.base.parent/'NeuroMatlab/NeuroModelerLibrary.mdl')==digest(prior.base.parent/'NeuroMatlab/NeuroModelerLibrary.mdl')
            assert sim.ports==prior.ports
            signals=sim.verify()
            assert all(r[-1] for r in signals)
            manifest.extend(signals)
            period=35 if 'T35' in sim.mode else 20
            t,x=sim.read('Two-output Pulse Generator')
            on,off=measured(t,x)
            on=on[on<14.5-1.e-10];off=off[off<14.5-1.e-10]
            assert t[-1]==14.5
            assert np.allclose(on,np.arange(150,14500,period)*.001,rtol=0,atol=1.e-9)
            assert np.allclose(off-on,.001,rtol=0,atol=1.e-9)
            for rep,(a,b) in enumerate(zip(prior.folders,sim.folders),1):
                u=read_rows(a/'masks.csv');v=read_rows(b/'masks.csv')
                assert len(u)==len(v)
                pair,=[(l,r) for l,r in zip(u,v) if l!=r]
                assert pair[0]['Mask']==pair[1]['Mask']=='OOff1' and float(pair[1]['Value'])==14.5
                first,=read_rows(a/'settings.csv');now,=read_rows(b/'settings.csv')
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
                    else:trains[key]=ev
    assert (len(manifest),len(settings),len(trains))==(38,12,20)
    # Convert the frame edges (x=16 and 457) using the end ticks.
    scale,=read_rows(root/'Results/2015/Figure10-Scale.csv')
    x0=float(scale['grid_first_px']);x1=float(scale['grid_last_px'])
    left=13900+(16-x0)*480/(x1-x0)
    right=13900+(457-x0)*480/(x1-x0)
    px=(float(scale['last_input_px'])-float(scale['first_input_px']))/13
    start=(16-float(scale['first_input_px']))/px
    stop=(457-float(scale['first_input_px']))/px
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
    table('MATLAB/Direct/Long-Repeat','series signal bytes first_sha256 second_sha256 identical',manifest)
    table('MATLAB/Direct/Long-Solver','series repeat version solver reltol period_ms first_s last_s inputs stop_s mask_sha256 signals',settings)
    labels='start_ms stop_ms inputs motor renshaw motor_open renshaw_open match'
    table('Results/2015/Figure10-Late','version period_ms return_ksi '+labels,late)
    table('Results/2015/Figure10-Extended','version period_ms return_ksi first_input_index '+labels,windows)
    table('Results/2015/Figure10-Extended-Range','version period_ms return_ksi windows motor_min motor_max open_min open_max match_both',phase)
    for x in late:print(*x[:3],*x[5:])
    print(len(windows),'windows,',sum(x[-1] for x in phase),'joint matches')
if __name__=='__main__':analyze(Path(sys.argv[1]))
