"""Figures 9 and 10. Compare full input cycles without choosing a time calibration."""
from ceur_windows import rows,table,root,defaultdict,np,csv
import gzip

prefix='Results/2015/'
def vector(x):return ' '.join(map(str,x))

def counts(edges,times):
    return np.diff(np.searchsorted(times,edges,side='left'))

def raster():
    report=[];values={}
    for file in ('Raster-Positions','Source-Positions'):
        data=rows(prefix+file+'.csv')
        def pos(label):
            a=np.array([float(r['x_px']) for r in data if r['trace']==label])
            assert len(a)>1 and np.all(np.diff(a)>0)
            return a
        for tag,n in [('10',13),('9-20',16),('9-50',40)]:
            if tag!='10' and file=='Source-Positions':continue
            base='' if tag=='10' else tag[2:]+'_'
            x=pos(base+'input')[:n+1]
            assert len(x)==n+1
            for port in (['motor','motor_open'] if tag=='10' else ['motor']):
                y=pos(base+port)
                c=counts(x,y)
                if (tag,port) in values:assert np.array_equal(c,values[tag,port])
                values[tag,port]=c
                for i,v in enumerate(c):
                    # ±1 px at both input and output. Counts can only vary
                    # when the possible locations of the two marks overlap.
                    lo=np.sum((y>=x[i]+2)&(y<x[i+1]-2))
                    hi=np.sum((y>=x[i]-2)&(y<x[i+1]+2))
                    assert lo<=v<=hi
                    report.append([file,tag,port,i+1,x[i],x[i+1],v,lo,hi])
    table(prefix+'Cycle-Raster','source figure signal cycle left_px right_px count minimum maximum',report)
    return values,report

def short(values):
    records=[]
    for freq in (20,50):
        period=1000//freq
        expected=values['9-'+str(freq),'motor']
        for k in (1,2):
            src=[r for r in rows('Results/Recurrent/Comparison.csv') if r['group']==f'T{period}K{k}'
                 and r['series']==('016-A-0' if freq==20 else '016-B_50-0') and r['cpp_Hz']=='32000']
            assert len(src)==4
            for method in ('MATLAB','PulseLib','NArticleNeuron'):
                for cell in ('Motor','Renshaw'):
                    r,=[s for s in src if s['cell']==cell and s['implementation']==('PulseLib' if method=='MATLAB' else method)]
                    t=np.fromstring(r['matlab_events_ms' if method=='MATLAB' else 'cpp_events_ms'],sep=';')
                    v=counts(np.arange(len(expected)+1)*period,t)
                    motor=cell=='Motor'
                    records.append([freq,k,method,cell,int(v.sum()),int(sum(expected)) if motor else None,
                                    int(np.sum(v!=expected)) if motor else None,vector(v)])
    table(prefix+'Cycle-Figure9','frequency_Hz return_ksi method cell count figure_count differing_cycles per_cycle',records)

