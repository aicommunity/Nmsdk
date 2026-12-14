"""Compare each numerical treatment against the *same* adaptive Simulink run."""
from campaign import csv,sys,Path,root,table,np,hashlib
from matlab2022 import process
from matlab_results import events
from midpoint import out
import gzip

def readrows(path):
    with path.open(encoding='utf-8-sig') as file:return list(csv.DictReader(file))

class Stored:
    mode='B_matrix'
    hz=0
    key='101-B_matrix-0'
    location=root/'MATLAB/Direct'
    def __init__(self):
        self.ports=readrows(self.location/'Ports/101/ports.csv')
        self.hashes={q['signal']:q['first_sha256'] for q in readrows(self.location/'Signal-Repeat.csv') if q['series']==self.key}
    def read(self,name,port=1):
        key,=[q['key'] for q in self.ports if q['block'].partition('/')[2].strip()==name and int(q['port'])==port]
        path=self.location/'Signals'/self.key/(key+'.csv.gz')
        assert hashlib.sha256(gzip.decompress(path.read_bytes())).hexdigest()==self.hashes[key]
        return np.loadtxt(path,delimiter=',').T

def compare():
    run=Stored()
    old=readrows(root/'Results/ZeroStart/Comparison.csv')
    header=list(old[0])
    rows=[];summary=[];change=[]
    previous={r['case']+'-'+r['group']:r for r in old if r['implementation']=='PulseLib'}
    for stage,hz in [(1,32000),(2,32000),(3,32000)]+[(4,h) for h in [32000,16000,8000,4000,2000]]:
        pairs=[]
        process(run,[],pairs,[],f'Midpoint/S{stage}',hz)
        assert len(pairs)==72
        for impl in ['PulseLib','NArticleNeuron']:
            sub=[q for q in pairs if q[4]==impl]
            passed=sum(bool(q[-1]) and q[7]==q[8] for q in sub)
            def worst(index):
                return max((abs(q[index]) for q in sub if q[index] is not None),default=None)
            summary.append([stage,hz,impl,passed,sum(bool(q[-1]) for q in sub),sum(q[9]==q[10] for q in sub),
                            worst(19),worst(13),worst(16),worst(21)])
            for q in sub:
                rows.append([stage,*q])
                if impl=='PulseLib' and hz==32000:
                    k=q[2]+'-'+q[1]
                    prev=previous[k]
                    change.append([stage,q[1],q[2],prev['cpp_count'],q[10],q[9],
                         prev['delta_peak_au'],q[19],prev['delta_first_ms'],q[13],prev['delta_frequency_pct'],q[16],
                         prev['response_pass'],q[-1],q[7]==q[8]])
                    previous[k]=dict(zip(header,q))
                if hz==32000 and impl=='NArticleNeuron':
                    orig,=[r for r in old if r['implementation']==impl and r['case']==q[2] and r['group']==q[1]]
                    assert [str(v) if v is not None else '' for v in q]==list(orig.values())
            print(*summary[-1][:6])
    table('Results/Midpoint/Comparison','stage '+' '.join(header),rows)
    table('Results/Midpoint/Successive','stage group case prior_count count matlab_count prior_peak_delta_au peak_delta_au prior_first_delta_ms first_delta_ms prior_frequency_error_pct frequency_error_pct prior_pass response_pass pre_counts_match',change)
    table('Convergence/Midpoint','stage hz implementation strict_pass response_pass counts_equal worst_peak_au worst_first_ms_if_both worst_frequency_pct_if_both worst_waveform_au',summary)
    # An entire pulse inside a time step need not give a sampled high level.
    observed=[]
    repeats=readrows(out/'Repeat.csv')
    assert len(repeats)==576
    grouped={}
    for q in repeats:
        k=tuple(q[col] for col in ('stage','group','case','Hz'))
        grouped.setdefault(k,{})[q['trial']]=q['sha256_numeric']
    assert len(grouped)==288
    for (stage,group,case,hz),checks in grouped.items():
        p=out/f'S{stage}/{group}-{case}-{hz}.csv.gz'
        data=np.loadtxt(p,delimiter=',',skiprows=1)
        assert checks['1']==checks['2']==hashlib.sha256(data.tobytes()).hexdigest(),p
        if stage=='4' and case!='IaF':
            mask=data[:,8]>=0
            et=data[mask,1]+1000*(data[mask,8]-1/int(hz))
            sampled=events(data[:,1],data[:,4])
            def counted(t):return int(((t>=-1.e-8)&(t<=100+1.e-8)).sum())
            observed.append([group,case,hz,counted(et),counted(sampled),counted(et)-counted(sampled),
                             ';'.join('%.11g'%q for q in et if q>=-1.e-8)])
    table('Results/Midpoint/Events','group case Hz localized sampled difference localized_times_ms',observed)
    print('Checksums verified for',len(grouped),'paired time series')
if __name__=='__main__':compare()
