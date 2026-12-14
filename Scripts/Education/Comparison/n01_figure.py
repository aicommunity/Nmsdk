"""Plot the measured train and onset deviations. No re-simulation or time fitting."""
from campaign import root,np,csv
from xml.sax.saxutils import escape
from xml.etree import ElementTree as ET

base=root/'Results/N01-Nonlinear'
def simple(label):
    with (base/(label+'.csv')).open(encoding='utf-8-sig') as file:
        return [r for r in csv.DictReader(file) if r['group']=='SimpleNeuronTest']

def number(v):return ('%g'%v).replace('.',',')
ink='#15374b';muted='#465f70';grid='#d5e0e6';green='#007567';rust='#b84d18';blue='#234fa6'
art=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1260" height="820" viewBox="0 0 1260 820" font-family="Arial,sans-serif" fill="{ink}">',
     '<rect width="1260" height="820" fill="white"/>']
def label(x,y,t,k=18,c=ink,anchor='start',weight=400):
    art.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{k}" font-weight="{weight}" fill="{c}">{escape(str(t))}</text>')
def line(x,y,r,b,c=grid,w=1):
    art.append(f'<path d="M{x} {y}L{r} {b}" stroke="{c}" stroke-width="{w}"/>')
def draw(points,c,w=2,dots=False):
    a=' '.join(f'{x:.2f},{y:.2f}' for x,y in points)
    art.append(f'<polyline points="{a}" stroke="{c}" stroke-width="{w}" fill="none" stroke-linejoin="round"/>')
    if dots:
        for x,y in points:art.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{c}"/>')
def legend(x,y,c,name):
    line(x,y-6,x+27,y-6,c,4);label(x+36,y,name,17,c)

lo=simple('Comparison');hi=simple('Comparison-Tight')
assert len(lo)==len(hi)==8
label(48,50,'N01. Отклик на одиночный импульс',31,weight=700)
label(48,88,'А    Потенциал на входе реле, условные единицы',21,weight=600)
label(1200,88,'SimpleNeuronTest, шаг C++ 0,03125 мс',17,muted,'end')
px=lambda t:110+1080*t/300
py=lambda v:193-6*v
for v in [10,0,-10,-20]:
    y=py(v);line(110,y,1190,y);label(92,y+6,number(v),16,muted,'end')
for t in range(0,301,50):
    x=px(t);line(x,122,x,319);label(x,344,t,16,muted,'middle')
t,v=np.loadtxt(root/'MATLAB/Direct/Signals/005-A_tol-0/b00001p003.csv.gz',delimiter=',').T
front=float(hi[0]['matlab_front_s'])
t=(t-front)*1000
draw([(px(a),py(b)) for a,b in zip(t,v) if -.00001<=a<=300],blue,3)
x=np.load(base/'SimpleNeuronTest-Small1-32000.npz')
t=x['end_s']*1000-np.flatnonzero(x['input'])[0]/32
for key,c,w in [('ref_filter_au',rust,2),('filter_au',green,1)]:
    draw([(px(a),py(b)) for a,b in zip(t,x[key]) if 0<=a<=300],c,w)
label(650,375,'Время от входного фронта, мс',17,muted,'middle')
legend(205,410,blue,'Simulink, относительный допуск 10⁻⁷')
legend(600,410,rust,'NArticleNeuron')
legend(830,410,green,'PulseLib')
label(48,465,'Б    Максимальное расхождение времени восьми разрядов, мс',21,weight=600)
for j,(source,name) in enumerate([(lo,'Исходный допуск 10⁻³'),(hi,'Уточнённый допуск 10⁻⁷')]):
    x0=138+604*j
    label(x0+214,506,name,19,ink,'middle',600)
    y=lambda v:529-38*np.log10(v)
    for k in range(6):
        yy=y(10.**(-k));line(x0,yy,x0+430,yy)
        label(x0-10,yy+5,('1' if k==0 else '0,'+'0'*(k-1)+'1'),15,muted,'end')
    for i,hz in enumerate((4,8,16,32)):
        xx=x0+143*i;line(xx,529,xx,719);label(xx,741,hz,16,muted,'middle')
    for key,c in [('NArticleNeuron',rust),('PulseLib',green)]:
        a=[float(r['max_event_delta_ms']) for r in source if r['implementation']==key]
        assert len(a)==4 and min(a)>1e-5
        draw([(x0+143*i,y(b)) for i,b in enumerate(a)],c,2.5,True)
label(637,766,'Частота расчёта C++, кГц',17,muted,'middle')
label(48,800,'На обоих графиках Б шкала по вертикали логарифмическая. Каждый результат C++ сравнивается с Simulink.',17,muted)
art.append('</svg>')
svg='\n'.join(art)+'\n'
ET.fromstring(svg)
(root/'Figures/N01-Nonlinear.svg').write_bytes(svg.encode())
