"""Observed spike times in the original 500 ms interval. No phase correction."""
import csv
from pathlib import Path
from xml.etree import ElementTree as ET
root=Path('Docs/Audit/Neuron-Models-Comparison')
with (root/'Results/Pacemaker/Comparison.csv').open(encoding='utf-8-sig') as f:
    data=[r for r in csv.DictReader(f) if r['series']=='013-A-0' and r['cpp_Hz']=='32000']
ink='#15344b';gray='#486478';grid='#d5e0e6'
palette=['#086f6b','#aa4b18','#414eb5']
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="716" viewBox="0 0 1180 716" fill="{ink}" font-family="Segoe UI,Arial,sans-serif"><rect width="1180" height="716" fill="white"/>']
def note(x,y,label,sz=17,col=ink,anchor='start',w=400):
    svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{sz}" font-weight="{w}" fill="{col}">{label}</text>')
def line(x,y,r,b,col=grid,width=1):
    svg.append(f'<path d="M{x} {y}L{r} {b}" stroke="{col}" stroke-width="{width}"/>')
note(46,50,'N02    /    Как глубина обратной связи меняет ритм разрядов',29,w=650)
note(46,87,'Один участок тела и три участка дендрита. Все внешние импульсные входы равны нулю.',19,gray)
for i,label in enumerate(['MATLAB · ode45','PulseLib · 32 кГц','NArticleNeuron · 32 кГц']):
    x=48+290*i
    line(x,114,x,132,palette[i],5)
    note(x+16,130,label,18)
note(1098,164,'Число',16,gray,'middle')
for t in range(0,501,50):
    x=248+t*1.56
    line(x,170,x,570)
    note(x,598,t,16,gray,'middle')
for i,name in enumerate(['Только тело','Тело и 1 участок','Тело и 2 участка','Тело и 3 участка']):
    y=222+99*i
    u,v=[r for r in data if r['cell']==f'Pacemaker1-{i+1} Cell']
    assert u['implementation']=='PulseLib' and v['implementation']=='NArticleNeuron'
    note(46,y+6,name,18,w=600)
    note(1098,y+7,u['matlab_count'],22,ink,'middle',600)
    for j,key in enumerate([u['matlab_events_ms'],u['cpp_events_ms'],v['cpp_events_ms']]):
        a=y-32+23*j
        for t in key.split(';'):
            x=round(248+float(t)*1.56,3)
            line(x,a,x,a+17,palette[j],3)
    line(46,y+49,1134,y+49)
note(638,627,'Время от начала расчёта, мс',17,gray,'middle')
note(46,674,'Первый разряд во всех четырёх случаях возникает через 21,52 мс. Различия появляются со второго разряда.',18)
svg.append('</svg>')
content='\n'.join(svg)+'\n'
ET.fromstring(content)
(root/'Figures/Pacemaker.svg').write_text(content,encoding='utf8')
