"""N05 Fig. 10. Compare full records, early controls and the raster frame without shifting spikes."""
from recurrent_frame import protocol,root,out,label,json,Path,sys,table,np,checksum,digest,late,early,check_input
from recurrent_results import read_rows,measured
from matlab_results import interval,events
from functools import lru_cache
import gzip,hashlib

left,right=[float(read_rows(out.parent/'Figure10-Calibrated-Late.csv')[0][col])*1e-3 for col in ('start_ms','stop_ms')]
cells=['Motor','Renshaw']
limit=.00025
methods=['MATLAB','PulseLib','NArticleNeuron']
windows=[('full',.15,14.5),('early',.15,1.),('frame',left,right)]

def cut(a,lo,hi):return a[(a>=lo-1e-11)&(a<hi-1e-11)]

def signal(t,x):
    assert set(np.unique(x))=={0.,1.} and x[0]==0.
    on,off=measured(t,x)
    assert len(off)<=len(on)<=len(off)+1
    assert np.all(on[:len(off)]<off) and np.all(off[:len(on)-1]<on[1:])
    return on,off

@lru_cache(maxsize=12)
def original(key):
    # Reuse the pairwise verified signals from MATLAB/Direct. No solver rerun.
    mid=key.split('-')[0]
    direct=root/'MATLAB/Direct'
    expected={row['signal']:row for mode in ['Long','Scale'] for row in read_rows(direct/(mode+'-Repeat.csv')) if row['series']==key}
    data={}
    for port in read_rows(direct/'Ports'/mid/'ports.csv'):
        name=port['block'].partition('/')[2].strip()
        if int(port['port'])!=1 or name not in ['Two-output Pulse Generator','Simple Cell','Size3 Cell','Simple Cell1','Size3 Cell1']:continue
        code=port['key']
        path=direct/'Signals'/key/(code+'.csv.gz')
        row=expected[code]
        with gzip.open(path) as f:
            assert hashlib.file_digest(f,'sha256').hexdigest()==row['first_sha256']==row['second_sha256']
        t,x=np.loadtxt(path,delimiter=',').T
        assert t[-1]==14.5
        data[name]=signal(t,x)
    assert len(data)==5
    return data

def trains(b,hz,raw):
    mid='216' if b['version']==2015 else '016'
    key=mid+'-'+b['mode']+'-0'
    sim=original(key)
    expected=sim['Two-output Pulse Generator']
    actual=signal(raw['tick'][:,0]/hz,raw['PGenerator.Output'][:,0])
    errors=[]
    for a,z in zip(expected,actual):
        a=cut(a,.15,14.5)
        assert len(a)==len(z)
        errors.append(np.max(np.abs(a-z)))
    assert max(errors)<1.e-9,errors
    result={}
    for uid,q in late.inertia.traces(raw,b,hz):
        name='Size3 Cell' if uid=='Motor' else 'Simple Cell'
        start=q['end_s']-1/hz
        flag=q['ref_event']>0
        assert np.all((q['ref_offset_s'][flag]>=0)&(q['ref_offset_s'][flag]<=1/hz))
        level=raw[uid+'.Signal'][:,0]
        ref_rise,ref_off=signal(q['end_s'],level)
        assert np.array_equal(ref_rise,q['end_s'][flag])
        def localized(v):return (start+v)[v>=0]
        result[uid]=dict(MATLAB=sim[name+('1' if b['return_ksi']==1 else '')],
             PulseLib=(localized(q['on_s']),localized(q['off_s'])),
             NArticleNeuron=(start[flag]+q['ref_offset_s'][flag],ref_off))
        for a,z in result[uid].values():
            assert np.all(a>=.15-1e-11) and np.all(np.diff(a)>0)
            assert len(z)<=len(a)<=len(z)+1 and np.all(a[:len(z)]<z)
    return key,actual,errors,result

def coincidence(a,b):
    # Maximum one-to-one count for two ordered sequences, with a fixed tolerance.
    i=j=n=0
    while i<len(a) and j<len(b):
        if a[i]<b[j]-limit:i+=1
        elif b[j]<a[i]-limit:j+=1
        else:i+=1;j+=1;n+=1
    return n

def prefix(b,hz,raw):
    if b['period_ms']==34.5:return []
    year=b['version']
    folder=early.folder if year==2015 else late.out
    name=('Old' if year==2015 else '')+f"T{b['period_ms']}K{b['return_ksi']}"
    rows=[]
    for uid,q in late.traces({k:v[:hz] for k,v in raw.items()},b,hz):
        with np.load(folder/f'{name}-{uid}-{hz}.npz') as prev:
            assert set(q)==set(prev)
            bad=[k for k in q if not np.array_equal(prev[k],q[k])]
            rows.append([b['group'],hz,uid,name,len(q),len(bad),' '.join(bad),checksum(prev),checksum(q)])
    return rows

