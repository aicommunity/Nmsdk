"""Paired reference, native cycle and archived Simulink. No replay inside the loop."""
from native_closure import (Path,sys,digest,checksum,table,np,settings,group,folder,report,
                            target,cells,decode,sample,assess,stats,mat,write_spikes)
from replay_cell import spec
from native_forced import read_rows
from paper_chart import Chart,muted,blue,rust,green,ink
from itertools import combinations
import hashlib,subprocess
lab=Path('.lab')
rates=(32000,64000)
modes=('middle-direct','middle-loop','mean-direct','mean-loop')
def reference(exe,dest,grids=rates,output=report,stop=1.):
    assert stop in (1.,14.5)
    dest.mkdir(exist_ok=True,parents=True)
    tasks=[]
    identifiers={}
    for hz in grids:
        b=settings(hz)
        count=round(hz*stop)
        ticks=[v for t in range(15*hz//100,count,hz//50) for v in (t,t+hz//1000)]
        assert len(ticks)==(86 if stop==1. else 1436)
        props=[int(x) if type(x)==bool else x for k in cells for x in spec(b,k)]
        for alg,mode in [('RK4',2),('cuts',4)]:
            # Keep the original request bytes, including the digit in RK4.
            key=alg+str(hz)
            assert key not in identifiers
            identifiers[key]=(hz,alg)
            tasks.append(' '.join(map(str,[key,hz,count,len(ticks),mode,*props,*ticks]))+'\n')
    payload=''.join(tasks).encode('ascii')
    raw=subprocess.check_output([str(exe)],input=payload)
    assert raw==subprocess.check_output([str(exe)],input=payload)
    for name,value in [('request.txt',payload),('reply.txt',raw)]:
        path=dest/name
        if path.exists():assert value==path.read_bytes()
        else:path.write_bytes(value)
    records={};summary=[]
    for row in raw.decode('ascii').splitlines():
        task,k,lev,t=row.split()
        hz,mode=identifiers[task]
        if k=='summary':
            summary.append([hz,mode,lev,t,digest(exe),hashlib.sha256(payload).hexdigest(),hashlib.sha256(raw).hexdigest()])
            continue
        ev=records.setdefault((hz,mode,cells[int(k)]),[])
        assert int(lev)==1-len(ev)%2 and .15<float(t)<stop
        ev.append(float(t))
    assert len(summary)==len(identifiers) and {(r[0],r[1]) for r in summary}==set(identifiers.values())
    assert set(records)=={(hz,alg,k) for hz,alg in identifiers.values() for k in cells}
    table(output+'/Reference','Hz mode iterated_ticks max_rounds program_sha256 input_sha256 repeated_sha256',summary)
    return {k:np.array(v) for k,v in records.items()}

def source(hz,mode):
    method,step=mode.split('-')
    tag='repeat' if step=='loop' else 'direct'
    if hz==64000:
        r,=[r for r in read_rows(target/'Runs-64000.csv') if r['mode']==method and r['step']==tag]
        return lab/'native-closure/64000'/method/tag/'states.npz',r['arrays_sha256']
    assert hz==32000
    if step=='direct':
        key='both' if method=='middle' else 'mean'
        r,=[r for r in read_rows(folder/'Repeat.csv') if r['group']==group and r['Hz']=='32000'
            and r['mode']==key and r['repeat']=='1']
        return lab/'native-edge-series'/group/('32000-'+key+'-1/signals.npz'),r['numeric_sha256']
    path=lab/'native-iteration'/group if method=='middle' else lab/'forced-loop'
    f='Iterations.csv' if method=='middle' else 'Forced/Mean-Iterations.csv'
    row,=[r for r in read_rows(folder/f) if r['group']==group and r['Hz']=='32000' and r['step']=='repeat']
    return path/'32000/repeat/states.npz',row['arrays_sha256']

def collect(exe):
    records=reference(exe,lab/'native-closure/paired')
    ref={name:signals for name,g,signals in mat(lab/'return-archive') if g==group}
    rows=[];spikes=[];resolution=[];sources=[]
    for hz in rates:
        for mode in modes:
            path,expected=source(hz,mode)
            with np.load(path) as a:
                assert checksum(a)==expected
                sources.append([hz,mode,path.as_posix(),expected])
                for k in cells:
                    on,off=decode(sample(a,k),hz)
                    seq=np.empty(len(on)+len(off))
                    seq[::2]=on;seq[1::2]=off
                    records[hz,mode,k]=seq
        for k in cells:
            series={a:b[k] for a,b in ref.items()}
            for name in ('RK4','cuts',*modes):
                seq=records[hz,name,k]
                assert np.all(np.diff(seq)>0)
                series[name]=seq
                for i,t in enumerate(seq[::2]):
                    spikes.append([group,hz,k,name,i+1,t,seq[2*i+1] if 2*i+1<len(seq) else ''])
                if hz==64000:
                    resolution.append([k,name,*assess(records[32000,name,k][::2],seq[::2],.15,1.)])
            for a,b in combinations(series,2):
                v=assess(series[a][::2],series[b][::2],.15,1.)
                ends=assess(series[a][1::2],series[b][1::2],.15,1.)
                rows.append([hz,k,a,b,*v,v[0]==v[1]==v[8],ends[0],ends[1],ends[8]])
                if a=='newlong':print(hz,k,b,v[:2],v[8],v[11],v[-1])
    assert len(rows)==112 and len(resolution)==12
    table(report+'/Pairs','Hz cell first second '+stats+' all_onsets ends1 ends2 paired_ends',rows)
    table(report+'/Resolution','cell method '+stats,resolution)
    table(report+'/Inputs','Hz mode path arrays_sha256',sources)
    write_spikes(spikes,target/'Spikes.csv.gz')
    figure(rows,ref,records)

def figure(rows,ref,records):
    p=Chart(1130,670)
    p.label(32,43,'N05   /   Замкнутая пара при частоте входа 50 Гц',28,ink,weight=700)
    p.label(33,76,'Совпавшие начала импульсов за первую секунду. Допуск ±0,25 мс относительно Simulink, RelTol = 10⁻⁷.',18,muted)
    p.legend(36,119,blue,'32 кГц')
    p.legend(178,119,green,'64 кГц')
    for j,k in enumerate(cells):
        x=345+392*j
        n=len(ref['newlong'][k][::2])
        p.label(x,122,('Мотонейрон' if not j else 'Клетка Реншоу')+f'  /  {n}',19,ink,weight=700)
        for i,(alg,title) in enumerate(zip(('RK4','cuts',*modes),
                    ('Рунге–Кутта','С уточнением границ','Середина, задержка','Середина, без задержки',
                     'Среднее, задержка','Среднее, без задержки'))):
            y=169+i*69
            if j==0:p.label(36,y+7,title,18)
            for hz,dy,c in [(32000,-15,blue),(64000,6,green)]:
                row,=[q for q in rows if q[:4]==[hz,k,'newlong',alg]]
                matched=row[12]
                w=271*matched/n
                p.rect(x,y+dy,271,14,'#e8eef2')
                p.rect(x,y+dy,w,14,c)
                p.label(x+281,y+dy+13,str(matched),17,c)
    p.line(32,557,1090,557)
    p.label(36,593,'Середина и среднее обозначают два способа вычисления проводимости в составной модели PulseLib.',17,muted)
    p.label(36,623,'В режиме без задержки сигнал обратной связи согласован на каждом такте. Высота полос постоянна.',17,muted)
    p.save('N05-Closure.svg')

if __name__=='__main__':collect(Path(sys.argv[1]))
