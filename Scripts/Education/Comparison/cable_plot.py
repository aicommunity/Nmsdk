"""Plot measured channel outputs on a shared time and potential scale."""
from PIL import Image,ImageDraw,ImageFont
from cable_time import root,target,names,chan,np

def plot():
    folder=root/target
    im=Image.new('RGB',(1260,610),'white')
    d=ImageDraw.Draw(im)
    def label(x,y,text,size=20,clr='#183147',anchor='lm',bold=False):
        font=ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf',size)
        d.text((x,y),text,fill=clr,font=font,anchor=anchor)
    label(45,39,'Кабель длиной 200 мкм. Потенциал в последнем внутреннем узле',30,bold=True)
    label(45,82,'Входной импульс подан с 5-й до 6-й мс. Потенциал выражен в условных единицах.',22)
    series=[('before','До исправления','#9e5125'),('reset','Сетка по частоте среды','#195eb2'),
            ('continuous','С переносом распределения','#067969')]
    for x,(_,title,color) in zip([54,380,786],series):
        d.line((x,134,x+44,134),color,5)
        label(x+55,134,title,21,color)
    for left,hz in [(102,8000),(708,32000)]:
        label(left+238,187,str(hz//1000)+' кГц',24,anchor='mm',bold=True)
        def X(t):return left+t*24
        def Y(v):return 510-200*v
        d.rectangle((X(5),Y(1.4),X(6),Y(-.2)),fill='#f3ede0')
        for v in [-.2,0,.2,.4,.6,.8,1,1.2,1.4]:
            d.line((left,Y(v),X(20),Y(v)),'#95a7b3' if not v else '#d6dfe4',2 if not v else 1)
            label(left-12,Y(v),str(v).replace('.',','),17,anchor='rm')
        for t in range(0,21,5):
            label(X(t),571,str(t),18,anchor='mm')
        for version,_,color in series:
            with np.load(folder/f'{version}-{hz}-0.0002.npz') as data:
                signal=data[names[0]+chan+'.Output'][:,0]
                time=data['clock'][:,0]*1000
                pts=[(X(t),Y(v)) for t,v in zip(time,signal) if t<=20]
                assert all(220<=y<=550 for _,y in pts)
                d.line(pts,color,3)
    label(628,592,'Время, мс',19,anchor='mm')
    im.save(folder/'Cable.png')

if __name__=='__main__':plot()