def assess(a,b,lo,hi):
    x=cut(a,lo,hi)-lo
    y=cut(b,lo,hi)-lo
    freq1,freq2=interval(x),interval(y)
    d=(y[:min(len(x),len(y))]-x[:min(len(x),len(y))])*1000
    relative=(freq2/freq1-1)*100 if freq1 and freq2 else None
    good=len(x)==len(y) and len(d)>0 and abs(d[0])<=limit*1000 and relative is not None and abs(relative)<=1.
    bad=np.flatnonzero(abs(d)>limit*1000)
    index=int(bad[0]) if len(bad) else min(len(x),len(y)) if len(x)!=len(y) else None
    return [len(x),len(y),x[0]*1000 if len(x) else None,y[0]*1000 if len(y) else None,
            d[0] if len(d) else None,freq1,freq2,relative,coincidence(x,y),
            np.max(abs(d)) if len(x)==len(y) and len(d) else None,
            np.sqrt(np.mean(d*d)) if len(x)==len(y) and len(d) else None,
            index+1 if index is not None else None,x[index]*1000 if index is not None and index<len(x) else None,
            y[index]*1000 if index is not None and index<len(y) else None,good]

def write_spikes(rows,path):
    with path.open('wb') as stream,gzip.GzipFile(filename='',mode='wb',fileobj=stream,mtime=0) as writer:
        writer.write(b'group,Hz,cell,implementation,index,on_s,off_s\n')
        for row in rows:writer.write((','.join(map(str,row))+'\n').encode())

def analyze(base,partial=False):
    runs=read_rows(out/'Repeat.csv')
    files=[];pairs=[];previous=[];summary=[];spikes=[];sources=[];aligned=[];bykey={}
    plan=json.loads(protocol.read_text(encoding='utf-8'))['batches']
    for b in plan:
        hz,=b['hz']
        group=b['group']
        rows=[r for r in runs if r['group']==group and int(r['Hz'])==hz]
        if partial and not rows:continue
        assert [r['repeat'] for r in rows]==['1','2']
        assert all(rows[0][q]==rows[1][q] for q in rows[0] if q!='repeat')
        path=base/group/f'{hz}.npz'
        with np.load(path) as f:raw=dict(f)
        assert checksum(raw)==rows[0]['numeric_sha256']
        assert check_input(raw,b,hz)==int(rows[0]['inputs'])
        key,inputs,errors,signals=trains(b,hz,raw)
        previous.extend(prefix(b,hz,raw))
        del raw
        files.append([group,hz,path.stat().st_size,digest(path)])
        version,p,k=b['version'],b['period_ms'],b['return_ksi']
        spec=[group,version,p,k,hz,key]
        sources.append([*spec,len(inputs[0]),inputs[0][0],inputs[0][-1],*errors])
        for uid in cells:
            ss=signals[uid]
            for impl in methods:
                freq=0 if impl=='MATLAB' else hz
                on,off=ss[impl]
                point=(group,freq,uid,impl)
                if point in bykey:
                    assert np.array_equal(bykey[point],on)
                    continue
                bykey[point]=on
                for i,s in enumerate(on):spikes.append([group,freq,uid,impl,i+1,s,off[i] if i<len(off) else ''])
            for first,second in [('MATLAB','PulseLib'),('MATLAB','NArticleNeuron'),('PulseLib','NArticleNeuron')]:
                for window,start,end in windows:
                    pairs.append([*spec,uid,first,second,window,*assess(ss[first][0],ss[second][0],start,end)])
        for impl in methods:
            a,r=[signals[uid][impl][0] for uid in cells]
            for window,start,end in windows:
                summary.append([*spec,impl,window,len(cut(inputs[0],start,end)),len(cut(a,start,end)),len(cut(r,start,end))])
    if not partial:
        assert (len(runs),len(files),len(previous),len(pairs),len(summary))==(60,30,40,540,270)
        for group,hz,uid,impl in bykey:
            if hz==8000:
                for window,start,end in windows:
                    aligned.append([group,uid,impl,window,*assess(bykey[group,32000,uid,impl],bykey[group,hz,uid,impl],start,end)])
        assert len(aligned)==180
    common='group version period_ms return_ksi Hz matlab_series '
    metrics='count1 count2 first1_ms first2_ms delta_first_ms frequency1_Hz frequency2_Hz error_pct paired_0p25ms max_indexed_ms rms_indexed_ms first_bad_index bad1_ms bad2_ms pass_events'
    table(label+'/Inputs',common+'pulses first_s last_s max_rise_delta_s max_fall_delta_s',sources)
    table(label+'/Prefix','group Hz cell earlier arrays changed names old_sha256 new_sha256',previous)
    table(label+'/Raw','group Hz bytes archive_sha256',files)
    table(label+'/Comparison',common+'cell method1 method2 window '+metrics,pairs)
    table(label+'/Counts',common+'method window inputs motor renshaw',summary)
    if aligned:table(label+'/Convergence','group cell method window '+metrics,aligned)
    write_spikes(spikes,out/'Spikes.csv.gz')
    print(len(files),'configurations,',len(spikes),'events,',sum(bool(r[5]) for r in previous),'prefix differences')
    for impl in methods[1:]:
        for hz in [8000,32000]:
            data=[r for r in pairs if r[4]==hz and r[7]=='MATLAB' and r[8]==impl and r[9]=='full']
            print(impl,hz,sum(r[-1] for r in data),'/',len(data))

if __name__=='__main__':analyze(Path(sys.argv[1]),'--partial' in sys.argv)
