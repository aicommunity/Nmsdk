"""Direct Simulink to PulseLib and NArticleNeuron, with a common observation interval."""
from matlab_results import Run,events,discover
from campaign import root,table,csv,np,sys,Path,json,spec,published
from simulink import structure,first_figure,b
import math
directory='MATLAB/Direct/'
def mapping(derived):
    if derived:
        for i in json.loads(spec.read_text())['batches']:
            group=i['group']
            if not group.startswith('Fig'):continue
            for c in i['cases']:
                case=c['id']
                if group=='Fig5':
                    name='IaF' if case=='IaF' else 'Zone1'
                else:
                    name=group.split('_')[0]+'_'+case+'/CSNM LTZone'
                yield group,case,name,1 if case=='IaF' else 2,('Stimulus' if group=='Fig5' else 'Distal'),'paper'
        for d in range(4):
            yield 'Fig8_S2','S2D'+str(d),f'Sum_S2D{d}/CSNM LTZone',2,'Distal','sum'
        yield 'Fig8_S2','S2D2','Near_S2D2/CSNM LTZone',2,'Distal','proximal'
        yield 'Fig8_S2','S2D2','NearSum_S2D2/CSNM LTZone',2,'Distal','proximal_sum'
        yield 'Fig5','CSNM','Zone2',2,'Stimulus','gain1'
        yield 'Fig6_S1','S1D0','Ksi_S1D0/CSNM LTZone',2,'Distal','ksi'
        yield 'Fig8_S1','S1D0','KsiRelay_S1D0/CSNM LTZone',2,'Distal','ksi'
    else:
        for _,name,port,arm,case,_,stim,_ in first_figure():
            yield 'Fig5',case,name,port,stim,arm
        for _,name,_,_,n,d,k,_,_,stim,_,_,group,case in structure():
            if d<=3:yield group,case,name,3,b[stim]['name'],'original'

def peak(t,x,start):
    indices=np.flatnonzero((t>=start-1e-8)&(t<=100+1.e-8))
    j=indices[np.argmax(x[indices])]
    return x[j],t[j]
def stats(ev):
    return [len(ev),ev[0] if len(ev) else None,1000/np.diff(ev).mean() if len(ev)>1 else None]
def window(ev):
    return ev[(ev>=-1.e-8)&(ev<=100+1.e-8)]
def subtract(x,y):
    return x-y if x is not None and y is not None else None
def process(run,measure,pairs,graphs,trace_group="Traces",cpp_hz=None):
    derived=run.mode=='B_matrix'
    units=json.loads(spec.read_text())
    cases={(i['group'],c['id']):c for i in units['batches'] for c in i['cases']}
    hz=cpp_hz or run.hz or 32000
    for group,case,name,port,source,variant in mapping(derived):
        if (trace_group=='ZeroStart' or cpp_hz) and variant!='paper':continue
        c=cases[group,case]
        ts,pulse=run.read(source)
        front=events(ts,pulse)[0]
        width=1000*(ts[(ts>front)&(pulse<.5)][0]-front)
        if derived:assert abs(width-1)<1.e-8
        tx,u=run.read(name,port)
        t=(tx-front)*1000
        assert t[0]<0 and t[-1]>99.999
        point='relay'
        zone=name if port==2 else name+'/CSNM LTZone'
        if case=='IaF':
            point='IaF reset'
            ev=t[1:][np.diff(u)<-.02]
        elif any(q['block'].partition('/')[2].strip()==zone and int(q['port'])==3 for q in run.ports):
            tev,feedback=run.read(zone,3)
            ev=(events(tev,feedback)-front)*1000
        elif derived and variant=='paper' and group.startswith(('Fig6','Fig7')):
            # paper2022.m sets the threshold to 10 for these subthreshold sweeps.
            if not np.all(u < 10):
                raise ValueError(f'Cannot infer disabled relay for {name}')
            point='disabled'
            ev=np.empty(0)
        else:
            # Original masked subsystems expose potential only. Extract
            # first sampled attainment of threshold. Never infer a relay
            # time from the subsequent potential minimum.
            point='threshold sample'
            ev=(events(tx,u,-.055-1.e-10)-front)*1000
        pre=int((ev<-1.e-8).sum())
        ev=window(ev)
        start=5 if group=='Fig5' else 0
        high,when=peak(t,u,start)
        row=[run.key,group,case,variant]
        count,first,freq=stats(ev)
        measure.append(row+[name,source,front,width,u[0],u[np.flatnonzero(t<0)[-1]],high,when,
                            point,pre,count,first,freq,';'.join('%.11g'%q for q in ev)])
        delay=group.startswith('Fig8')
        graph=published(group,case,c['Ns'],c['Nd'],c['Nsyn'])/(1 if delay else 1000)
        actual=first if delay else high
        graphs.append(row+['ms' if delay else 'au',graph,actual,subtract(actual,graph)])
        data=np.loadtxt(root/f'Results/{trace_group}/{group}-{case}-{hz}.csv.gz',delimiter=',',skiprows=1)
        clock=data[:,1]
        cut=(clock>0)&(clock<=100+1.e-8)
        obs=np.interp(clock[cut],t,u)
        for impl,col in [('PulseLib',3),('NArticleNeuron',5)]:
            if col==3:
                if data.shape[1]==10 and case!='IaF' and trace_group in ('Midpoint/S3','Midpoint/S4'):
                    on=data[:,8]>=0
                    ce=clock[on]+1000*(data[on,8]-1/hz)
                else:
                    ce=events(clock,data[:,4])
            else:
                fired=data[:,6]>0
                ce=clock[fired]+1000*(data[fired,7]-1/hz)
            n,lag,f=stats(window(ce))
            v=data[:,col]
            d=v[cut]-obs
            margin=abs(d)>.0005
            m,at=peak(clock,v,start)
            rel=100*(f/freq-1) if freq and f else None
            delta=subtract(lag,first)
            ok=(abs(width-1)<1.e-8 and count==n and abs(m-high)<=.0005
                and (count==0 or abs(delta)<=.25) and (count<=1 or abs(rel)<=1))
            pairs.append(row+[impl,hz,width,pre,int((ce<0).sum()),count,n,first,lag,delta,freq,f,rel,high,m,m-high,
                at-when,np.max(abs(d)),np.sqrt(np.mean(d*d)),clock[cut][margin][0] if margin.any() else None,ok])
    print(run.key,len(measure),flush=True)

