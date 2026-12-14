"""IaF with a midpoint synapse and a same-step reset. Preserve legacy grid behaviour."""
from coarse_native import *
from coarse_response import threshold,rest,tm,drive,exp
import shutil

def configure(d,b,hz,method):
    prepare(d,b,hz,4)
    for filename in ('Model_00.xml','Parameters_00.xml'):
        f=d/filename
        tree=read(f)
        cell=tree.find('Model/Components/NIaF')
        soma=cell.find('Components/Soma1')
        syn=soma.find('Components/ExcSynapse1')
        channel=soma.find('Components/ExcChannel')
        zone=cell.find('Components/LTZone')
        setp(cell,LTZoneClassName='NPulseLTZoneIaFGrid')
        zone.set('Class','NPulseLTZoneIaFGrid')
        setp(soma,ExcChannelClassName='NPulseChannelIaFGrid')
        channel.set('Class','NPulseChannelIaFGrid')
        setp(channel,SpikeThreshold=threshold)
        if method in ('midpoint','lagged'):
            setp(soma,SynapseClassName='NPulseSynapseMidpoint')
            syn.set('Class','NPulseSynapseMidpoint')
            setp(channel,UseMidpointCurrent=method=='midpoint')
        save(f,tree)

def replay(x,hz,method):
    m=last=0.
    h=1/hz
    v=-.1
    errors=[]
    for row in x:
        a=row[2]
        tau=.001 if a else .005
        if method=='legacy':
            m+=h*(a-m)/tau
            current=m
        else:
            current=a+(m-a)*exp(-h/(2*tau))
            m=a+(m-a)*exp(-h/tau)
        use=current if method=='midpoint' else last
        v+=h*((rest-v)/tm+drive*use)
        last=current
        assert (v>=threshold)==bool(row[4])
        if v>=threshold:v=-.1
        errors.append(abs(v-row[3]))
    assert max(errors)<1.e-12,max(errors)
    return max(errors)

def grid(base,previous):
    base.mkdir(parents=True)
    b,=[b for b in batches if b['group']=='Fig5']
    c,=[q for q in b['cases'] if q['id']=='IaF']
    old={int(r['cpp_Hz']):r for r in readrows(out/'Comparison.csv') if
         r['case']=='IaF' and r['stage']=='4' and r['implementation']=='PulseLib'}
    records=[];metrics=[]
    for hz in rates:
        target=old[hz]
        prior=np.loadtxt(out/f'S4/Fig5-IaF-{hz}.csv.gz',delimiter=',',skiprows=1)
        for method in ('midpoint','legacy','lagged'):
            for trial in ((0,1,2) if method=='legacy' else (1,2)):
                d=base/method/f'{hz}-{trial}'
                configure(d,b,hz,method)
                app=exe if trial else previous
                if trial==1 and method=='midpoint':
                    shutil.copytree(d,base/'Inputs'/str(hz))
                capture(app,d,round(hz*b['stop_s']))
                x=trace(d,c,hz,4)
                assert np.array_equal(x[:,[0,1,2,5,6,7]],prior[:,[0,1,2,5,6,7]])
                err=replay(x,hz,method)
                sha=hashlib.sha256(x.tobytes()).hexdigest()
                records.append([hz,method,trial,digest(app),sha,err])
                if trial==0:
                    legacy=x
                    continue
                if method=='legacy':assert np.array_equal(x,legacy)
                if trial==1:
                    first=x
                    continue
                assert np.array_equal(first,x)
                path=out/f'Sampling/Grid-{method}-{hz}.csv.gz'
                with path.open('wb') as fp,gzip.GzipFile(filename='',fileobj=fp,mode='wb',mtime=0) as z:
                    np.savetxt(z,x,fmt='%.17g',delimiter=',',comments='',
                      header='end_s,relative_end_ms,input,native_au,level,reference_au,event,offset_s,native_on_s,native_off_s')
                assert np.array_equal(np.loadtxt(path,delimiter=',',skiprows=1),x)
                ev=x[np.diff(x[:,4],prepend=0)>.5,1]
                assert len(ev)==1 and 0<ev[0]<100
                high,at=peak(x[:,1],x[:,3],5)
                lag=ev[0]-float(target['matlab_first_ms'])
                delta=high-float(target['matlab_peak_au'])
                passed=abs(lag)<=.25 and abs(delta)<=.0005
                metrics.append([hz,method,ev[0],lag,high,at,delta,passed])
                print(*metrics[-1],flush=True)
    table(prefix+'Grid-Runs','Hz method trial console_sha256 numeric_sha256 max_replay_error_au',records)
    table(prefix+'Grid','Hz method first_ms delta_first_ms peak_au peak_ms delta_peak_au response_pass',metrics)

if __name__=='__main__':
    grid(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
