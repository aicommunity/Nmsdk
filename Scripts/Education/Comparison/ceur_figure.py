"""Original comparison plots from the measured event tables, without source artwork."""
from campaign import root,csv
from xml.sax.saxutils import escape
from xml.etree import ElementTree as ET

def rows(path):
    with (root/path).open(encoding='utf-8-sig') as file:return list(csv.DictReader(file))

ink='#163950';green='#00776a';orange='#ae4c15';blue='#225bbd';muted='#496271';grid='#d9e3ea'
doc=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="962" viewBox="0 0 1240 962" font-family="Segoe UI,Arial,sans-serif" fill="{ink}"><rect width="1240" height="962" fill="white"/>']
def note(x,y,label,size=18,c=ink,anchor='start',w=400):
    doc.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{w}" fill="{c}">{escape(str(label))}</text>')
def line(x,y,r,b,c=grid,width=1):
    doc.append(f'<path d="M{x} {y}L{r} {b}" fill="none" stroke="{c}" stroke-width="{width}"/>')
def dot(x,y,c,size=5):
    doc.append(f'<circle cx="{x}" cy="{y}" r="{size}" fill="{c}"/>')
def fmt(a):return ('%.1f'%float(a)).replace('.',',')
note(52,54,'Сопоставление опытов 2015 года с двумя версиями NeuroMatlab',30,ink,w=650)
note(52,108,'А    Влияние размера тела на одиночный ответ',23,ink,w=600)
note(52,144,'Число разрядов',18,muted)
note(672,144,'Частота, Гц',18,muted)
for x,limit,step in [(96,8,2),(715,120,30)]:
    fy=lambda a:363-200*a/limit
    for v in range(0,limit+1,step):
        line(x,fy(v),x+428,fy(v))
        note(x-12,fy(v)+5,v,15,muted,'end')
    for row in rows('Results/2015/Figure7-Interpretations.csv'):
        if row['method']!='Simulink 2015' or row['group']!='SizeD3':continue
        n=int(row['cell'][1:])
        u=x+18+78*(n-1)
        note(u,388,n,17,muted,'middle')
        a,b=[float(row[k]) for k in (['paper_Np','spikes'] if limit==8 else ['paper_Hz','inverse_ISI_Hz'])]
        line(u,fy(a),u,fy(b),muted,2)
        dot(u,fy(a),orange,5.5);dot(u,fy(b),green,5.5)
    note(x+214,416,'Число участков тела',17,muted,'middle')
dot(60,459,orange)
note(77,465,'Рис. 7 публикации',17,orange)
dot(345,459,green)
note(363,465,'Схема 2015 года, дальний вход. Частота рассчитана по межимпульсным интервалам.',17,green)
line(52,492,1186,492)
note(52,537,'Б    Ответ мотонейрона на участке записи с 14 входными импульсами',23,ink,w=600)
note(52,571,'Решатель ode45, относительный допуск 10⁻⁷. Отрезки показывают диапазон числа разрядов по всем окнам.',17,muted)
data=rows('Results/2015/Figure10-Range.csv')
scale=lambda n:418+16.5*n
for n in [0,5,10,15,20,25,30,35,40,45]:
    line(scale(n),597,scale(n),831)
    note(scale(n),853,n,16,muted,'middle')
for j,(version,p,k) in enumerate([('Рис. 10',0,0),('2015',20,1),('2021',20,1),('2021',20,2),('2015',35,1),('2021',35,1)]):
    y=618+39*j
    if not p:
        text='Статья, подпись 50 Гц'
        intervals=[(7,7),(21,21)]
    else:
        text=f'Версия {version}   /   {p} мс   /   ξ возврата = {k}'
        method='2015 ode45 tight' if version=='2015' else 'ode45 tight'
        row,=[r for r in data if r['method']==method and int(r['period_ms'])==p and int(r['return_ksi'])==k]
        intervals=[(int(row[q+'_min']),int(row[q+'_max'])) for q in ['motor','open']]
    note(52,y+5,text,17,ink,w=600 if not p else 400)
    for (a,b),c in zip(intervals,[green,blue]):
        line(scale(a),y,scale(b),y,c,5)
        dot(scale(a),y,c);dot(scale(b),y,c)
        note(scale(a)-12 if c==green else scale(b)+12,y+5,str(a) if a==b else f'{a}–{b}',16,c,
             'end' if c==green else 'start')
dot(60,889,green)
note(78,895,'Возврат включён',17,green)
dot(344,889,blue)
note(362,895,'Возврат отключён',17,blue)
note(52,934,'35 мс — дополнительная проверка по шкале рисунка. В расчёте по подписи использован период 20 мс.',17,muted)
doc.append('</svg>')
svg='\n'.join(doc)+'\n'
ET.fromstring(svg)
(root/'Figures/CEUR2015.svg').write_text(svg,encoding='utf-8')
