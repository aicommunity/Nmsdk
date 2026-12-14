"""Event timing and waveform error decomposition on the unshifted C3 clocks."""
from table2022_fine import *
from table2022_events import direct
import math

def feedback(t,on,off):
    assert len(on)==len(off) and np.all(off>on) and np.all(on[1:]>off[:-1])
    v=np.zeros_like(t)
    for start,stop in zip(on,off):
        v+=4*np.expm1(-np.clip(t-start,0,stop-start)/10)*np.exp(-np.maximum(t-stop,0)/10)
    return v

def iaf(hz,exact):
    # Either exact voltage or the grid channel's Euler step with midpoint synaptic current.
    # Both variants reset only at sample times.
    step=1000/hz
    x=-.03*(math.exp(-10) if exact else (1-step/10)**(hz//10))
    values=[];times=[]
    for i in range(hz//10):
        t=i*step
        if exact:x=direct(t,step,x,False,1,True,True,None,None)
        else:
            mid=t+step/2
            rho=-math.expm1(-min(mid,1))*math.exp(-max(mid-1,0)/5)
            x+=step*(-x/10+.014*4*rho*(1-rho))
        if x>=.015:
            times.append(t+step)
            x=-.03
        values.append(x-.07)
    return np.array(times),np.array(values)

def evaluate():
    mat=matlab()
    records=rows(out/'Runs.csv')
    allrates=(*cfg['rates_Hz'],*rates)
    falls=[];gaps=[];pairs=[];resets=[];edges=[]
    for hz in allrates:
        for b in subset():
            group=b['group']
            file=(out if hz in rates else dest/'Cpp')/f'{group}-{hz}.npz'
            with np.load(file) as raw:data=dict(raw)
            if hz in rates:
                logs=[r for r in records if r['group']==group and int(r['Hz'])==hz]
                assert [r['trial'] for r in logs]==['1','2'] and {r['sha256'] for r in logs}=={digest(data)}
            for profile,c in cases(b):
                case=c['id']
                base=[group,case,hz]
                x=sim_case(mat,group,c,profile)
                signals={'MATLAB':x,**{k:v for k,v in cpp_case(data,hz,c,profile)
                                       if k=='Article' or k.endswith('Midpoint')}}
                for i,k in enumerate(signals):
                    for j in list(signals)[i+1:]:
                        a,b2=signals[k],signals[j]
                        pairs.append(base+[k,j]+compare(measure(group,a),measure(group,b2),a,b2,hz))
                s,v,f=signals['IaFMidpoint' if case=='IaF' else 'BioMidpoint']
                keep=(s>1.e-8)&(s<=100+1.e-8)
                t=s[keep]
                u=np.interp(t,x[0],x[1])
                y=v[keep]
                err=y-u
                e=x[2][x[2]>=-1e-8]
                f=f[f>=-1e-8]
                for i in range(max(len(e),len(f))):
                    edges.append(base+[i+1,e[i] if i<len(e) else None,f[i] if i<len(f) else None,
                                       f[i]-e[i] if i<min(len(e),len(f)) else None])
                if case=='IaF':
                    grid,calc=iaf(hz,False)
                    exact,z=iaf(hz,True)
                    assert np.max(abs(y-calc))<1e-10
                    assert len(grid)==len(f) and max(abs(grid-f))<1e-8
                    for i in range(max(len(e),len(grid),len(exact))):
                        resets.append([hz,i+1,*[r[i] if i<len(r) else None for r in [e,exact,grid]],
                                       np.max(abs(y-calc)),np.max(abs(y-z)),np.max(abs(z-u))])
                    continue
                assert c['Nd']>0
                label='Fig8_'+case+'/CSNM LTZone'
                ts,level=mat['on',label,3]
                ts=1000*(ts-c['stimulus']['start'])
                down=ts[1:][np.diff((level>.5).astype(int))<0]
                down=down[down>=0]
                native=data['MC3_'+case+'.LTZone.SwitchOffset'][:,1]
                end=s[native>=0]+1000*(native[native>=0]-1/hz)
                end=end[end>=0]
                for i in range(max(len(down),len(end))):
                    falls.append(base+[i+1,down[i] if i<len(down) else None,end[i] if i<len(end) else None,
                                       end[i]-down[i] if i<min(len(down),len(end)) else None])
                control=feedback(t,f,end)-feedback(t,e,down)
                peak=np.argmax(abs(err))
                gaps.append(base+[len(e),len(f),t[peak],err[peak],control[peak],max(abs(err-control)),
                                  max(abs(control)),max(abs(err)),np.sqrt(np.mean(err**2))])
    for name,fields,values in [
        ('Pairs','group case Hz left right pre_match delta_count delta_first_ms frequency_pct delta_peak_au delta_peak_ms maximum_au rms_au first_gap_ms response_pass waveform_pass',pairs),
        ('Falls','group case Hz index matlab_ms midpoint_ms delta_ms',falls),
        ('Edges','group case Hz index matlab_ms midpoint_ms delta_ms',edges),
        ('Reset','Hz index matlab_ms exact_grid_ms midpoint_ms reconstruction_au integration_au grid_au',resets),
        ('Feedback','group case Hz matlab_count midpoint_count peak_time_ms total_at_peak_au feedback_at_peak_au residual_max_au feedback_max_au total_max_au rms_au',gaps)]:
        table(target+'/'+name,fields,values)

if __name__=='__main__':evaluate()
