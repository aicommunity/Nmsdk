"""Falsifiable tests of the 2015 figure axes. All coordinates refer to source rasters."""
from campaign import csv,sys,Path,root,table,np,json,hashlib
from collections import defaultdict

def rows(path):
    with (root/path).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def window_sets(trains,counts):
    # For each possible number of excluded pulses at the left edge, the
    # allowed end time is an intersection of open-left, closed-right intervals.
    # An event at s is included, an event at e is excluded from [s,e).
    points=sorted(set([0.,250.]+[t for a in trains for t in a]))
    for left,right in zip(points,points[1:]):
        lo=0.;hi=250.
        for a,n in zip(trains,counts):
            j=np.searchsorted(a,right,side='left')+n
            if j>len(a):break
            lo=max(lo,a[j-1])
            hi=min(hi,a[j] if j<len(a) else 250.)
        else:
            if lo<hi:yield left,right,lo,hi

def fig7():
    spec=json.loads((root/'Experiments/size-2015.json').read_text())
    target=spec['figure7b_counts']
    freq=spec['figure7a_hz']
    # Assume labels rounded to the visible decimal places.
    widths=[.5,.05,.05,.05,.05]
    low=max(1000*n/(f+d) for n,f,d in zip(target,freq,widths))
    high=min(1000*n/(f-d) for n,f,d in zip(target,freq,widths))
    assert low<66<high
    data=rows('Results/Inertia/Comparison.csv')
    historical=rows('Results/Recurrent2015/Sizes.csv')
    results=[];periods=[];summary=[]
    for group in ('SizeD3','SizeD2','SizeD1','SizeD0'):
        for method in ('Simulink','PulseLib','NArticleNeuron','Simulink 2015'):
            cells=[r for r in data if r['group']==group and r['cpp_Hz']=='32000' and r['implementation']==('PulseLib' if method=='Simulink' else method)]
            if method=='Simulink 2015':cells=[r for r in historical if r['group']==group]
            assert [r['cell'] for r in cells]==['L1','L2','L3','L4','L6']
            key='matlab_events_ms' if method.startswith('Simulink') else 'cpp_events_ms'
            trains=[np.fromstring(r[key],sep=';') for r in cells]
            for a,r,n,f in zip(trains,cells,target,freq):
                results.append([group,method,r['cell'],n,f,len(a),len(a)-1,(a<66).sum(),
                    (a<a[0]+66).sum(),a[0],a[-1],a[-1]-a[0],1000/np.diff(a).mean(),
                    n*1000/66,(len(a)-1)*1000/66])
            windows=list(window_sets(trains,target))
            possible=False
            for l,r,x,y in windows:
                # The length lies in (x-r, y-l), except that s=0 is allowed.
                a=x-r;b=y-l
                fits=max(a,low)<min(b,high)
                possible|=fits
                periods.append([group,method,l,r,x,y,a,b,fits])
            summary.append([group,method,low,high,len(windows),possible,
                all(len(a)==n for a,n in zip(trains,target)),
                all(len(a)-1==n for a,n in zip(trains,target))])
    table('Results/2015/Window-Test','group method duration_min_ms duration_max_ms feasible_regions consistent_duration all_counts all_interval_counts',summary)
    table('Results/2015/Window-Regions','group method start_lower_ms start_upper_ms end_lower_ms end_upper_ms duration_lower_ms duration_upper_ms intersects',periods)
    table('Results/2015/Figure7-Interpretations','group method cell paper_Np paper_Hz spikes intervals first_66ms from_first_66ms first_ms last_ms span_ms inverse_ISI_Hz paper_Np_per_66ms_Hz intervals_per_66ms_Hz',results)
    print('7',low,high,len(periods),'regions;',sum(r[5] for r in summary),'compatible')