def long(values,report):
    with gzip.open(root/prefix/'Frame/Spikes.csv.gz','rt') as f:
        spikes=defaultdict(list)
        for r in csv.DictReader(f):
            spikes[r['group'],r['implementation'],int(r['Hz']),r['cell']].append(float(r['on_s']))
    inputs=rows(prefix+'Frame/Inputs.csv')
    def target(port):
        a,b=[np.array([r[i] for r in report if r[:3]==['Source-Positions','10',port]]) for i in [7,8]]
        return values['10',port],a,b
    ref,a,b=target('motor')
    opened,d,e=target('motor_open')
    assert np.array_equal(a,b) and np.array_equal(ref,np.arange(13)%2==0)
    output=[]
    for r in inputs:
        g=r['group'];hz=int(r['Hz'])
        if r['return_ksi']=='0':continue
        assert max(float(r[x]) for x in ('max_rise_delta_s','max_fall_delta_s'))<1.e-9
        tr=float(r['first_s'])+np.arange(int(r['pulses']))*float(r['period_ms'])/1000
        assert abs(tr[-1]-float(r['last_s']))<1e-9
        for method in (['MATLAB'] if hz==8000 else [])+['PulseLib','NArticleNeuron']:
            rate=0 if method=='MATLAB' else hz
            def patterns(key,cell,allowance=0.):
                t=np.array(spikes[key,method,rate,cell])
                assert len(t)>1 and np.all(np.diff(t)>0)
                c=(np.searchsorted(t,tr[1:]+allowance)-np.searchsorted(t,tr[:-1]-allowance)).clip(min=0)
                return np.lib.stride_tricks.sliding_window_view(c,13)
            on=patterns(g,'Motor')
            off=patterns(g[:-1]+'0','Motor')
            ren=patterns(g,'Renshaw')
            ro=patterns(g[:-1]+'0','Renshaw')
            exact=(on==ref).all(axis=1)
            other=(off==opened).all(axis=1)
            relaxed=((off>=d)&(off<=e)).all(axis=1)
            assert np.all(~other|relaxed)
            def incompatible(key,lo,hi):
                # Allow ±0.25 ms for each output front independently. Adjacent
                # cycles may even choose inconsistent directions (outer bound).
                least=patterns(key,'Motor',-.00025)
                most=patterns(key,'Motor',.00025)
                return (least>hi)|(most<lo)
            missed=incompatible(g,a,b)
            outside=incompatible(g[:-1]+'0',d,e)
            first=np.flatnonzero(exact)
            common=(on.sum(axis=1)==sum(ref))&(off.sum(axis=1)==sum(opened))
            output.append([g,method,rate,len(on),int(sum(exact)),int(sum(other)),int(sum(exact&other)),
                           int(sum(exact&relaxed)),int(sum(common)),int(np.min((on!=ref).sum(axis=1))),
                           int(first[0])+1 if len(first) else None,
                           int(missed.sum(axis=1).min()),int((missed|outside).sum(axis=1).min()),*[val for z in [on,off,ren,ro]
                           for val in (z.sum(axis=1).min(),z.sum(axis=1).max())]])
    table(prefix+'Cycle-Figure10','group method Hz windows closed_pattern open_pattern joint_pattern joint_relaxed joint_totals min_closed_mismatches first_closed_window min_closed_025ms min_joint_025ms motor_min motor_max open_min open_max renshaw_min renshaw_max renshaw_open_min renshaw_open_max',output)
    print(len(output),np.sum(np.array([r[3:9] for r in output]),axis=0))
def profile(values):
    records=defaultdict(list)
    with gzip.open(root/prefix/'Frame/NativeEdges/Profile/Full/Spikes.csv.gz','rt') as f:
        for x in csv.DictReader(f):
            assert x['group']=='Y2021T200K2'
            records[int(x['Hz']),x['implementation'],x['cell']].append(float(x['on_s']))
    result=[]
    inp=next(x for x in rows(prefix+'Frame/Inputs.csv') if x['group']=='Y2021T200K2')
    tr=float(inp['first_s'])+np.arange(int(inp['pulses']))*.02
    assert len(tr)==718 and abs(tr[-1]-14.49)<1e-10
    for (hz,method,cell),t in sorted(records.items()):
        if cell!='Motor':continue
        def windows(ts):
            assert np.all(np.diff(ts)>0)
            return np.lib.stride_tricks.sliding_window_view(counts(tr,ts),13)
        m=windows(t)
        r=windows(records[hz,method,'Renshaw'])
        # Independent check: compare individual events with every cycle boundary.
        totals=np.array([sum(left<=v<right for v in t) for left,right in zip(tr,tr[13:])])
        assert len(totals)==705 and np.array_equal(totals,m.sum(axis=1))
        expected=values['10','motor']
        definite=np.array([sum(left+.00025<=v<right-.00025 for v in t) for left,right in zip(tr,tr[1:])])
        forced=np.lib.stride_tricks.sliding_window_view(definite,13)
        result.append([hz,method,len(totals),min(totals),max(totals),min(r.sum(axis=1)),max(r.sum(axis=1)),
                       int(np.min((m!=expected).sum(axis=1))),int(np.min((forced>expected).sum(axis=1)))])
    assert len(result)==15
    table(prefix+'Cycle-Profile','Hz method windows motor_min motor_max renshaw_min renshaw_max min_different min_excess_025ms',result)

if __name__=='__main__':
    data,report=raster()
    short(data)
    long(data,report)
    profile(data)
