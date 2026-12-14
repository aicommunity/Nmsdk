"""Original raster of recorded Simulink events in the last 0.5 s of N03."""
from retention_cycle import dest,read,measured,Path,sys
from PIL import Image,ImageDraw,ImageFont

def plot(folder):
    img=Image.new('RGB',(1920,1060),'white')
    d=ImageDraw.Draw(img)
    ink='#152e44'
    muted='#465c6a'
    def label(x,y,text,size=28,anchor='lm',bold=False,color=ink):
        font=ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf',size)
        d.text((x,y),text,font=font,anchor=anchor,fill=color)
    label(64,68,'Разряды Multistate после окончания возбуждения',48,bold=True)
    label(64,132,'Simulink    /    Последний входной импульс в 6,8 с    /    Тормозной вход неактивен',31,color=muted)
    left,right=710,1850
    x=lambda t:left+(right-left)*(t-9.5)/.5
    for xx,caption in [(64,'Участки'),(255,'Тело'),(430,'Q'),(565,'Частота')]:
        label(xx,222,caption,28,bold=True)
    label(left,222,'Начала разрядов',28,bold=True)
    for i in range(6):
        t=9.5+i*.1
        d.line((x(t),268,x(t),861),'#c4cfd5',2)
        label(x(t),899,f'{t:.1f}'.replace('.',','),27,'mm',color=muted)
    label((left+right)/2,955,'Время, с',29,'mm')
    n=0
    for r in read(dest/'Cycle.csv'):
        if not r['case'].startswith('N03'):continue
        y=321+120*n
        n+=1
        c=int(r['body_nF'])
        cap=int(r['case'].split('_C')[1])
        _,q,events=measured(folder,r['case'],r['block'],c)
        freq=1/(float(r['on_s'])+float(r['off_s']))
        color={1:'#006e79',10:'#79568c',100:'#b3471b'}[cap]
        label(64,y,f'{cap} нФ',30)
        label(255,y,f'{c} нФ',30)
        label(430,y,f'{q[-1]:.5f}'.replace('.',','),28,'mm',True,color)
        label(625,y,f'{freq:.2f}'.replace('.',','),30,'mm',True)
        d.line((left,y+33,right,y+33),'#d0d9de',2)
        for t in events[(events>=9.5)&(events<10)]:
            d.line((x(t),y-31,x(t),y+32),color,4)
    assert n==5
    label(64,1016,'Q — потенциал связанных участков в условных единицах. Частота в Гц рассчитана по уравнениям цикла.',27,color=muted)
    img.save(dest/'Discharges.png')


def response_plot():
    img=Image.new('RGB',(1920,970),'white')
    d=ImageDraw.Draw(img)
    ink='#152e44'
    color='#006e79'
    def label(x,y,text,size=28,anchor='lm',bold=False,fill=ink):
        font=ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf',size)
        d.text((x,y),text,font=font,anchor=anchor,fill=fill)
    label(64,68,'Частота разрядов и доля активного времени',48,bold=True)
    label(64,134,'Multistate Membrane Cell    /    Ёмкость тела 1 нФ    /    Установившийся режим',30)
    curve=read(dest/'Response.csv')
    peak,=read(dest/'Maximum.csv')
    events=[r for r in read(dest/'Afferent.csv') if r['mode'].endswith('_fine')]
    assert len(events)==3
    for i,(field,key,title,scale,step) in enumerate([
            ('hz','measured_hz','Частота разрядов, Гц',1,50),
            ('duty','measured_duty','Доля активного времени, %',100,20)]):
        left=134+i*930
        x=lambda q:left+q*365
        y=lambda val:735-460*val/(step*5.5)
        label(left,237,title,33,bold=True)
        for k in range(6):
            pos=y(k*step)
            d.line((left,pos,x(2),pos),'#d0d9de',2)
            label(left-18,pos,str(k*step),26,'rm')
        for k in range(5):
            label(x(k/2),774,f'{k/2:g}'.replace('.',','),26,'mm')
        d.line([(x(float(r['Q'])),y(float(r[field])*scale)) for r in curve],color,6)
        for r in events:
            a,b=x(float(r['Q'])),y(float(r[key])*scale)
            d.ellipse((a-8,b-8,a+8,b+8),fill='#b3471b',outline='white',width=2)
        if i==0:
            a,b=x(float(peak['Q'])),y(float(peak[field]))
            d.line((a,b,a,y(0)),ink,2)
            label(a+14,b+85,'Q ≈ 0,438',27,bold=True)
        label(x(1),831,'Сохранённый потенциал Q, усл. ед.',28,'mm')
    d.line((132,917,171,917),color,6)
    label(190,917,'Расчёт периода и длительности импульса',29,bold=True,fill=color)
    label(1064,917,'●   Измерения Simulink с афферентным входом',29,bold=True,fill='#b3471b')
    img.save(dest/'Response.png')

if __name__=='__main__':
    plot(Path(sys.argv[1]))
    response_plot()
