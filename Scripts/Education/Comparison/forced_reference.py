"""Run the reference kernel and compare all C++ implementations on identical input edges."""
from native_forced import (jobs,Path,np,sys,digest,table,report,target,cells,
                           assess,stats,sample,decode,check_input)
from replay_cell import spec,parameters
from itertools import combinations
import hashlib,subprocess

def run(dest,src,forced,program):
    dest.mkdir(exist_ok=False,parents=True)
    joblist=list(jobs(src))
    requests=[]
    for batch,name,b,hz,events,waves in joblist:
        for cell,upstream in zip(cells,reversed(cells)):
            motor=cell=='Motor'
            rows=[]
            for level in (1,0):
                offsets=waves[upstream][:,2-level]
                for i in np.flatnonzero(offsets>=0):
                    rows.append((int(i),float(offsets[i]),int(motor),level))
            if motor:
                for tick in range(15*hz//100,hz,hz//50):
                    rows.extend([(tick,0.,0,1),(tick+hz//1000,0.,0,0)])
            requests.append(parameters(f'{batch}_{hz}_{cell}',spec(b,cell),hz,hz,rows))
    payload=''.join(requests).encode('ascii')
    (dest/'input.txt').write_bytes(payload)
    records=[];events_by_key={};pairs=[];switches=[]
    for mode,args in [('RK4',[]),('RK4-cuts',['--cuts'])]:
        raw=subprocess.check_output([str(program),*args],input=payload)
        assert raw==subprocess.check_output([str(program),*args],input=payload)
        (dest/(mode+'.txt')).write_bytes(raw)
        records.append([mode,digest(program),hashlib.sha256(payload).hexdigest(),hashlib.sha256(raw).hexdigest(),len(requests)])
        for line in raw.decode('ascii').splitlines():
            key,numbers=line.split(' ',1)
            values=np.fromstring(numbers,sep=' ')
            assert 0<values[0]<values[-1]<1 and np.all(np.diff(values)>0)
            assert (key,mode) not in events_by_key
            events_by_key[key,mode]=values
            switches.extend([[key,mode,i+1,t] for i,t in enumerate(values)])
    assert len(events_by_key)==28
    for batch,name,b,hz,events,waves in joblist:
        traces={}
        for mode in ['middle','mean']:
            with np.load(forced/batch/str(hz)/mode/'1/states.npz') as data:
                assert check_input(data,b,hz)==43
                for cell,field in zip(cells,['Forward','Return']):
                    observed=np.column_stack([data[field+'Level.Output'],data[field+'Times.Output']])
                    assert np.array_equal(observed,waves[cell])
                    traces[mode,cell]=decode(sample(data,cell),hz)[0]
        for cell in cells:
            series={'MATLAB':events[cell][::2]}
            series.update({mode:traces[mode,cell] for mode in ['middle','mean']})
            key=f'{batch}_{hz}_{cell}'
            series.update({m:events_by_key[key,m] for m in ['RK4','RK4-cuts']})
            for a,z in combinations(series,2):
                pairs.append([batch,hz,cell,a,z,*assess(series[a],series[z],.15,1.)])
    assert len(pairs)==140
    table(report+'/Reference-Repeat','mode exe_sha256 input_sha256 repeated_output_sha256 cases',records)
    table(report+'/Reference-Spikes','key mode index time_s',switches)
    table(report+'/Three-Way','batch Hz cell first second '+stats,pairs)

if __name__=='__main__':run(*[Path(p).resolve() for p in sys.argv[1:]])
