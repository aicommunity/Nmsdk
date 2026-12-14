"""Both transitions over the entire 14.5 s of the paired N05 test."""
from profile_full import (Path,sys,grids,dest,label,group,stop,checksum,table,np,read_rows,
                          cells,sample,decode,json)
from native_forced import mat,assess,stats,write_spikes,series
from closure_analysis import reference
from frame_results import limit,left,right
from itertools import combinations

windows=[('full',.15,stop),('first',.15,1.),('frame',left,right)]

def measures(a,b,start,end):
    up=assess(a[0],b[0],start,end)
    down=assess(a[1],b[1],start,end)
    return [*up,down[0],down[1],down[8],down[9],down[10],down[11],
            up[0]==up[1]==up[8] and down[0]==down[1]==down[8]]

def analyze(base,src,program):
    rt=reference(program,base/'paired',grids,label,stop)
    refs={tag:sig for tag,g,sig in mat(src,stop) if g==group}
    assert set(refs)=={'newlong','n05precision'}
    repeats=read_rows(dest/'Runs.csv')
    rows=[];spikes=[];summary=[];convergence=[];prior={}
    for hz in grids:
        r1,r2=[r for r in repeats if int(r['Hz'])==hz]
        assert r1['arrays_sha256']==r2['arrays_sha256'] and r1['trace_sha256']==r2['trace_sha256']
        with np.load(base/str(hz)/'2/states.npz') as data:
            assert checksum(data)==r2['arrays_sha256']
            for k in cells:
                methods={name:(ev[k][::2],ev[k][1::2]) for name,ev in refs.items()}
                for alg in ('RK4','cuts'):
                    t=rt[hz,alg,k]
                    methods[alg]=t[::2],t[1::2]
                methods['PulseLib']=decode(sample(data,k),hz)
                for name,(on,off) in methods.items():
                    n=len(off)
                    assert n<=len(on)<=n+1 and np.all(on[:n]<off) and np.all(off[:len(on)-1]<on[1:])
                    summary.append([hz,k,name,len(on),n,on[0]-.15,np.mean(off-on[:n]),np.mean(np.diff(on)),1/np.mean(np.diff(on))])
                    for j,t in enumerate(on):spikes.append([group,hz,k,name,j+1,t,off[j] if j<n else ''])
                    if name in refs:continue
                    if (k,name) in prior:
                        convergence.append([hz//2,hz,k,name,*measures(prior[k,name],(on,off),.15,stop)])
                    prior[k,name]=(on,off)
                for a,b in combinations(methods,2):
                    for mode,start,end in windows:
                        v=measures(methods[a],methods[b],start,end)
                        rows.append([hz,k,a,b,mode,*v])
                        if mode=='full' and a=='n05precision':
                            print(hz,k,b,v[0],v[1],v[8],v[11],v[12],v[14],v[-1],flush=True)
    suffix=stats+' ends1 ends2 paired_ends max_ends_ms rms_ends_ms first_bad_end all_edges'
    assert len(rows)==180 and len(convergence)==12 and len(summary)==30
    table(label+'/Comparison','Hz cell first second window '+suffix,rows)
    table(label+'/Convergence','low_Hz high_Hz cell method '+suffix,convergence)
    table(label+'/Bursts','Hz cell method count complete first_s mean_width_s mean_interval_s frequency_Hz',summary)
    write_spikes(spikes,dest/'Spikes.csv.gz')
    protocol=dict(parent='Experiments/Figure10.json',group=group,series={k:series[k] for k in refs},
        rates_Hz=grids,repeat=2,interval_s=windows,match_s=limit,potential='dimensionless',
        native='NPulseSynapseProfile, NPulseChannelProfile, NPulseChannelCascade and NPulseLTZoneProfile. Require exact level and both offsets on every tick after UNet replay.',
        reference='CoupledCells modes 2 (RK4) and 4 (cuts), split at earliest event',
        measurement='Spikes from actual first stimulus. Compare rising and falling edges separately. Omit incomplete widths. No artificial shift.')
    (dest/'Protocol.json').write_bytes((json.dumps(protocol,indent=2)+'\n').encode())

if __name__=='__main__':
    analyze(*map(Path,sys.argv[1:]))
