"""Render the computed curves with independent raster readings as open circles."""
import csv, sys
from pathlib import Path
from xml.sax.saxutils import escape
root=Path(sys.argv[1])
def table(name):
    with (root/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
data=table('convergence.csv')
traces=table('Fig5-8000.csv')
colors=['#135a9e','#bc492b','#008278','#8050a0']
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1360" height="960" viewBox="0 0 1360 960">',
       '<rect width="100%" height="100%" fill="white"/><g font-family="Segoe UI, Arial, sans-serif" fill="#192f44">']
def label(x,y,s,size=16,align='start',bold=False):
    parts.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" font-weight="{600 if bold else 400}">{escape(str(s))}</text>')
def line(x,y,x2,y2,c='#d8e1e9'):
    parts.append(f'<path d="M{x} {y}L{x2} {y2}" stroke="{c}" fill="none"/>')
def panel(i,title,xlabel,ylabel,xticks,yticks,series):
    x=85+660*(i%2)
    y=184+418*(i//2)
    X=lambda v: x+535*(v-xticks[0])/(xticks[-1]-xticks[0])
    Y=lambda v:y+235*(yticks[-1]-v)/(yticks[-1]-yticks[0])
    label(x-44,y-67,title,21,bold=True)
    label(x-12,y-19,ylabel,15)
    for t in yticks:
        line(x,Y(t),x+535,Y(t))
        label(x-10,Y(t)+5,str(t).replace('-', '−'),15,'end')
    for t in xticks:
        line(X(t),y,X(t),y+235)
        label(X(t),y+258,t,15,'middle')
    label(x+267,y+285,xlabel,16,'middle')
    line(x,y,x,y+235,'#536879')
    line(x,y+235,x+535,y+235,'#536879')
    for j,(name,values,markers) in enumerate(series):
        color=colors[j]
        sx=x+100+j*106
        parts.append(f'<rect x="{sx}" y="{y-30}" width="20" height="4" fill="{color}"/>')
        label(sx+25,y-22,name,15)
        points=' '.join(f'{X(t):.2f},{Y(v):.2f}' for t,v in values)
        parts.append(f'<polyline points="{points}" stroke="{color}" stroke-width="2.4" fill="none" stroke-linejoin="round"/>')
        for t,v in markers:
            parts.append(f'<circle cx="{X(t):.2f}" cy="{Y(v):.2f}" r="4.3" stroke="{color}" stroke-width="2" fill="white"/>')
def curve(name,rows,key):
    return name,[(key(p),float(p['h125us'])) for p in rows],[(key(p),float(p['graph_approx'])) for p in rows]
label(40,45,'Отклик нейрона на импульс длительностью 1 мс',30,bold=True)
label(40,76,'Линии — расчёт NeuroModeler с шагом 0,125 мс. Кружки — оценки по рис. 6–8 Бахшиева и Демчевой (2022).',18)
panel(0,'5. Потенциал мембраны','Время, мс','U, мВ',range(0,401,50),range(-100,-49,10),
      [(name,[(float(t['interval_end_ms']),float(t[name+'_mV'])) for t in traces],[]) for name in ('IaF','CSNM')])
panel(1,'6. Размер тела и длина дендрита','Число сегментов тела','U, мВ',range(1,5),range(-70,31,20),
      [curve(f'Nd = {d}',[p for p in data if p['group'].startswith('Fig6') and p['cell'].endswith(str(d))],lambda p:int(p['cell'][1])) for d in range(4)])
panel(2,'7. Синхронно активные синапсы','Число синапсов','U, мВ',range(1,11),range(-50,201,50),
      [curve('Ns = 1, Nd = 3',[p for p in data if p['group'].startswith('Fig7')],lambda p:int(p['cell'][3:]))])
panel(3,'8. Задержка первого спайка','Число сегментов дендрита','T, мс',range(4),range(0,26,5),
      [curve(f'Ns = {n}',[p for p in data if p['group']==f'Fig8_S{n}'],lambda p:int(p['cell'][-1])) for n in (1,2)])
parts.append('</g></svg>')
(root/'comparison.svg').write_text('\n'.join(parts),encoding='utf8')