def source_figures(path):
    import pymupdf
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='3fd3ee0a6407f010d8ae5dcaa19cb46d6347aa2e19bafd9a00b18ea3f7bc48af'
    p=pymupdf.open(path)
    def data(i):
        pix=pymupdf.Pixmap(p,i)
        return np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width,pix.n).mean(axis=-1)
    def centers(x,lo,hi,y0,y1,threshold):
        v=x[y0:y1,lo:hi].mean(axis=0)
        idx=np.flatnonzero(v<threshold)+lo
        return np.array([a.mean() for a in np.split(idx,np.where(np.diff(idx)>1)[0]+1) if len(a)])
    marks=[];events=[]
    for num,x,hi,signals in [
         (9,data(146),433,[('20_input',18,22),('20_Renshaw',33,36),('20_motor',48,50),
                           ('50_input',72,75),('50_Renshaw',87,89),('50_motor',102,104)]),
         (10,data(147),456,[('input',5,10),('motor',21,26),('Renshaw',38,45),
                            ('motor_open',54,61),('Renshaw_open',71,80)])]:
        for label,y0,y1 in signals:
            counts=[]
            for threshold in [145,160,170,180]:
                pts=centers(x,18,hi,y0,y1,threshold)
                counts.append(len(pts))
                if threshold==160:
                    events.extend([num,label,i+1,t] for i,t in enumerate(pts))
            marks.append([num,label,y0,y1,*counts,len(set(counts))==1])
    table('Results/2015/Raster-Sensitivity','figure trace first_y end_y count145 count160 count170 count180 stable_count',marks)
    table('Results/2015/Raster-Positions','figure trace index x_px',events)
    ticks=centers(data(147),18,456,19,20,220)
    def get(label):return np.array([q[-1] for q in events if q[:2]==[10,label]])
    u=get('input');m=get('motor');v=get('motor_open')
    assert (len(ticks),len(u),len(m),len(v))==(25,14,7,21)
    # 13.90 ... 14.38 s. Allow both endpoint positions to vary by one pixel.
    grid=ticks[-1]-ticks[0];span=u[-1]-u[0]
    def infer(ds,dg):return (span+ds)*480/((grid+dg)*(len(u)-1))
    period=infer(0,0)
    ratio=np.diff(m).mean()/np.diff(u).mean()
    table('Results/2015/Figure10-Scale','grid_first_px grid_last_px divisions grid_step_s first_input_px last_input_px input_cycles period_ms min_ms max_ms apparent_Hz caption_Hz motor_period_over_input motor_count open_count',
          [[ticks[0],ticks[-1],24,.02,u[0],u[-1],len(u)-1,period,infer(-2,2),infer(2,-2),1000/period,50,ratio,len(m),len(v)]])
    print('10',period,infer(-2,2),infer(2,-2),1000/period,ratio)
    return (16-u[0])/np.diff(u).mean(),(457-u[0])/np.diff(u).mean()

def fig10(left,right):
    trains=defaultdict(list)
    for row in rows('Results/Recurrent/Spikes.csv')+rows('Results/Recurrent2015/Spikes.csv'):
        trains[int(row['period_ms']),int(row['return_ksi']),row['method'],int(row['Hz']),row['cell']].append(float(row['from_input_ms']))
    detail=[];stats=[]
    for (p,k,method,hz,cell),a in trains.items():
        if not k or cell!='Motor' or p==200:continue
        samples=[]
        for i in range(0,44):
            lo=(i+left)*p;hi=(i+right)*p
            if lo<0 or hi>850:continue
            assert sum(lo<=j<hi for j in range(0,850,p))==14
            m,r,o,s=[[t for t in trains[p,flag,method,hz,unit] if lo<=t<hi]
                     for flag in [k,0] for unit in ['Motor','Renshaw']]
            ratio=np.diff(m).mean()/p if len(m)>1 else None
            sample=[len(m),len(r),len(o),len(s),len(m)==7 and len(o)==21]
            detail.append([p,k,method,hz,i+1,lo,hi,*sample,ratio])
            samples.append(sample)
        assert samples
        mc,rc,oc,sc,match=zip(*samples)
        stats.append([p,k,method,hz,len(samples),min(mc),max(mc),min(oc),max(oc),sum(match),min(rc),max(rc),min(sc),max(sc)])
    table('Results/2015/Figure10-Windows','period_ms return_ksi method Hz first_input_index start_ms stop_ms motor renshaw motor_open renshaw_open match_motor_counts motor_period_over_input',detail)
    table('Results/2015/Figure10-Range','period_ms return_ksi method Hz windows motor_min motor_max open_min open_max match_both renshaw_min renshaw_max renshaw_open_min renshaw_open_max',stats)
    print(len(detail),'windows',sum(r[9] for r in stats),'joint matches')

if __name__=='__main__':
    fig7()
    bounds=source_figures(Path(sys.argv[1]))
    if len(sys.argv)==2:fig10(*bounds)
