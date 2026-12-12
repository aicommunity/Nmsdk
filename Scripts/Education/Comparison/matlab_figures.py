"""Plot measured traces in their native dimensionless scales. No visual time shifts."""
from campaign import root,np,csv
from xml.sax.saxutils import escape
from pathlib import Path
import xml.etree.ElementTree as ET
def rows(p):
    with (root/p).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
ports=rows('MATLAB/Direct/Ports/101/ports.csv')
def signal(label,port=2):
    item,=[p for p in ports if p['block']=='Paper2022/'+label and int(p['port'])==port]
    return np.loadtxt(root/'MATLAB/Direct/Signals/101-B_matrix-0'/(item['key']+'.csv.gz'),delimiter=',').T
ink='#172c42';light='#dbe4eb';native='#d06125';ref='#166664';mat='#1b54bb'
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1360" height="1030" viewBox="0 0 1360 1030" font-family="Segoe UI,Arial,sans-serif" fill="'+ink+'"><rect width="1360" height="1030" fill="#fff"/>']
def note(x,y,label,size=17,anchor='start',bold=False):
    svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{600 if bold else 400}">{escape(label)}</text>')
def line(x,y,x1,y1,color=light,width=1):
    svg.append(f'<path d="M{x:.2f} {y:.2f}L{x1:.2f} {y1:.2f}" fill="none" stroke="{color}" stroke-width="{width}"/>')
def panel(i,title,xmax,yticks,series,xticks):
    x=110+650*(i%2);y=203+336*(i//2);w=540;h=215
    note(x-70,y-35,title,20,bold=True)
    fx=lambda t:x+t*w/xmax
    fy=lambda a:y+h-(a-yticks[0])*h/(yticks[-1]-yticks[0])
    for a in yticks:
        line(x,fy(a),x+w,fy(a))
        note(x-10,fy(a)+5,('%g'%a).replace('.',','),16,'end')
    for t in xticks:
        line(fx(t),y,fx(t),y+h)
        note(fx(t),y+h+22,str(t),16,'middle')
    for t,v,color,dash in series:
        points=' '.join(f'{fx(q):.2f},{fy(z):.2f}' for q,z in zip(t,v) if -.000001<=q<=xmax+.000001)
        svg.append(f'<polyline points="{points}" stroke="{color}" stroke-width="2.5" stroke-dasharray="{dash}" fill="none" stroke-linejoin="round"/>')
    note(x+w/2,y+h+49,'Время от входного фронта, мс',16,'middle')
note(40,52,'Сегментный нейрон. Сопоставление ответов',32,bold=True)
note(40,86,'Потенциал дан в условных единицах. Для C++ шаг равен 0,03125 мс. В Simulink использован исходный решатель.',18)
for dx,col,label in [(40,mat,'Simulink'),(310,ref,'NArticleNeuron'),(640,native,'Составная PulseLib')]:
    line(dx,122,dx+40,122,col,4)
    note(dx+52,128,label,18)
for i,(group,case,name,edge,xmax,yticks,xticks,title) in enumerate([
    ('Fig5','CSNM','Zone1',.1,30,[-.12,-.10,-.08,-.06,-.04],[0,5,10,15,20,25,30],'А. Один сегмент, коэффициент входа 0,3'),
    ('Fig6_S1','S1D3','Fig6_S1D3/CSNM LTZone',.5,100,[-.08,-.06,-.04,-.02],[0,20,40,60,80,100],'Б. Подпороговый ответ, три участка дендрита'),
    ('Fig8_S2','S2D2','Fig8_S2D2/CSNM LTZone',.5,35,[-.12,-.10,-.08,-.06,-.04],[0,5,10,15,20,25,30,35],'В. Два участка тела, дальний вход дендрита')]):
    tm,m=signal(name)
    z=np.loadtxt(root/f'Results/Traces/{group}-{case}-32000.csv.gz',delimiter=',',skiprows=1)
    panel(i,title,xmax,yticks,[(z[:,1],z[:,3],native,'none'),((tm-edge)*1000,m,mat,'none'),(z[:,1],z[:,5],ref,'6 5')],xticks)
m=rows('MATLAB/Direct/Figure6.csv')
a=[r for r in rows('Results/N01/Comparison.csv') if r['model']=='SimpleNeuronTest' and r['cpp_Hz']=='32000']
note(690,504,'Г. Ранний нейрон N01, восемь разрядов',20,bold=True)
for t in range(0,241,40):
    x=830+460*t/240
    line(x,539,x,754)
    note(x,776,str(t),16,'middle')
for j,(label,values,color) in enumerate([('Рис. 6, 2015',[float(q['graph_relative_ms']) for q in m],ink),
            ('Simulink',[float(q['matlab_relative_ms']) for q in m],mat),
            *[(r['implementation'],[float(q) for q in r['cpp_events_ms'].split(';')],ref if r['implementation']=='NArticleNeuron' else native) for r in reversed(a)]]):
    y=565+j*53
    note(815,y+6,label,16,'end')
    line(830,y,1290,y)
    for t in values:
        x=830+460*t/240
        line(x,y-15,x,y+15,color,3)
note(1060,803,'Время от входного фронта, мс',16,'middle')
line(40,855,1320,855)
note(40,895,'На графиках А–В линии Simulink и NArticleNeuron практически накладываются друг на друга.',19,bold=True)
note(40,929,'В точках сброса небольшая разница во времени может давать большую мгновенную ошибку потенциала.',18)
note(40,962,'На панели Г каждая черта обозначает начало импульса. Первая строка получена по опубликованному рисунку.',18)
note(40,995,'Источники данных   •   MATLAB/Direct   •   Results/Traces   •   Results/N01',15)
svg.append('</svg>')
result='\n'.join(svg)+'\n'
ET.fromstring(result)
(root/'Figures/Simulink-Cpp.svg').write_bytes(result.encode('utf-8'))
