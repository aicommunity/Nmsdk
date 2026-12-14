"""Observed responses on the same 32 kHz output grid, without shifting the traces."""
from new_syn import out, np
from new_syn_results import events,matlab
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

ink='#16324b'
grid='#d9e3eb'
colors=['#225ab9','#ad4123','#00816d']
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="610" font-family="Segoe UI,Arial,sans-serif" fill="{ink}"><rect width="100%" height="100%" fill="white"/>']


def label(x,y,s,size=17,anchor='start',color=ink,bold=400):
    svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}" font-weight="{bold}">{escape(s)}</text>')


def line(x,y,r,b,color=grid,w=1):
    svg.append(f'<path d="M{x} {y}L{r} {b}" stroke="{color}" stroke-width="{w}"/>')


def draw(x,y,col,w=2):
    points=' '.join(f'{a:.2f},{b:.2f}' for a,b in zip(x,y))
    svg.append(f'<polyline points="{points}" fill="none" stroke="{col}" stroke-width="{w}"/>')


label(46,45,'Как инерция генератора влияет на наблюдаемый потенциал',28,bold=600)
label(46,79,'Один внешний синапс на первом участке тела. Частота расчёта 32 кГц, длительность импульса 1 мс.',18)
for x,title,col in zip([52,373,725],['Среднее по телу','Выход низкопороговой зоны','Simulink, рис. 6'],colors):
    line(x,116,x+34,116,col,3)
    label(x+44,122,title,17)
a=dict(np.load(out/'pulse-32000.npz'))
b=dict(np.load(out/'control-32000.npz'))
start,=events(*matlab('Distal',1))
for ns,left,lo,hi in [(1,116,-.08,.04),(3,647,-.08,-.03)]:
    label(left,173,'Один участок тела' if ns==1 else 'Три участка тела',21,bold=600)
    def X(t):return left+t*20
    def Y(v):return 480-(v-lo)*270/(hi-lo)
    for v in np.linspace(lo,hi,7 if ns==1 else 6):
        line(left,Y(v),left+400,Y(v))
        label(left-12,Y(v)+6,f'{v:.2f}'.replace('.',','),16,'end')
    for t in range(0,21,5):
        line(X(t),210,X(t),480)
        label(X(t),507,str(t),16,'middle')
    label(left,200,'Потенциал, усл. ед.',15)
    p=f'NExternal{ns}.LTZone.OutputPotential'
    for z,col in zip([b[p],a[p]],colors):
        draw(X(np.arange(641)/32),Y(z[3199:3840]),col,3)
    t,y=matlab(f'Fig6_S{ns}D0/CSNM LTZone',2)
    for dt in np.arange(0,20.1,.5):
        v=np.interp(dt/1000,t-start,y)
        svg.append(f'<circle cx="{X(dt)}" cy="{Y(v)}" r="3" fill="white" stroke="{colors[2]}" stroke-width="1.8"/>')
    label(left+200,541,'Время от входного фронта, мс',17,'middle')
label(46,587,'При усреднении по трём участкам отклик слабее. Вертикальный масштаб графиков различается.',17)
svg.append('</svg>')
ET.fromstring(''.join(svg))
(out/'Generator.svg').write_text('\n'.join(svg),encoding='utf-8')
