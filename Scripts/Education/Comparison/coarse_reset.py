"""IaF: separate synaptic integration and observed reset latency in the stored S4 test."""
from coarse_response import out,prefix,table,readrows,rates,rest,threshold,tm,drive,peak,np,exp,hashlib

def main():
    hashes={(int(r['Hz']),r['method'],int(r['trial'])):r['numeric_sha256']
            for r in readrows(out/'Sampling/Native-Runs.csv')}
    matlab={int(r['cpp_Hz']):float(r['matlab_peak_au']) for r in readrows(out/'Comparison.csv')
            if r['case']=='IaF' and r['stage']=='4' and r['implementation']=='PulseLib'}
    rows=[]
    for hz in rates:
        h=1/hz
        for method in ('sequential','mid_m'):
            data=np.loadtxt(out/f'Sampling/IaF-{method}-{hz}.csv.gz',delimiter=',',skiprows=1)
            for trial in (1,2):assert hashlib.sha256(data.tobytes()).hexdigest()==hashes[hz,method,trial]
            x=data[data[:,1]>1.e-8]
            first,=np.flatnonzero(np.diff(x[:,4],prepend=0)>.5)
            reset,=np.flatnonzero(x[:,3]==-.1)
            assert reset-first==2
            assert np.flatnonzero(x[:,3]>=threshold)[0]==first
            for delay in (2,1,0):
                # Before the first impulse the source is at rest. The single reset
                # is imposed on the specified grid point, leaving the input unchanged.
                m,v=0.,rest
                values=[]
                for i,row in enumerate(x):
                    a=row[2]
                    tau=.001 if a else .005
                    if method=='sequential':
                        m+=h*(a-m)/tau
                        g=m
                    else:
                        g=a+(m-a)*exp(-h/(2*tau))
                        m=a+(m-a)*exp(-h/tau)
                    v+=h*((rest-v)/tm+drive*g)
                    if i==first+delay:v=-.1
                    values.append(v)
                values=np.array(values)
                assert np.max(values[first+delay:])<threshold
                err=np.max(abs(values-x[:,3])) if delay==2 else None
                if delay==2:assert err<1.e-12
                high,t=peak(x[:,1],values,5)
                rows.append([hz,method,delay,x[first,1],x[first+delay,1],high,t,high-matlab[hz],
                             abs(high-matlab[hz])<=.0005,err])
    table(prefix+'Reset','Hz method lag_steps first_ms reset_ms peak_au peak_ms delta_peak_au peak_pass max_replay_error_au',rows)
    for r in rows:
        if r[0]<=8000:print(*r[:3],round(r[7],8),r[8])

if __name__=='__main__':main()
