"""Run sequentially from the SDK root. Each output folder is private to one process."""
import csv,json,hashlib,math,os,time
from native import *
from reference import published,simulate
from collections import defaultdict
from statistics import mean
import numpy as np
root=Path('Docs/Audit/Neuron-Models-Comparison')
spec=root/'Experiments/experiments.json'
exe=Path(os.environ.get('NM_CONSOLE','.lab/sandbox/Bin/Platform/Win/NeuroModelerConsole.exe')).resolve()
def table(name,header,rows):
    p=root/(name+'.csv')
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(header.split());w.writerows(rows)

def design():
    batches=[]
    def add(key,cases,source,series='C4',steps=(2000,4000,8000),end=.2,detail=False,bio2=False):
        batches.append(dict(group=key,publication=source,profile=series,frequency_hz=list(steps),stop_s=end,detail=detail,
                            native='Bio2' if bio2 else 'Bio',cases=cases))
    def case(name,n=1,d=0,k=1,mode=1,gain=1,**props):
        return dict(id=name,Ns=n,Nd=d,Nsyn=k,Mode=mode,Gain=gain,properties=props)
    for key,cs in list(groups.items()):
        add(key,[case(*c) for c in cs],'2022',steps=(2000,4000,8000,16000,32000),end=.4 if key=='Fig5' else .2)
    for key,cs in list(groups.items()):
        add('Grid_'+key,[case(*c,IntegrationMethod=1,LocateEvents=False) for c in cs],
            '2022','C5-grid',steps=(2000,4000,8000),end=.4 if key=='Fig5' else .2)
    add('Elements',[case('Single'),case('Lag',2,2),case('Ten',1,3,10),case('Relay',mode=0)],'2022','C4',(8000,),detail=True)
    add('Controls',[case('Legacy',1,0,1,1),case('Long',1,3,1,1)],'2022','C1',(8000,))
    add('Bio2',[case('Single'),case('Long',1,3),case('Relay',1,0,1,0)],'2022','C4',(8000,),bio2=True)
    add('SLX',[case('Gain',1,0,1,3,.3),case('Sum',2,0,UseAveragePotential=False),case('Mean',2,0)],'2022','C2',(8000,))
    add('Table',[case('Ksi',UsePresynapticInhibition=True),case('Relay',mode=0,UseGeneratorInertia=True),
                 case('Both',mode=0,UsePresynapticInhibition=True,UseGeneratorInertia=True)],'2022','C3',(8000,))
    add('Grid',[case('Euler',IntegrationMethod=1,LocateEvents=False),case('RK',LocateEvents=False),
                case('Zero',UseInitialPotential=True,InitialPotential=0.),case('R86',SynapseResistance=86e6)],'2022','C5',(8000,))
    hist=dict(ModelVariant=1,UseGeneratorInertia=True,PositiveRestPotential=1.,ThresholdOn=.0117,ThresholdOff=0.)
    add('SizeA',[case('L'+str(n),n,1,1,0,**hist) for n in (1,2,3)],'2015','C3',(4000,),.4)
    add('SizeB',[case('L'+str(n),n,1,1,0,**hist) for n in (4,5,6)],'2015','C3',(4000,),.4)
    add('N01',[case('Simple',1,0,1,0,**hist),case('Size',3,1,1,0,**hist),
               case('Preinh',1,0,1,0,UsePresynapticInhibition=True,**hist)],'N01','C3',(4000,),.4)
    for f in (10,20,50):
        cs=[case('Small',1,0,1,0,**hist),case('Large',3,0,1,0,**hist),case('Long',1,4,1,0,**hist),case('Deep',1,6,1,0,**hist)]
        for c in cs:c['stimulus']={'frequency':f}
        add('N02F'+str(f),cs,'N02','C3',(2000,),.6)
    for f in (10,25,50):
        cs=[case('Standard',2,MembraneCapacity=1e-9,**hist),case('Slow',2,MembraneCapacity=1e-8,**hist)]
        for c in cs:c['stimulus']={'frequency':f}
        add('N03F'+str(f),cs,'N03','C3',(2000,),.6)
    add('Factory',[case('Registered',mode=0),case('IaFDefault',mode=2)],'2022','C0',(8000,),.2)
    add('FactoryBio2',[case('Registered',mode=0)],'2022','C0',(8000,),.2,bio2=True)
    mask=dict(ModelVariant=1,UseGeneratorInertia=True,PositiveRestPotential=1.,ThresholdOn=.001,
              ThresholdOff=0.,FeedbackResistance=1e8,FeedbackCoefficient=1.7,SynapseResistance=1e8,
              SecretionTC=.001,DissociationTC=.01,UsePresynapticInhibition=True,InhibitionCoeff=2.)
    cs=[case('Fast',2,MembraneCapacity=1e-9,**mask),case('PaperX10',2,MembraneCapacity=1e-8,**mask),
        case('MaskX100',2,MembraneCapacity=1e-7,**mask)]
    for c in cs:c['stimulus']={'frequency':25}
    add('N03Mask',cs,'N03','C2',(2000,),.6)
    add('N02Mask',[case('Cell',1,0,1,0,**mask),case('Cell3',3,0,1,0,**dict(mask,FeedbackCoefficient=1.))],'N02','C2',(4000,),.4)
    spec.parent.mkdir(parents=True,exist_ok=True)
    spec.write_text(json.dumps(dict(units=dict(potential='dimensionless model coordinate, no factor of 1000',time='s',electrical_parameters='SI where applicable'),repeat=2,protocol='synchronous distal drive on first branch',
        stimulus=dict(start=.1,width=.001,frequency=5,amplitude=1),
        parameters_source='Parameters/Parameter-Mapping.csv; overrides in cases are explicit experimental settings',
        initial='rest except Mode 2/3 (reset), or explicit InitialPotential',
        signals=['input','potential','relay','event offset','channels','conductance','transmitter'],
        peak_window='after first edge, Fig5 first edge +5..100 ms',thresholds=dict(peak_au=.0005,delay_ms=.25,frequency_pct=1),
        batches=batches),indent=2),encoding='utf8')
    table('Experiments/Experiment-Matrix','group source profile family id Ns Nd Nsyn Mode Gain Hz repeat duration_s',
        [(b['group'],b['publication'],b['profile'],'IaF' if c['Mode']==2 else b['native'],c['id'],c['Ns'],c['Nd'],c['Nsyn'],c['Mode'],c['Gain'],hz,2,b['stop_s']) for b in batches for c in b['cases'] for hz in b['frequency_hz']])
