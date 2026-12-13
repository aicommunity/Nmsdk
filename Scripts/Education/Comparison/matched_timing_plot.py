"""Draw signed timing differences from the measured events, without interpolation."""
from matched_timing import out,rows,np
from PIL import Image,ImageDraw,ImageFont

def plot():
    m=[float(r['time_ms']) for r in rows(out/'Events.csv')
       if (r['group'],r['case'],r['reltol_exponent'])==('FF50','L2P4','11')]
    events=rows(out/'FF50-Events.csv')
    assert len(m)==99
    img=Image.new('RGB',(1800,860),'white')
    d=ImageDraw.Draw(img)
    ink='#172e44'
    def label(x,y,t,size=27,anchor='lm',bold=False,color=ink):
        font=ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf',size)
        d.text((x,y),t,font=font,anchor=anchor,fill=color)
    label(72,66,'Время разрядов относительно Simulink',48,bold=True)
    label(72,128,'FFCharacteristic  /  Large 2-1      •      Вход 50 Гц      •      99 разрядов      •      RelTol = 10⁻¹¹',30)
    for panel,(hz,span) in enumerate([(32000,1.5),(256000,.012)]):
        left=155+880*panel
        x=lambda i:left+710*i/98
        y=lambda v:465-204*v/span
        label(left,206,f'{hz//1000} кГц     ·     Δt, мс',32,bold=True)
        for k in range(-2,3):
            f=k*span/2
            d.line((left,y(f),x(98),y(f)),'#9aaab6' if k==0 else '#e0e6ea',3)
            label(left-16,y(f),f'{f:g}'.replace('.',','),25,'rm')
        for i in [1,20,40,60,80,99]:
            label(x(i-1),706,str(i),25,'mm')
        for model,color,radius in [('PulseLib','#036b89',6),('NArticleNeuron','#cc5018',3)]:
            seq=[r for r in events if r['case']=='L2P4' and r['model']==model and int(r['Hz'])==hz]
            assert [int(r['index']) for r in seq]==list(range(1,100))
            diff=np.array([float(r['time_ms']) for r in seq])-m
            assert np.max(abs(diff))<span
            for i,v in enumerate(diff):
                d.ellipse((x(i)-radius,y(v)-radius,x(i)+radius,y(v)+radius),fill=color)
        label(x(49),757,'Номер разряда',27,'mm')
    label(155,814,'●  PulseLib',29,bold=True,color='#036b89')
    label(400,814,'●  NArticleNeuron',29,bold=True,color='#cc5018')
    label(1035,814,'Масштабы по вертикали различаются',27)
    img.save(out/'FF50.png')

if __name__=='__main__':
    plot()
