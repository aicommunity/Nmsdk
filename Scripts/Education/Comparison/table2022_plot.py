"""Visual comparison of two Simulink runs with previously digitized paper markers."""
from table2022_results import rows,dest
from PIL import Image,ImageDraw,ImageFont

def make():
    records=rows(dest/'Graphs.csv')
    im=Image.new('RGB',(1400,800),'white')
    d=ImageDraw.Draw(im)
    dark='#17334c';teal='#007f72';orange='#bf591b'
    def label(x,y,text,size=18,color=dark,anchor='lm',bold=False):
        font=ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf',size)
        d.text((x,y),text,fill=color,font=font,anchor=anchor)
    def marker(x,y):
        d.ellipse((x-6,y-6,x+6,y+6),fill='white',outline=dark,width=3)
    label(45,42,'Влияние пресинаптического торможения на отклик CSNM',34,bold=True)
    label(45,87,'Две настройки одной схемы Simulink. Во всех трёх опытах коэффициент входа равен единице.',23)
    marker(54,141)
    label(78,141,'Точки публикации',22)
    for x,title,col in [(365,'C2   Торможение выключено',teal),(845,'C3   Торможение включено, ζ = 1',orange)]:
        d.line((x,141,x+46,141),fill=col,width=5)
        label(x+58,141,title,22,col)
    for ix,(header,subtitle,ids,ticks,xlabel) in enumerate([
        ('Рис. 6   Размер тела','Дендрит отсутствует',[f'S{i}D0' for i in range(1,5)],[-.06,-.02,.02,.06,.10,.14,.18],'Число сегментов тела'),
        ('Рис. 7   Число синапсов','Один сегмент тела, три на дендрите',[f'Syn{i}' for i in range(1,11)],[-.05,0,.05,.1,.15,.2,.25,.3,.35],'Число активных синапсов'),
        ('Рис. 8   Задержка','Два сегмента тела',[f'S2D{i}' for i in range(4)],list(range(0,29,4)),'Число сегментов дендрита')]):
        left=110+ix*456
        label(left-63,218,header,24,bold=True)
        label(left-63,252,subtitle,19)
        label(left-63,300,'Задержка, мс' if ix==2 else 'Максимум потенциала, усл. ед.',18)
        def X(j):return left+332*j/(len(ids)-1)
        def Y(v):return 634-(v-ticks[0])*297/(ticks[-1]-ticks[0])
        for v in ticks:
            y=Y(v)
            d.line((left,y,X(len(ids)-1),y),'#cdd9e0',1)
            label(left-12,y,str(v).replace('.',','),17,anchor='rm')
        def extract(key,which):
            r,=[r for r in records if r['group'].startswith('Fig'+str(ix+6)) and r['case']==key and r['profile']==which]
            return r
        for profile,col in [('C2',teal),('C3',orange)]:
            xy=[(X(j),Y(float(extract(key,profile)['simulated']))) for j,key in enumerate(ids)]
            assert all(336<=y<=635 for x,y in xy)
            d.line(xy,col,4)
            for x,y in xy:d.ellipse((x-4,y-4,x+4,y+4),fill=col)
        for j,key in enumerate(ids):
            label(X(j),662,str(j+int(ix!=2)),17,anchor='mm')
            marker(X(j),Y(float(extract(key,'C2')['digitized'])))
        label(left+166,708,xlabel,20,anchor='mm')
    label(45,766,'Бахшиев, Демчева (2022). Координаты маркеров получены с опубликованных графиков. Линии соединяют расчётные точки.',18)
    im.save(dest/'Profiles.png')
if __name__=='__main__':make()