def main(paths):
    rows=[];pairs=[];figures=[];zero=[]
    for base in paths:
        for run in discover(base):
            if 'Neuroinfo21Msk' not in run.model:continue
            process(run,rows,pairs,figures)
            if run.mode=='B_matrix' and not run.hz and (root/'Results/ZeroStart/Repeat.csv').is_file():
                process(run,[],zero,[],'ZeroStart')
    prefix='series group case variant '
    table(directory+'Measurements2022',prefix+'block stimulus front_s width_ms initial_au pre_input_au peak_au peak_ms event_source pre_events count first_ms frequency_Hz events_ms',rows)
    header=prefix+'implementation cpp_Hz width_ms pre_matlab pre_cpp matlab_count cpp_count matlab_first_ms cpp_first_ms delta_first_ms matlab_Hz cpp_ISI_Hz delta_frequency_pct matlab_peak_au cpp_peak_au delta_peak_au delta_peak_time_ms max_abs_au rms_au first_error_over_0005_ms response_pass'
    table(directory+'Comparison2022',header,pairs)
    if zero:
        assert len(zero)==72
        table('Results/ZeroStart/Comparison',header,zero)
        for impl in ['PulseLib','NArticleNeuron']:
            sub=[p for p in zero if p[4]==impl]
            print(impl,'zero-initialized',sum(bool(p[-1]) and p[7]==p[8] for p in sub))
    table(directory+'Graphs2022',prefix+'unit graph matlab delta',figures)
    summary=[]
    for key in sorted({p[0] for p in pairs}):
        for impl in ['PulseLib','NArticleNeuron']:
            sub=[p for p in pairs if p[0]==key and p[3]=='paper' and p[4]==impl]
            if sub:
                assert len(sub)==36
                response=sum(bool(p[-1]) for p in sub)
                strict=sum(bool(p[-1]) and p[7]==p[8] for p in sub)
                summary.append([key,impl,sub[0][5],response,strict,
                    sum(p[9]==p[10] for p in sub),
                    max(abs(p[19]) for p in sub),
                    max(abs(p[13]) for p in sub if p[13] is not None),
                    max((abs(p[16]) for p in sub if p[16] is not None),default=None),
                    max(p[21] for p in sub)])
                print(key,impl,response,'of',len(sub),'with pre-events',strict)
    table('Convergence/MATLAB2022','series implementation cpp_Hz response_pass including_pre_event_counts counts_equal worst_peak_delta_au worst_first_delta_ms_if_both worst_frequency_pct_if_both worst_waveform_delta_au',summary)
if __name__=='__main__':main([Path(p) for p in sys.argv[1:]])
