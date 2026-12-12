"""Plot N02 measurements from the released text files only."""
from campaign import csv,np,root
from xml.sax.saxutils import escape
from xml.etree import ElementTree as ET

def rows(path):
    with (root/path).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

ink='#17354b';muted='#526779';grid='#d9e3ec';teal='#007c74';blue='#225bbd';red='#b94f14'
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="940" viewBox="0 0 1180 940" fill="{ink}" font-family="Segoe UI,Arial,sans-serif"><rect width="1180" height="940" fill="white"/>']
def note(x,y,label,sz=17,col=ink,anchor='start',w=400):
    svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{sz}" font-weight="{w}" fill="{col}">{escape(str(label))}</text>')
def line(x,y,r,b,col=grid,width=1):
    svg.append(f'<path d="M{x} {y}L{r} {b}" stroke="{col}" stroke-width="{width}"/>')
def graph(y,ticks,t0,t1,xticks,curves):
    fx=lambda t:110+1010*(t-t0)/(t1-t0)
    fy=lambda a:y+200*(ticks[-1]-a)/(ticks[-1]-ticks[0])
    for a in ticks:
        line(110,fy(a),1120,fy(a))
        note(98,fy(a)+5,('%g'%a).replace('.',','),16,muted,'end')
    for t in xticks:
        line(fx(t),y,fx(t),y+200)
        note(fx(t),y+224,t,16,muted,'middle')
    for time,data,color,dash in curves:
        points=' '.join(f'{fx(t):.2f},{fy(a):.2f}' for t,a in zip(time,data) if t0<=t<=t1)
        svg.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.7" stroke-linejoin="round" stroke-dasharray="{dash}"/>')
def legend(y,items):
    for x,label,col in items:
        line(x,y,x+33,y,col,4)
        note(x+44,y+6,label,17)
note(48,52,'N02. Потенциал тела и время отдельных разрядов',32,w=600)
note(48,88,'Сопоставление исходных схем Simulink с расчётами NeuroModeler при частоте 32 кГц.',19,muted)
note(48,142,'А. Четыре синапса на одной из двух ветвей дендрита',22,w=600)
legend(176,[(110,'Simulink',blue),(380,'NArticleNeuron',teal),(720,'Составная PulseLib',red)])
x=np.loadtxt(root/'Results/N02-dendrites/ModGenSyn-Spaced-32000.csv.gz',delimiter=',',skiprows=1)
port,=[p['key'] for p in rows('MATLAB/Direct/Ports/009/ports.csv') if p['block'].endswith('ModGenSyn1') and p['port']=='3']
t,v=np.loadtxt(root/'MATLAB/Direct/Signals/009-A-0'/(port+'.csv.gz'),delimiter=',').T
graph(202,[0,.005,.01,.015,.02,.025],480,840,range(480,841,40),[
    (x[::4,0]*1000,x[::4,1],red,'none'),(t*1000,v,blue,'none'),(x[::4,0]*1000,x[::4,2],teal,'7 5')])
note(610,454,'Время от начала опыта, мс. Потенциал дан в условных единицах.',17,muted,'middle')
note(48,514,'Б. Разность времени разряда NArticleNeuron и Simulink, мс',22,w=600)
legend(550,[(110,'Исходный допуск 0,001',blue),(570,'Контрольный допуск 0,0000001',teal)])
curves=[]
for src,color in [('Comparison',blue),('Tolerance',teal)]:
    z,=[r for r in rows('Results/N02-frequency/'+src+'.csv') if r['cell']=='Large 2-1' and r['cpp_Hz']=='32000' and r['implementation']=='NArticleNeuron']
    a,b=[np.fromstring(z[key],sep=';') for key in ['cpp_events_ms','matlab_events_ms']]
    assert len(a)==len(b)==99
    curves.append((range(1,100),a-b,color,'none'))
graph(578,[-12,-10,-8,-6,-4,-2,0,2],1,99,[1,10,20,30,40,50,60,70,80,90,99],curves)
note(610,835,'Порядковый номер разряда при входной частоте 50 Гц',17,muted,'middle')
line(48,860,1132,860)
note(48,895,'В обоих расчётах Simulink зарегистрировано 99 разрядов. Уточнение допуска ode45 сокращает',18,w=600)
note(48,922,'максимальную разность по модулю с 10,13 до 0,36 мс. Все события сопоставлены в порядке появления.',18)
svg.append('</svg>')
result='\n'.join(svg)+'\n'
ET.fromstring(result)
(root/'Figures/N02.svg').write_bytes(result.encode('utf8'))
