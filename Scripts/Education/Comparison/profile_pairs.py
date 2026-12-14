"""Compare both transitions of the two-cell profiles, the reference pair and Simulink."""
from native_profile import (Path,sys,digest,checksum,table,np,group,folder,report,target,
                            cells,decode,sample,assess,stats,mat,write_spikes,read_rows)
from closure_analysis import reference
from profile_validation import compare
from paper_chart import Chart,muted,blue,rust,green,ink
from itertools import combinations
rates=(8000,16000,32000)

def pairs(base,src,program):
    compare(base)
    rt=reference(program,base/'paired',rates,report)
    refs={tag:sig for tag,g,sig in mat(src) if g==group}
    rows=[];spikes=[];summary=[]
    for hz in rates:
        key=f'{hz}-full-loop'
        runs=read_rows(target/key/'Runs.csv')
        with np.load(base/str(hz)/'full-loop/repeat/states.npz') as data:
            assert checksum(data)==runs[-1]['arrays_sha256']
            for k in cells:
                series={name:(ev[k][::2],ev[k][1::2]) for name,ev in refs.items()}
                t=rt[hz,'cuts',k]
                series['Article2022']=t[::2],t[1::2]
                series['PulseLib']=decode(sample(data,k),hz)
                for name,(on,off) in series.items():
                    assert len(on)==len(off) and np.all(on<off)
                    summary.append([hz,k,name,len(on),on[0]-.15,np.mean(off-on),np.mean(np.diff(on)),1/np.mean(np.diff(on))])
                    for j,(a,b) in enumerate(zip(on,off)):spikes.append([group,hz,k,name,j+1,a,b])
                for a,b in combinations(series,2):
                    on1,off1=series[a];on2,off2=series[b]
                    starts=assess(on1,on2,.15,1.)
                    ends=assess(off1,off2,.15,1.)
                    duration_error=np.max(abs((off1-on1)-(off2-on2)))*1000 if len(on1)==len(on2) else ''
                    order=starts[0]==starts[1]==starts[8]==ends[8]
                    rows.append([hz,k,a,b,*starts,ends[8],ends[9],duration_error,order])
                    if b=='PulseLib':print(hz,k,a,starts[8],starts[9],ends[9],duration_error)
    assert len(rows)==36
    table(report+'/Pairs','Hz cell first second '+stats+' paired_ends max_ends_ms max_width_ms all_edges',rows)
    table(report+'/Bursts','Hz cell method count first_s mean_width_s mean_interval_s frequency_Hz',summary)
    write_spikes(spikes,target/'Spikes.csv.gz')
    plot(rows)
    channels(base)

def channels(base):
    from closure_channels import compute
    results=[];ledger=[]
    for hz in rates:
        for key in cells:
            d=base/str(hz)/'full-loop/repeat'
            with np.load(d/'states.npz') as data:q=dict(data)
            actual,coarse,t=compute(q,hz,key,'mean-loop',4)
            _,fine,_=compute(q,hz,key,'mean-loop',6)
            arrays={'switches_s':t,'tick_s':(np.arange(hz)+1)/hz}
            for label,y in actual.items():
                x=fine['continuous',label]
                gap=np.max(abs(x-coarse['continuous',label]))
                assert gap<1.e-12
                arrays['continuous-'+label]=x
                arrays['measured-'+label]=y
                err=np.abs(x-y)
                j=np.argmax(err)
                ts=t if label=='relay' else arrays['tick_s']
                results.append([hz,key,label,len(err),err[j],np.sqrt(np.mean(err**2)),ts[j],gap])
            output=base/'paired'/f'{key}-{hz}.npz'
            np.savez_compressed(output,**arrays)
            ledger.append([hz,key,output.name,len(arrays),checksum(arrays)])
    table(report+'/Channel-Residuals','Hz cell signal samples max_au rms_au at_max_s quadrature_gap_au',results)
    table(report+'/Channel-Checks','Hz cell file arrays arrays_sha256',ledger)

def plot(rows):
    p=Chart(1130,620)
    p.label(36,45,'N05   /   Время разрядов замкнутой пары',29,ink,weight=700)
    p.label(36,81,'Максимальное отклонение начала импульса PulseLib, мс. Логарифмическая шкала.',19,muted)
    legends=[('newlong',blue,'Simulink, 10⁻⁷'),('n05precision',green,'Simulink, 10⁻⁹'),('Article2022',rust,'Два ядра Article2022')]
    for j,(_,c,name) in enumerate(legends):p.legend(40+j*265,120,c,name)
    def y(x):return 225.-90.*np.log10(x)
    for j,key in enumerate(cells):
        x0=118+540*j
        p.label(x0+185,168,'Клетка Реншоу' if j else 'Мотонейрон',20,ink,'middle',600)
        for v in [2,1,.1,.01,.001,.0005]:
            p.line(x0,y(v),x0+375,y(v))
            p.label(x0-8,y(v)+5,str(v).replace('.',','),15,muted,'end')
        p.line(x0,y(.25),x0+375,y(.25),'#8f9394',1.7)
        p.label(x0-8,y(.25)+5,'0,25',15,ink,'end')
        for i,hz in enumerate(rates):p.label(x0+22+165*i,563,str(hz//1000),17,ink,'middle')
        for method,c,_ in legends:
            points=[]
            for i,hz in enumerate(rates):
                row,=[r for r in rows if r[:4]==[hz,key,method,'PulseLib']]
                v=row[13]
                assert .0005<=v<=2.
                points.append((x0+22+165*i,y(v)))
            p.draw(points,c,2,True)
    p.label(560,601,'Частота расчёта, кГц. Серая линия соответствует допуску 0,25 мс.',17,muted,'middle')
    p.save('N05Profile-comparison.svg')

if __name__=='__main__':pairs(*[Path(p) for p in sys.argv[1:]])
