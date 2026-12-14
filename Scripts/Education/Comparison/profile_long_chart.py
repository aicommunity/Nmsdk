"""Time of the largest error and grid sensitivity of both cell populations."""
from profile_full import dest,target,label,group,grids,cells,table,np,read_rows
from paper_chart import Chart,muted,blue,rust,green,ink,number
from frame_results import limit
import csv,gzip
from collections import defaultdict

def trains(path):
    events=defaultdict(list)
    with gzip.open(path,'rt') as f:
        for row in csv.DictReader(f):
            if row['group']!=group:continue
            key=int(row['Hz']),row['cell'],row['implementation']
            assert len(events[key])+1==int(row['index'])
            events[key].append([float(row['on_s']),float(row['off_s'] or 'nan')])
    return {k:np.array(v) for k,v in events.items()}

def draw():
    series=trains(dest/'Spikes.csv.gz')
    archive=trains(target.parents[1]/'Coupled/Kernel-Spikes.csv.gz')
    for cell in cells:
        assert np.array_equal(archive[32000,cell,'kernel'],series[32000,cell,'cuts'],equal_nan=True)
    records=[];bad=[];maxima={}
    for hz in grids:
        for method in ('PulseLib','cuts'):
            for cell in cells:
                a=series[hz,cell,'n05precision']
                b=series[hz,cell,method]
                assert np.array_equal(np.isnan(a),np.isnan(b))
                delta=(b-a)*1000
                for i,j in zip(*np.where(abs(delta)>limit*1000)):
                    bad.append([hz,cell,method,i+1,('on','off')[j],a[i,j],b[i,j],delta[i,j]])
                for lo,hi in ((.15,1.),(1.,3.),(3.,14.5),(.15,14.5)):
                    mask=(a>=lo)&(a<hi)
                    error=np.where(mask,abs(delta),-1.)
                    i,j=np.unravel_index(error.argmax(),error.shape)
                    maxima[hz,method,cell,lo,hi]=error[i,j]
                    records.append([hz,cell,method,lo,hi,mask.sum(),i+1,('on','off')[j],a[i,j],b[i,j],delta[i,j],error[i,j]])
    table(label+'/Worst','Hz cell method start_s stop_s edges index edge sim_s cpp_s delta_ms max_abs_ms',records)
    table(label+'/Outside','Hz cell method index edge sim_s cpp_s delta_ms',bad)
    c=Chart(1100,570)
    c.label(40,40,'N05. Время переключения при возвратном торможении',27,ink,weight=700)
    c.label(40,72,'Максимум модуля разности с Simulink за 14,5 с, мс. Сравниваются оба фронта каждого импульса.',18,muted)
    c.legend(136,114,blue,'Составная модель PulseLib')
    c.legend(447,114,green,'Два ядра Article2022 с уточнением границ')
    c.legend(857,114,rust,'Допуск 0,25 мс')
    for pos,cell in enumerate(cells):
        x0=116+pos*535
        c.label(x0+175,162,['Мотонейрон','Клетка Реншоу'][pos],22,ink,'middle',700)
        def y(v):return 210-79*np.log10(v)
        for v in (1.,.1,.01,.001):
            c.line(x0,y(v),x0+360,y(v))
            c.label(x0-12,y(v)+6,number(v),16,muted,'end')
        c.line(x0,y(.25),x0+360,y(.25),rust,2)
        for i,hz in enumerate(grids):
            c.label(x0+20+160*i,501,hz//1000,18,ink,'middle')
        for method,color,offset in [('cuts',green,-13),('PulseLib',blue,24)]:
            dots=[]
            for i,hz in enumerate(grids):
                val=maxima[hz,method,cell,.15,14.5]
                x=x0+20+160*i
                dots.append((x,y(val)))
                c.label(x,y(val)+offset,format(val,'.3g').replace('.',','),16,color,'middle',600)
            c.draw(dots,color,2.5,True)
    c.label(550,534,'Частота расчёта, кГц',18,ink,'middle')
    c.label(550,558,'По вертикали применена логарифмическая шкала. Относительный допуск ode45 равен 10⁻⁹.',16,muted,'middle')
    c.save('N05Profile-long.svg')
if __name__=='__main__':draw()
