"""Direct IaF control: replace only the synapse in the stock PulseLib network."""
import gzip
from midpoint import prepare,batches,capture,trace,read,save,setp,Path,exe,sys,digest
from coarse_response import np,prefix,table,readrows,out,rates,peak,hashlib

def run(base):
    base.mkdir(parents=True)
    b,=[b for b in batches if b['group']=='Fig5']
    c,=[q for q in b['cases'] if q['id']=='IaF']
    syn='NPulseSynapseMidpoint'
    samples=readrows(out/'Sampling/IaF-Steps.csv')
    old={int(r['cpp_Hz']):r for r in readrows(out/'Comparison.csv') if
         r['case']=='IaF' and r['stage']=='4' and r['implementation']=='PulseLib'}
    records=[];metrics=[]
    for hz in rates:
        target=old[hz]
        prior=np.loadtxt(out/f'S4/Fig5-IaF-{hz}.csv.gz',delimiter=',',skiprows=1)
        for method in ('sequential','mid_m'):
            check=np.array([float(r['potential_au']) for r in samples if r['method']==method and int(r['Hz'])==hz])
            for trial in (1,2):
                d=base/method/f'{hz}-{trial}'
                prepare(d,b,hz,4)
                for filename in ('Model_00.xml','Parameters_00.xml'):
                    f=d/filename
                    tree=read(f)
                    soma=tree.find('Model/Components/NIaF/Components/Soma1')
                    s=soma.find('Components/ExcSynapse1')
                    assert s.get('Class')=='NSynapseIaF'
                    if method=='mid_m':
                        setp(soma,SynapseClassName=syn)
                        s.set('Class',syn)
                        save(f,tree)
                capture(exe,d,round(hz*b['stop_s']))
                x=trace(d,c,hz,4)
                assert np.array_equal(x[:,[0,1,2,5,6,7]],prior[:,[0,1,2,5,6,7]])
                if method=='sequential':assert np.array_equal(x,prior)
                err=max(abs(x[x[:,1]>1.e-8,3][:len(check)]-check))
                assert err<1.e-12,(hz,method,err)
                sha=hashlib.sha256(x.tobytes()).hexdigest()
                records.append([hz,method,trial,digest(exe),sha,err])
                if trial==1:
                    first=x
                    continue
                assert np.array_equal(first,x)
                path=out/f'Sampling/IaF-{method}-{hz}.csv.gz'
                with path.open('wb') as fp,gzip.GzipFile(filename='',fileobj=fp,mode='wb',mtime=0) as z:
                    np.savetxt(z,x,fmt='%.17g',delimiter=',',comments='',
                      header='end_s,relative_end_ms,input,native_au,level,reference_au,event,offset_s,native_on_s,native_off_s')
                assert np.array_equal(np.loadtxt(path,delimiter=',',skiprows=1),x)
                ev=x[np.diff(x[:,4],prepend=0)>.5,1]
                assert len(ev)==1 and abs(ev[0]-len(check)*1000/hz)<1.e-8
                high,at=peak(x[:,1],x[:,3],5)
                lag=ev[0]-float(target['matlab_first_ms'])
                delta=high-float(target['matlab_peak_au'])
                passed=abs(lag)<=.25 and abs(delta)<=.0005
                metrics.append([hz,method,ev[0],lag,high,at,delta,passed])
                print(*metrics[-1],flush=True)
    table(prefix+'Native-Runs','Hz method trial console_sha256 numeric_sha256 max_prereset_error_au',records)
    table(prefix+'Native','Hz method first_ms delta_first_ms peak_au peak_ms delta_peak_au response_pass',metrics)

if __name__=='__main__':
    run(Path(sys.argv[1]).resolve())
