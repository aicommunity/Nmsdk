"""Exact switching map of the N02 soma and generator after settling of the input."""
import math,sys,hashlib
import numpy as np
from pathlib import Path
from retention import read,src,out,csv

dest=out/'Cycle'
def crossing(v,z,target,tau,threshold):
    # The observed soma time constants are greater than the filter time.
    g=.005
    assert tau>g and (z-threshold)*(target-threshold)<0
    def state(t):
        a,b=math.exp(-t/tau),math.exp(-t/g)
        return (target+(v-target)*a,
                target+(z-target)*b+(v-target)*tau/(tau-g)*(a-b))
    lo,hi=0.,tau
    while (state(hi)[1]-threshold)*(target-threshold)<0:
        hi*=2
        assert hi<1000*tau
    for _ in range(60):
        m=(lo+hi)/2
        if (state(m)[1]-threshold)*(target-threshold)>0: hi=m
        else:lo=m
    v1,z1=state(hi)
    assert abs(z1-threshold)<1e-12
    return hi,v1

def periodic(q,c):
    if q<=.001:return None
    assert q<3.4
    tau=.01*c
    def cycle(v):
        on,w=crossing(v,.001,q-3.4,10*tau,0.)
        off,u=crossing(w,0.,q,tau,.001)
        return u,on,off,w
    low,high=.001,q
    for _ in range(54):
        mid=(low+high)/2
        if cycle(mid)[0]>mid:low=mid
        else:high=mid
    v,on,off,w=cycle(high)
    assert abs(v-high)<1e-12 and w<0 and .001<v<q
    factor=math.exp(-on*(200+1/(10*tau))-off*(200+1/tau))
    return v,w,on,off,factor

def signal_input(folder):
    mode='MS_grid_tol'
    r,=[r for r in read(src/'Signals.csv') if r['mode']==mode and
        r['block'].endswith('/Two-output Pulse Generator') and r['port']=='1']
    for rep in [1,2]:
        p=folder/'ms01MS_grid/015'/f'{mode}_0_{rep}'/r['file']
        assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256_both']
    t,u=np.loadtxt(p,delimiter=',').T
    assert set(u)=={0.,1.}
    for change,offset in [(1,0),(-1,.001)]:
        np.testing.assert_allclose(t[1:][np.diff(u)==change],5+.3*np.arange(7)+offset,atol=1e-10,rtol=0.)
    return t,u

def measured(folder,case,block,c):
    reset=case.startswith('Reset')
    mode=case+'_tol' if reset else 'MS_grid_tol'
    base=folder/('ms03reset/014' if reset else 'ms01MS_grid/015')
    def signal(port):
        r,=[r for r in read(src/'Signals.csv') if r['mode']==mode and
            r['block'].split('/',1)[1]==block and int(r['port'])==port]
        for rep in [1,2]:
            d=base/f'{mode}_0_{rep}'
            file=d/r['file']
            assert hashlib.sha256(file.read_bytes()).hexdigest()==r['sha256_both']
            masks={(x['Block'].split('/',1)[1],x['Mask']):x['Value'] for x in read(d/'masks.csv')}
            if reset:
                masks={(block+'/'+r['block'],r['key']):r['mdl_value']
                       for r in read(src.parent.parent/'Parameters/Coupling-Masks.csv')
                       if r['series']=='014' and r['path']=='Multistate Cells/'+block}
            for sub,settings in [('LTZone',dict(IT=.005,FB=1.7,T=.001,NM=1)),
                                 ('Simple Membrane',dict(ACm=c*1e-9,ECm=c*1e-9,ARm=1e7,ERm=1e7,ARFm=1e8,ERFm=1e8))]:
                for k,v in settings.items():
                    assert math.isclose(float(masks[block+'/'+sub,k]),v,rel_tol=1e-14)
        return np.loadtxt(file,delimiter=',').T
    t,y=signal(2 if reset else 1)
    tq,q=signal(3)
    assert np.array_equal(t,tq)
    if not reset:
        ti,u=signal_input(folder)
        assert np.array_equal(t,ti)
    return t,q,t[1:][np.diff((y>.5).astype(int))>0]

def write(file,keys,records):
    with (dest/(file+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([keys.split(),*records])

def main(folder):
    dest.mkdir(exist_ok=True)
    controls=[]
    records=[]
    def measure(case,block,c,model,hz,q,t,y,events):
        start=.6 if case.startswith('Reset') else 7.5
        window=events[events>=start]
        result=periodic(q,c)
        if result is None:
            assert len(window)==0
            records.append([case,block,model,hz,q,y[-1],len(window),events[-1],*['']*6])
            return
        assert len(window)>=3
        v,w,on,off,factor=result
        pred=on+off
        measured=np.diff(window)
        records.append([case,block,model,hz,q,y[-1],len(window),events[-1],
                        1000*pred,1000*measured[-1],1000*max(abs(measured-pred)),
                        100*(pred/measured.mean()-1),1000*(window[-1]-window[0]-pred*len(measured)),np.ptp(y[t>=start])])
    for row in read(out/'Agreement.csv'):
        if not row['implementation'].startswith('MATLAB_'):continue
        case=row['case']
        block=row['implementation'][7:]
        c=100 if block in ('MS_Body100','MS_Both10','MS_Both100') else 1
        q=float(row['python80_Q'])
        t,y,events=measured(folder,case,block,c)
        assert y[-1]==float(row['final_Q'])
        result=periodic(q,c)
        controls.append([case,block,c,q,float(row['tail_bound']),*(result or ['']*5)])
        measure(case,block,c,'Simulink',0,q,t,y,events)
        if not case.startswith('Reset'):continue
        for hz in (8000,16000,32000,64000):
            d=out if hz==64000 else src
            with np.load(d/f'{case}-Multi-{hz}.npz') as data:
                key=hashlib.sha256()
                for k in sorted(data):
                    key.update(k.encode())
                    key.update(data[k].tobytes())
                assert [r['numeric_sha256'] for r in read(d/'Repeat.csv')
                        if r['group']==case and int(r['Hz'])==hz]==[key.hexdigest()]*2
                t=data['end_s']
                for model,pre in [('PulseLib',''),('NArticleNeuron','ref_')]:
                    active=data['ref_event']>0 if pre else data['on_s']>=0
                    offset=data['ref_offset_s'] if pre else data['on_s']
                    measure(case,block,c,model,hz,q,t,data[pre+'distal_au'],t[active]-1/hz+offset[active])
    assert len(controls)==8 and len(records)==32
    assert sum(r[6]==0 for r in records)==9
    assert all(abs(r[10])<.001 and abs(r[11])<.02 for r in records if r[6])
    write('Cycle','case block body_nF Q80 tail_bound V_on V_off on_s off_s derivative',controls)
    write('Intervals','case block model Hz Q80 observed_Q count_window last_s predicted_ms last_interval_ms max_error_ms freq_error_pct accumulated_ms Q_span',records)
    for r in records:
        if r[2]=='Simulink':print(r[0],r[1],r[6],*r[8:12])

if __name__=='__main__':main(Path(sys.argv[1]))
