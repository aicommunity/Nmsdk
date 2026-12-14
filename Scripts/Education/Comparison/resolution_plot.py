"""Plot measured spike offsets and sensitivity to the ode45 step limit."""
from n03_resolution import root,dest,read_rows
from paper_chart import Chart,number,green,rust,blue,muted,grid,ink

def plot():
    data=read_rows(root/dest/'Events.csv')
    def slow(key):return [float(r['start_s']) for r in data if r['cell']=='Slow' and r['mode']==key]
    ref=slow('D_9_8')
    assert len(ref)==26
    fig=Chart(1260,645)
    fig.label(42,53,'N03. Время разрядов второй клетки при изменении настроек ode45',29,ink,weight=700)
    fig.label(43,92,'Отклонение от расчёта с относительным допуском 10⁻⁹ и максимальным шагом 0,125 мс',20,muted)
    fig.label(43,148,'А    Расхождение в ходе опыта',22,weight=600)
    fig.label(676,148,'Б    Расхождение для 26-го разряда',22,weight=600)
    y=lambda v:493-v*4.
    for left in [93,724]:
        for level in range(0,71,10):
            fig.line(left,y(level),left+470,y(level))
            fig.label(left-13,y(level)+6,level,16,muted,'end')
        fig.label(left-14,193,'мс',17,muted,'end')
    for i in [1,6,11,16,21,26]:
        fig.label(93+470*(i-1)/25,522,i,17,muted,'middle')
    for j,key in enumerate(['D_3_1','D_3_32']):
        col=[rust,blue][j]
        a=slow(key)
        coords=[(93+470*i/25,y((t-r)*1000)) for i,(t,r) in enumerate(zip(a,ref,strict=True))]
        fig.draw(coords,col,2.4,True)
        fig.legend(90+222*j,190,col,['Шаг до 1 мс','До 0,03125 мс'][j])
    fig.label(328,560,'Номер разряда',19,ink,'middle')
    points=[]
    for i,h in enumerate([1,2,4,8,16,32]):
        v=(slow('D_3_'+str(h))[-1]-ref[-1])*1e3
        x=724+i*94
        fig.label(x,522,number(1/h),16,muted,'middle')
        fig.label(x+(17 if i==0 else 0),y(v)-13,number(round(v,2)),16,green,'middle',600)
        points.append((x,y(v)))
    fig.draw(points,green,2.6,True)
    fig.label(959,560,'Максимальный шаг, мс',19,ink,'middle')
    fig.label(42,614,'Относительный допуск обеих серий на графиках равен 10⁻³. Входные импульсы и параметры клеток совпадают.',18,muted)
    fig.save('N03-Resolution.svg')
if __name__=='__main__':plot()