def load(folder,name):
    return np.loadtxt(folder/'StatisticLog'/(name+'.txt'),ndmin=2)
def traces(folder,c,hz,group):
    uid=c['id']
    pulse=load(folder,'PGenerator.Output')
    edge=np.flatnonzero(pulse[:,2]>0)[0]
    t=(np.arange(len(pulse))-edge+1)*1000/hz
    native=load(folder,'N'+uid+'.LTZone.OutputPotential')
    relay=load(folder,'N'+uid+'.LTZone.Output')
    ref=load(folder,uid+'.Output')
    assert all(len(a)==len(pulse) and np.isfinite(a).all() and np.array_equal(a[:,0],pulse[:,0]) for a in (native,relay,ref))
    # Rdk time tags have microsecond resolution. Integration uses 1/TimeStep.
    clock_step=(1000000//hz)*1e-6
    assert np.allclose(np.diff(pulse[:,1]),clock_step,rtol=0,atol=1.e-11)
    assert np.array_equal(pulse[:,0],np.arange(len(pulse)))
    assert pulse[edge:edge+hz//1000,2].min()>0
    assert pulse[edge+hz//1000,2]==0
    v=native[:,2]
    u=ref[:,2]
    high=relay[:,2]>0
    on=np.flatnonzero(high & ~np.r_[False,high[:-1]])
    raw=np.flatnonzero(ref[:,3]>0)
    native_times=t[on]
    ref_times=t[raw]-1000/hz+1000*ref[raw,4]
    cut=(t>=5)&(t<=100) if group.endswith('Fig5') else t>0
    def stats(x,events):
        ev=events[events>=0];peak=np.flatnonzero(cut)[x[cut].argmax()]
        return [x[peak],t[peak],len(ev),ev[0] if ev.size else None,1000/np.diff(ev).mean() if len(ev)>1 else None,
                x[-1],len(events)-len(ev),';'.join('%.10g'%a for a in ev)]
    ns=stats(v,native_times);rs=stats(u,ref_times)
    diff=v[t>0]-u[t>0]
    gap=abs(ns[0]-rs[0])
    delay=abs(ns[3]-rs[3]) if ns[3]!=None and rs[3]!=None else None
    freq=abs(ns[4]/rs[4]-1)*100 if ns[4]!=None and rs[4] else None
    ok=gap<=.0005 and ns[2]==rs[2] and ns[6]==rs[6] and (delay is None or delay<=.25) and (freq is None or freq<=1)
    fig=group.removeprefix('Grid_')
    target=published(fig,uid,c['Ns'],c['Nd'],c['Nsyn']) if fig.startswith('Fig') else None
    # Legacy digitization and Python use a scale of 1000 for potential only.
    if target is not None and not fig.startswith('Fig8'):target/=1000.
    pre=ns[3] if fig.startswith('Fig8') else ns[0]
    post=rs[3] if fig.startswith('Fig8') else rs[0]
    return np.column_stack((pulse[:,1],t,pulse[:,2],v,relay[:,2],u,ref[:,3:5])),ns,rs,[gap,delay,freq,np.max(abs(diff)),np.sqrt(np.mean(diff**2)),target,pre,post,ok]
def run(base,selection):
    config=json.loads(spec.read_text())
    for b in config['batches']:
        group=b['group']
        if selection and group not in selection:continue
        for hz in b['frequency_hz']:
            for trial in range(1,config['repeat']+1):
                folder=base/group/f'{hz}-{trial}'
                if (folder/'verified.json').exists():continue
                if folder.exists():raise RuntimeError('Incomplete run: '+str(folder))
                start=time.time()
                assemble(folder,group,hz,b['cases'],b['profile'],b['native']=='Bio2',b['detail'])
                if os.environ.get('NM_DIRECT')=='1':
                    execute(exe,folder,[],folder/'console.log',dict(os.environ,NMSDK_EDUCATION_STEPS=str(round(hz*b['stop_s']))))
                else:execute(exe,folder,['-s','-t',str(b['stop_s']),'-S','-x'],folder/'console.log')
                hashes={}
                for c in b['cases']:
                    x,a,r,delta=traces(folder,c,hz,group)
                    assert len(x)==round(hz*b['stop_s']),len(x)
                    hashes[c['id']]=hashlib.sha256(x.tobytes()).hexdigest()
                    print(group,hz,trial,c['id'],round(a[0],8),round(r[0],8),a[2],r[2],round(time.time()-start,1),flush=True)
                if trial==2:assert hashes==json.loads((folder.parent/f'{hz}-1'/'verified.json').read_text())
                (folder/'verified.json').write_text(json.dumps(hashes))
def report(base):
    ms=[];ds=[];conv=[];refcheck=[];plots={}
    tr=root/'Results/Traces'
    tr.mkdir(exist_ok=True,parents=True)
    for b in json.loads(spec.read_text())['batches']:
        group=b['group']
        for c in b['cases']:
            prev={}
            for hz in b['frequency_hz']:
                for trial in (1,2):
                    folder=base/group/f'{hz}-{trial}'
                    if not (folder/'verified.json').exists():continue
                    x,a,r,delta=traces(folder,c,hz,group)
                    for name,stats,cols in [('PulseLib',a,[0,1,2,3,4]),('NArticleNeuron',r,[0,1,2,5,6,7])]:
                        ms.append([group,c['id'],hz,trial,name,*stats,hashlib.sha256(x[:,cols].tobytes()).hexdigest()])
                        if trial==1:
                            if name in prev:
                                old=prev[name]
                                conv.append([group,c['id'],name,hz,abs(stats[0]-old[0]),stats[2]-old[2],abs(stats[3]-old[3]) if stats[3]!=None and old[3]!=None else None])
                            prev[name]=stats
                    if trial==1:
                        ds.append([group,c['id'],hz,*delta])
                        np.savetxt(tr/f'{group}-{c["id"]}-{hz}.csv.gz',x,fmt='%.17g',delimiter=',',header='start_s,relative_end_ms,input,native_au,level,reference_au,event,offset_s',comments='')
                        if group.startswith('Fig') and hz==8000:
                            independent=simulate(tuple(c[t] for t in ('id','Ns','Nd','Nsyn','Mode','Gain')))
                            if not group.startswith('Fig8'):independent/=1000.
                            refcheck.append([group,c['id'],delta[-2],independent,abs(delta[-2]-independent)])
    table('Results/Measurements','group case hz trial implementation peak_au peak_time_ms count first_ms frequency_Hz final_au prestimulus_events events_ms sha256',ms)
    table('Results/Comparison','group case hz peak_difference_au delay_difference_ms frequency_difference_pct max_abs_au rms_au paper_estimate native reference match',ds)
    table('Convergence/Convergence','group case implementation hz peak_change_au count_change delay_change_ms',conv)
    table('Reference-Neuron/Python-Check','group case reference independent abs_difference',refcheck)
    print(len(ms),len(ds),len(conv))
if __name__=='__main__':
    if sys.argv[1]=='design':design()
    else:globals()[sys.argv[1]](Path(sys.argv[2]).resolve(),*([sys.argv[3:]] if sys.argv[1]=='run' else []))
