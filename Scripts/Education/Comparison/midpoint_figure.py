"""Plot measured response and individual spike times for S1D1, without time shifts."""
from midpoint_results import Stored,np,out,root,readrows
from matlab_results import events
from xml.sax.saxutils import escape
from xml.etree import ElementTree as ET

ink='#17354b';muted='#526779';grid='#d9e3ec';teal='#007c74';blue='#225bbd';red='#b94f14';violet='#70349a'
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="862" viewBox="0 0 1180 862" fill="{ink}" font-family="Segoe UI,Arial,sans-serif"><rect width="1180" height="862" fill="white"/>']
def note(x,y,label,sz=17,col=ink,anchor='start',w=400):
    svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{sz}" font-weight="{w}" fill="{col}">{escape(str(label))}</text>')
def line(x,y,r,b,col=grid,width=1):
    svg.append(f'<path d="M{x} {y}L{r} {b}" stroke="{col}" stroke-width="{width}"/>')
run=Stored()
t,u=run.read('Fig8_S1D1/CSNM LTZone',2)
tx,feedback=run.read('Fig8_S1D1/CSNM LTZone',3)
front=events(*run.read('Distal'))[0]
file='Fig8_S1-S1D1-32000.csv.gz'
old=np.loadtxt(out.parent/'ZeroStart'/file,delimiter=',',skiprows=1)
new=np.loadtxt(out/'S4'/file,delimiter=',',skiprows=1)
assert np.array_equal(old[:,[0,1,2,5,6,7]],new[:,[0,1,2,5,6,7]])
data=[('PulseLib, Эйлер',red,old[:,1],old[:,3],events(old[:,1],old[:,4])),
      ('Simulink, ode45',blue,(t-front)*1000,u,(events(tx,feedback)-front)*1000),
      ('PulseLib, новый режим',teal,new[:,1],new[:,3],new[new[:,8]>=0,1]+1000*(new[new[:,8]>=0,8]-1/32000)),
      ('NArticleNeuron',violet,new[:,1],new[:,5],new[new[:,6]>0,1]+1000*(new[new[:,6]>0,7]-1/32000))]
fx=lambda t:255+t*860/30
fy=lambda u:207+(-.05-u)*245/.075
note(40,52,'CSNM. Влияние численного метода на форму разряда',32,w=600)
note(40,88,'Один участок тела и один участок дендрита. Воздействие длится 1 мс. Шаг расчёта в C++ равен 0,03125 мс.',18,muted)
for (name,col,*_),x in zip(data,[44,314,583,930]):
    line(x,130,x+34,130,col,4)
    note(x+44,136,name,17)
note(40,180,'Потенциал тела, усл. ед.',20,w=600)
for v in [-.05,-.065,-.08,-.095,-.11,-.125]:
    line(255,fy(v),1115,fy(v))
    note(238,fy(v)+5,('%.3f'%v).replace('.',','),16,muted,'end')
for j in range(0,31,5):
    line(fx(j),207,fx(j),452)
    line(fx(j),530,fx(j),712)
    note(fx(j),737,j,16,muted,'middle')
for (name,col,t,v,ev),width,dash in zip(data,[2,5,3,2],['none','none','none','4 6']):
    pts=' '.join(f'{fx(q):.2f},{fy(z):.2f}' for q,z in zip(t,v) if -.00001<=q<=30.00001)
    svg.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{width}" stroke-dasharray="{dash}" stroke-linejoin="round"/>')
note(40,502,'Начало каждого выходного импульса',20,w=600)
for i,(name,col,t,v,ev) in enumerate(data):
    y=550+47*i
    note(238,y+6,name,17,col,'end',600)
    line(255,y,1115,y)
    for q in ev:
        if 0<=q<=30:line(fx(q),y-13,fx(q),y+13,col,5)
note(685,771,'Время от начала входного импульса, мс',17,muted,'middle')
line(40,794,1140,794)
note(40,831,'В исходном режиме PulseLib видны три разряда. В остальных расчётах четвёртый разряд возникает через 23,4 мс.',18,w=600)
svg.append('</svg>')
result='\n'.join(svg)+'\n'
ET.fromstring(result)
(root/'Figures/Midpoint.svg').write_bytes(result.encode('utf8'))
