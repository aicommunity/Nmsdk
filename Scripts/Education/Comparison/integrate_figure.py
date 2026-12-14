"""Observed responses on the same 32 kHz output grid, without shifting the traces."""
from integrate_compare import out, np
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

ink='#16324b'
grid='#d9e3eb'
colors=['#225ab9','#ad4123','#00816d']
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="708" font-family="Segoe UI,Arial,sans-serif" fill="{ink}"><rect width="100%" height="100%" fill="white"/>']


def label(x,y,s,size=17,anchor='start',color=ink,bold=400):
    svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}" font-weight="{bold}">{escape(s)}</text>')


def line(x,y,r,b,color=grid,w=1):
    svg.append(f'<path d="M{x} {y}L{r} {b}" stroke="{color}" stroke-width="{w}"/>')


def draw(x,y,col,w=2):
    points=' '.join(f'{a:.2f},{b:.2f}' for a,b in zip(x,y))
    svg.append(f'<polyline points="{points}" fill="none" stroke="{col}" stroke-width="{w}"/>')


def axis(top,span):
    def X(t):return 108+t*942/span
    def Y(v):return top+(-.05-v)*4000
    for v in [-.05,-.055,-.06,-.07,-.08,-.09,-.10]:
        y=Y(v)
        if v==-.055:
            svg.append(f'<path d="M108 {y}H1050" stroke="{ink}" stroke-dasharray="6 6" fill="none"/>')
        else:line(108,y,1050,y)
        label(95,y+5,f'{v:.3f}'.replace('.',','),15,'end')
    for s in np.linspace(0,span,9):
        line(X(s),top,X(s),top+200)
        label(X(s),top+222,f'{s:.0f}',16,'middle')
    return X,Y


label(33,38,'Влияние утечки на ответ интегратора',27,bold=600)
label(33,71,'а. Потенциал, усл. ед. Два входных импульса с интервалом 200 мс',19,bold=600)
with np.load(out/'Isolation-32000.npz') as data:
    pair,single=[dict(zip(data['columns'],data[k].T)) for k in ('pair','single')]
t=np.arange(1,len(pair['pulse'])+1)/32
X,Y=axis(116,400)
for x,col,title in [(110,colors[0],'IaFMidpoint, с утечкой'),(421,colors[1],'NIntegrateAndFireNeuron, без утечки')]:
    line(x,96,x+30,96,col,3)
    label(x+42,101,title,16)
for k,col in [('PulseLib',colors[0]),('Matched',colors[1])]:
    draw(X(t),Y(pair[k]),col,2.4)
for s in [100,300]:
    label(X(s)-6,131,'вход',14,'end')
label(579,365,'Время от начала расчёта, мс',16,'middle')
label(33,403,'б. Ответ интегратора без утечки на импульс в момент 300 мс',19,bold=600)
for x,col,title in [(110,colors[1],'После первого импульса'),(421,colors[2],'При отсутствии первого импульса')]:
    line(x,429,x+30,429,col,3)
    label(x+42,434,title,16)
X,Y=axis(453,16)
cut=(t>=300)&(t<=316)
for data,col in [(pair,colors[1]),(single,colors[2])]:
    y=data['Matched'][cut]
    draw(X(t[cut]-300),Y(y),col,2.5)
    k,=np.flatnonzero(np.diff(y)<-.02)+1
    latency=t[cut][k]-300
    label(X(latency)+7,509,(f'{latency:.5f}'.rstrip('0')+' мс').replace('.',','),16,color=col,bold=600)
label(579,695,'Время от фронта второго импульса, мс',16,'middle')
svg.append('</svg>')
result=''.join(svg)
ET.fromstring(result)
(out/'Leak.svg').write_text(result,encoding='utf-8')
