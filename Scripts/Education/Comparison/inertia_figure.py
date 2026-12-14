"""Visualize the final pulses from N03. All times measured from the first input."""
import csv
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

root=Path('Docs/Audit/Neuron-Models-Comparison')
with (root/'Results/Inertia/Comparison.csv').open(encoding='utf-8-sig') as f:
    data=list(csv.DictReader(f))

def series(group,cell,hz=32000):
    rows=[r for r in data if r['group']==group and r['cell']==cell and int(r['cpp_Hz'])==hz]
    old,native,ref=([r for r in rows if ('tol' in r['series'])==tol and r['implementation']==impl][0]
                    for tol,impl in [(False,'PulseLib'),(True,'PulseLib'),(True,'NArticleNeuron')])
    def values(row,key='cpp'):return [float(t) for t in row[key+'_events_ms'].split(';')]
    return [values(old,'matlab'),values(native,'matlab'),values(native),values(ref)]

ink='#15344b';gray='#486478';grid='#d5e0e6'
palette=['#aa4b18','#086f6b','#2757b0','#76498c']
labels=['ode45  ·  10⁻³','ode45  ·  10⁻⁷','PulseLib','NArticleNeuron']
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="884" viewBox="0 0 1180 884" fill="{ink}" font-family="Segoe UI,Arial,sans-serif"><rect width="1180" height="884" fill="white"/>']
def note(x,y,label,sz=17,col=ink,anchor='start',w=400):
    svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{sz}" font-weight="{w}" fill="{col}">{escape(str(label))}</text>')
def line(x,y,r,b,col=grid,width=1):
    svg.append(f'<path d="M{x} {y}L{r} {b}" stroke="{col}" stroke-width="{width}"/>')
def fmt(a):return ('%.3f'%a).replace('.',',')
note(52,54,'N03   /   Как допуск решателя влияет на последние разряды',30,ink,w=650)
note(52,91,'Точки отмечают начала импульсов. Время в миллисекундах отсчитывается от первого входного фронта.',19,gray)
for y,group,cell,title,lo,hi in [(146,'N03T150','Mixed','А    Интервал 150 мс, увеличена ёмкость тела',1940,2020),
                               (435,'N03T300','Slow','Б    Интервал 300 мс, увеличены ёмкости тела и дендрита',4220,4300)]:
    note(52,y,title,22,ink,w=600)
    note(974,y+35,'Всего',16,gray,'end')
    note(1120,y+35,'Последний, мс',16,gray,'end')
    fx=lambda t:242+(t-lo)*670/(hi-lo)
    for i in range(lo,hi+1,10):
        line(fx(i),y+46,fx(i),y+201)
        note(fx(i),y+225,i,15,gray,'middle')
    for j,events in enumerate(series(group,cell)):
        pos=y+65+39*j
        note(54,pos+6,labels[j],18,palette[j],w=600)
        line(fx(lo),pos,fx(hi),pos)
        for t in events:
            if lo<=t<=hi:svg.append(f'<circle cx="{fx(t):.2f}" cy="{pos}" r="5.6" fill="{palette[j]}"/>')
        note(974,pos+6,len(events),18,ink,'end')
        note(1120,pos+6,fmt(events[-1]),18,ink,'end')
note(52,723,'Время последнего разряда в опыте Б при уменьшении шага C++',21,ink,w=600)
for j,label in enumerate(['Частота расчёта','PulseLib, мс','NArticleNeuron, мс']):
    note(54,760+34*j,label,18,gray)
    for x,h in enumerate([4000,8000,16000,32000]):
        a=series('N03T300','Slow',h)
        note(400+222*x,760+34*j,[str(h//1000)+' кГц',fmt(a[2][-1]),fmt(a[3][-1])][j],18,ink,'end')
note(52,866,'Для обеих диаграмм C++ рассчитан при 32 кГц. В таблице приведены значения без сдвига временных рядов.',16,gray)
svg.append('</svg>')
doc='\n'.join(svg)+'\n'
ET.fromstring(doc)
(root/'Figures/Inertia.svg').write_text(doc,encoding='utf-8')
