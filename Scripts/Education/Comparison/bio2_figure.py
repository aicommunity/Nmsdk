"""Draw the measured passive trajectories and the first output pulse at 32 kHz."""
from bio2_factory import output, np
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

ink='#16324b'
grid='#d9e3eb'
colors=['#225ab9','#ad4123','#00816d']
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="730" font-family="Segoe UI,Arial,sans-serif" fill="{ink}"><rect width="100%" height="100%" fill="white"/>']


def label(x,y,s,size=17,anchor='start',color=ink,bold=400):
    svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}" font-weight="{bold}">{escape(s)}</text>')


def line(x,y,r,b,color=grid,w=1):
    svg.append(f'<path d="M{x} {y}L{r} {b}" stroke="{color}" stroke-width="{w}"/>')


def ru(x,n=3):
    return f'{x:.{n}f}'.replace('.',',')


label(34,40,'Ответ сегмента мембраны на один из двух входных импульсов',26,bold=600)
label(34,73,'а. Потенциал при отключённой генерации, усл. ед.',20,bold=600)
def X(t):return 113+30*t
def Y(v):return 356-(v+.07)*6000
with np.load(output/'Passive-32000.npz') as data:
    for t in range(0,31,5):
        line(X(t),Y(-.04),X(t),Y(-.07))
        label(X(t),383,str(t),16,'middle')
    for v in [-.04,-.045,-.05,-.055,-.06,-.065,-.07]:
        y=Y(v)
        line(X(0),y,X(30),y)
        label(99,y+5,ru(v),16,'end')
    svg.append(f'<path d="M113 {Y(-.055)}H1013" stroke="{ink}" stroke-width="1.6" stroke-dasharray="6 5"/>')
    label(1025,Y(-.055)+5,'порог',15)
    for i,(tag,title) in enumerate([('A000000','1 нФ, 10 МОм'),('A001000','1 нФ, 3 МОм'),('A101000','0,25 нФ, 3 МОм')]):
        x=114+i*270
        line(x,109,x+34,109,colors[i],4)
        label(x+46,115,title)
        u=data[tag][3199:4160,0]
        assert len(u)==961 and min(u)>-.071 and max(u)<-.04
        path=' '.join(f'{X(k/32):.2f},{Y(v):.2f}' for k,v in enumerate(u))
        svg.append(f'<polyline points="{path}" fill="none" stroke="{colors[i]}" stroke-width="3"/>')
        k=int(u.argmax())
        svg.append(f'<circle cx="{X(k/32)}" cy="{Y(u[k])}" r="5" fill="{colors[i]}"/>')
    label(114,151,'На кривых отмечены максимумы. Указаны ёмкость и RestingResistance.',16)
label(34,429,'б. Первый выходной импульс при включённой генерации',20,bold=600)
label(34,459,'Для 1 нФ и 10 МОм меняем усиление обратной связи и порог выключения.',16)
with np.load(output/'Factory-32000.npz') as data:
    for t in range(0,31,5):
        line(X(t),471,X(t),632)
        label(X(t),656,str(t),16,'middle')
    for i,(tag,title) in enumerate([('A000000','2 и −0,10'),('A000010','0,02 и −0,10'),('A000011','0,02 и −0,07')]):
        y=495+55*i
        level=data[tag][3199:4160,1]
        on,=np.flatnonzero(np.diff(level)>0)+1
        off,=np.flatnonzero(np.diff(level)<0)+1
        x1,x2=X(on/32),X(off/32)
        line(X(0),y+9,X(30),y+9)
        svg.append(f'<rect x="{x1}" y="{y-11}" width="{x2-x1}" height="20" fill="{colors[i]}"/>')
        label(x2+10,y+5,title+'   ·   '+ru((off-on)/32,5).rstrip('0')+' мс',16)
label(563,688,'Время от первого входного фронта, мс',18,'middle')
label(34,715,'Частота расчёта 32 кГц. Длительность входного импульса 1 мс. Ширина полосы равна длительности выхода.',15)
svg.append('</svg>')
text=''.join(svg)
ET.fromstring(text)
(output/'Response.svg').write_text(text,encoding='utf-8')
