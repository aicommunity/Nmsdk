"""Log-scale plot of two maxima, not their sum."""
from n01_sampling import directory,rows
from PIL import Image,ImageDraw,ImageFont
from math import log10

image=Image.new('RGB',(1260,790),'white')
draw=ImageDraw.Draw(image)
ink='#10364a'
mint='#007767'
red='#b44721'
def text(x,y,s,size=21,color=ink,bold=False,anchor='lm'):
    font=ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf',size)
    draw.text((x,y),s,font=font,fill=color,anchor=anchor)
def xpos(v):return 355+(log10(v)+5)*130
def mark(x,y,record):
    if record:draw.ellipse((x-7,y-7,x+7,y+7),fill=mint)
    else:draw.rectangle((x-6,y-6,x+6,y+6),fill=red)

text(42,44,'N01. Как шаг расчёта и частота записи влияют на потенциал тела',31,bold=True)
text(42,90,'Максимумы абсолютных разностей в условных единицах. Шкала логарифмическая.',22)
for x,name,record in [(50,'Запись каждого восьмого отсчёта расчёта на 256 кГц',True),(655,'Переход к расчёту на 32 кГц при той же записи',False)]:
    mark(x,138,record)
    text(x+19,138,name,20)
for i,label in enumerate(['0,00001','0,0001','0,001','0,01','0,1','1','10']):
    x=355+i*130
    draw.line((x,195,x,697),fill='#cddbe0',width=2)
    text(x,184,label,18,anchor='mm')
data=rows(directory/'Decimation.csv')
for i,(group,title) in enumerate([('SimpleNeuronTest','Одиночное воздействие'),('NeuronSizeActivity','Повторное воздействие'),('PresynapticInhibition','Пресинаптическое торможение')]):
    y=221+170*i
    text(42,y,title,19,bold=True)
    for j,(key,label) in enumerate([('Midpoint','PulseLib · Midpoint'),('Profile','PulseLib · Profile'),('Article','NArticleNeuron')]):
        r,=[r for r in data if r['Hz']=='32000' and r['group']==group and r['model']==key]
        yy=y+37*(j+1)
        text(60,yy,label,20)
        draw.line((335,yy,1210,yy),fill='#e5edf0')
        for field,off in [('max_sampling_au',-5),('max_residual_au',5)]:
            x=xpos(float(r[field]))
            assert 335<x<1210
            mark(x,yy+off,off<0)
text(42,745,'Максимумы могут приходиться на разные моменты. Складывать их для оценки общей ошибки нельзя.',21)
image.save(directory/'Sampling.png')
