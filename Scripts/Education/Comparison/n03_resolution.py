"""N03. Hold the original linked model constant while refining ode45."""
from n03_ratio import cpp,read_rows,measured,interval,digest,Run,root,label,out,Path,sys,np,json,table
import csv

dest=label+'/Resolution'
design=[(3,h) for h in (1,2,4,8,16,32)]+[(r,1) for r in (5,7,9,11)]+[(7,8),(9,8)]
names=['Mixed','Slow']
caps=[1,100]

def compare(base):
    settings=[];pairs=[];steps=[];rows=[];raster=[];changes=[];agreed=[]
    cells={}
    pixels=read_rows(out/'Events.csv')
    baseline=Run(base.parent/'baseline1/015','A',0)
    control=Run(base.parent/'n03tol/015','A_tol',0)
    original=digest(baseline.folders[0]/'masks.csv')
    for exp,h in design:
        key=f'D_{exp}_{h}'
        run=Run(base/'015',key,0)
        assert run.ports==baseline.ports
        results=run.verify()
        assert len(results)==10 and all(pair[-1] for pair in results)
        pairs.extend(results)
        if key in ['D_3_1','D_7_1']:
            prior=baseline if exp==3 else control
            for record in results:
                file=record[1]+'.csv'
                agreed.append([key,prior.mode,file,record[-3],digest(prior.folders[0]/file),
                               record[-3]==digest(prior.folders[0]/file)])
        for i,d in enumerate(run.folders,1):
            s,=read_rows(d/'settings.csv')
            m=json.loads(s['Metadata'])
            assert m['Solver']==s['Solver']=='ode45' and m['Type']=='Variable-Step'
            assert float(s['RelTol'])==float(f'1e-{exp}') and m['MaxStepSize']==.001/h
            assert digest(d/'masks.csv')==original
            assert not read_rows(d/'treatment.csv')
            settings.append([key,i,s['Version'],s['Solver'],s['RelTol'],m['MaxStepSize'],original])
        def port(k,n=1):
            f=run.folders[0]/f'b{k:05d}p{n:03d}.csv'
            v=np.loadtxt(f,delimiter=',')
            assert np.isfinite(v).all() and v.shape[1]==2 and np.all(np.diff(v[:,0])>=0)
            return v.T
        t,u=port(9)
        starts,ends=measured(t,u)
        assert len(starts)==len(ends)==7 and np.allclose(starts,5+.3*np.arange(7),rtol=0,atol=1.e-10)
        assert np.allclose(ends-starts,.001,rtol=0,atol=1.e-10)
        for tag,k in zip(names,[7,8]):
            tt,y=port(k,3)
            x,sig=port(k)
            assert np.array_equal(tt,x)
            on,off=measured(x,sig)
            assert len(on)==len(off)
            cells[key,tag]=(on,tt,y)
            pic=np.array([float(i['time_s']) for i in pixels if i['signal']==tag])
            ok=len(on)==len(pic)
            err=np.abs(on-pic)*1000 if ok else None
            raster.append([key,tag,len(pic),len(on),on[0],on[-1],len(x),interval(on),
                           np.mean(off-on)*1e3,np.max(y),tt[y.argmax()],np.max(err) if ok else None,
                           sum(err<=5.2702906188827) if ok else None])
            for i,(l,r) in enumerate(zip(on,off),1):
                steps.append([key,tag,i,l,r,1e3*(r-l),1e3*(l-on[i-2]) if i>1 else None,
                              pic[i-1] if ok else None,1e3*(l-pic[i-1]) if ok else None])
    def check(a,b):
        x,t,y=a
        xx,tt,yy=b
        common=len(x)==len(xx)
        delta=(xx-x)*1000 if common else None
        first=1000*(xx[0]-x[0])
        peak=np.max(yy)-np.max(y)
        freq=(interval(xx)/interval(x)-1)*100
        err=yy-np.interp(tt,t,y)
        exceeds=np.flatnonzero(abs(delta)>.25) if common else []
        passed=common and abs(first)<=.25 and abs(peak)<=.0005 and abs(freq)<=1.
        return [len(x),len(xx),first,(xx[-1]-x[-1])*1e3,peak,freq,np.max(abs(err)),
                np.sqrt(np.mean(err**2)),np.max(abs(delta)) if common else None,
                int(exceeds[0])+1 if len(exceeds) else None,passed,common and not len(exceeds)]
    for tag,cap in zip(names,caps):
        previous={}
        for exp,h in design:
            key=f'D_{exp}_{h}'
            for k,ref in [('step',f'D_{exp}_{h//2}'),('tolerance',f'D_{exp-2}_{h}'),('tight','D_9_8')]:
                if (ref,tag) in cells and ref!=key:
                    changes.append([k,tag,ref,key,*check(cells[ref,tag],cells[key,tag])])
            for hz in (4000,8000,16000,32000):
                if hz not in previous:previous[hz]=list(cpp(cap,hz))
                for method,signals in previous[hz]:
                    rows.append([key,tag,hz,method,*check(cells[key,tag],signals)])
    header='ref_count count first_ms last_ms peak_au frequency_pct max_abs_au rms_au max_event_ms first_over_025ms standard all_events'
    table(dest+'/Runs','mode repeat version solver rel_tol max_step_s mask_sha256',settings)
    table('MATLAB/Direct/Resolution-Repeat','series signal bytes first_sha256 second_sha256 identical',pairs)
    table(dest+'/Auto','mode prior signal explicit_sha256 auto_sha256 identical',agreed)
    table(dest+'/Raster','mode cell figure_count count first_s last_s samples frequency_Hz width_ms peak_au peak_s max_abs_ms within_pixel',raster)
    table(dest+'/Events','mode cell index start_s stop_s width_ms interval_ms figure_s delta_ms',steps)
    table(dest+'/Comparison','mode cell Hz method '+header,rows)
    table(dest+'/Refinement','factor cell reference mode '+header,changes)
    print('pairs',len(pairs),'auto',sum(r[-1] for r in agreed),'C++',len(rows),'standard',sum(r[-2] for r in rows))
    for r in raster:
        if r[1]=='Slow':print(r[0],r[3],round(r[5],8),r[-1])
if __name__=='__main__':compare(Path(sys.argv[1]))
