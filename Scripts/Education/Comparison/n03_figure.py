"""Figure 4. Compare measured pixels and model values in the author's dimensionless scale."""
from paper_chart import Chart,number,green,rust,blue,muted,grid,ink
from n03_ratio import read_rows,out,np,matlab

def draw(control):
    fig=Chart(1260,820)
    label=fig.label;line=fig.line
    label(44,49,'N03. Временная суммация в дендрите',31,weight=700)
    label(44,87,'А    Потенциал дендрита второй клетки, условные единицы',21,weight=600)
    label(1210,87,'Семь импульсов с периодом 0,3 с',17,muted,'end')
    fig.legend(114,122,green,'100 нФ, Simulink')
    if control:fig.legend(393,122,rust,'10 нФ, Simulink')
    fig.point(710,116,blue,4);label(730,122,'Рисунок 4 авторской рукописи',17,blue)
    traces=[(green,matlab('A','Slow'))]
    if control:traces.append((rust,matlab('C_slow10','Slow')))
    maxv=max(max(row[2]) for _,row in traces)
    scale=next(v for v in [.0025,.005,.01,.015,.025,.05] if maxv<v)
    px=lambda t:145+(t-5)*208
    py=lambda v:360-v*214/scale
    for v in np.linspace(0,scale,6):
        y=py(v);line(145,y,1185,y);label(125,y+5,number(v),16,muted,'end')
    for s in range(5,11):
        x=px(s);line(x,146,x,360);label(x,386,s,16,muted,'middle')
    for s in np.arange(7)*.3+5:line(px(s),348,px(s),360,ink,2)
    for color,(_,t,z) in traces:
        points=[(px(a),py(b)) for a,b in zip(t,z) if 5<=a<=10]
        fig.draw(points,color,2.2)
    marks=[r for r in read_rows(out/'Potentials.csv') if r['signal']=='Slow']
    for row in marks[::14]:fig.point(px(float(row['time_s'])),py(float(row['potential_au'])),blue,2.8)
    label(665,411,'Время, с',17,muted,'middle')
    label(44,451,'Б    Разность времени разряда относительно отметки на рисунке 4, мс',21,weight=600)
    label(1210,451,'100 нФ',17,muted,'end')
    offsets=read_rows(out/'Offsets.csv')
    xj=lambda i:145+1040*(i-1)/25
    yj=lambda v:548-v*2.85
    width=float(read_rows(out/'Origin.csv')[0]['horizontal_1px_ms'])
    fig.rect(145,yj(width),1040,2*width*2.85,'#dfeee9')
    for v in [0,-20,-40,-60]:
        y=yj(v);line(145,y,1185,y);label(125,y+5,number(v),16,muted,'end')
    for i in [1,5,10,15,20,26]:
        x=xj(i);line(x,yj(10),x,yj(-70));label(x,770,i,16,muted,'middle')
    for x,tag,hz,text,color,thickness in [(65,'ode45','0','ode45, 0,001',green,2),
        (314,'ode45_tol','0','ode45, 0,0000001',rust,6),
        (596,'PulseLib','32000','PulseLib, 32 кГц',blue,3.8),
        (891,'NArticleNeuron','32000','NArticleNeuron, 32 кГц',ink,1.3)]:
        fig.legend(x,488,color,text)
        pts=[(xj(int(r['event'])),yj(float(r['difference_ms']))) for r in offsets if
             (r['signal'],r['treatment'],r['method'],r['Hz'])==('Slow','C_native',tag,hz)]
        assert len(pts)==26
        fig.draw(pts,color,thickness)
    label(665,799,'Номер разряда',17,muted,'middle')
    label(159,730,'Светлая полоса соответствует одному пикселю по времени в каждую сторону.',16,muted)
    fig.save('N03-Source.svg')

if __name__=='__main__':draw((out/'Comparison.csv').exists())
