"""Verify causality of a one-tick transfer and plot differences on original clocks."""
from bin2012_factors import out,read_rows,settings,Path,zipfile,np,csv,sys,hashlib
from PIL import Image,ImageFont,ImageDraw
dest=out/'Factors'

def audit(path):
    checks=read_rows(dest/'Repeat.csv')
    rows=[]
    with zipfile.ZipFile(path) as z:
        assert len(checks)==len(z.namelist())==96
        for r in checks:assert hashlib.sha256(z.read(r['file'])).hexdigest()==r['both_runs_sha256']
        for cap in (1,100):
            for hz in settings()['adapter_Hz'][:6]:
                def q(tag):
                    return np.frombuffer(z.read(f'{cap}-{hz}-{tag}.bin'),dtype='<f8').reshape((10*hz,3))
                for fb in [0,1]:
                    prev,now=q(f'H0{fb}'),q(f'H1{fb}')
                    assert np.array_equal(prev[:,2],now[:,2])
                    assert np.array_equal(prev[1:,:2],now[:-1,:2])
                    assert prev[0,0]==now[-1,0]==0
                    rows.append([cap,hz,fb,len(prev)-1,1000/hz,np.count_nonzero(prev[:,0]!=now[:,0]),
                                 np.max(abs(prev[1:,1]-now[:-1,1]))])
    with (dest/'Delivery.csv').open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([['nF','Hz','current_feedback','sample_pairs',
            'advance_ms','different_levels_on_original_grid','filter_error_one_tick_test'],*rows])

def plot():
    data=read_rows(dest/'Events.csv')
    img=Image.new('RGB',(1920,1060),'white')
    d=ImageDraw.Draw(img)
    ink='#172c46'
    def label(x,y,txt,size=28,c=ink,anchor='lm',bold=False):
        font=ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf',size)
        d.text((x,y),txt,font=font,fill=c,anchor=anchor)
    label(80,64,'N03. Отклонение времени каждого разряда от Simulink',48,bold=True)
    label(80,133,'Частота расчёта 128 кГц. Положительные значения соответствуют запаздыванию.',32)
    tags={'E0':('#28589b','Эйлер, конец шага'),'E1':('#007c72','Эйлер, внутри шага'),
          'R0':('#bb4c19','РК4, конец шага'),'R1':('#763995','РК4, внутри шага')}
    for i,(tag,(color,title)) in enumerate(tags.items()):
        x=80+450*i
        d.line((x,215,x+46,215),fill=color,width=7)
        label(x+62,215,title,30)
    for left,cap,n,tick in [(140,1,18,3),(1050,100,26,50)]:
        label(left,305,f'Ёмкость дендрита {cap} нФ',34,bold=True)
        label(left,368,'Отклонение, мс',26)
        def x(i):return left+(i-1)*760/(n-1)
        def y(v):return 858-v/tick*89
        for k in range(6):
            yy=y(k*tick)
            d.line((left,yy,x(n),yy),fill='#cbd6e1',width=2)
            label(left-20,yy,str(k*tick),27,anchor='rm')
        for i in [1,*range(5,n-1,5),n]:
            label(x(i),905,str(i),27,anchor='mm')
        for tag,(color,title) in tags.items():
            r=[a for a in data if a['Hz']=='128000' and a['series']==tag and int(a['nF'])==cap]
            assert len(r)==n and all(-.02<float(a['error_ms'])/tick<5 for a in r)
            pts=[(x(int(a['rank'])),y(float(a['error_ms']))) for a in r]
            d.line(pts,fill=color,width=5)
            for u,v in pts:d.ellipse((u-6,v-6,u+6,v+6),fill=color)
        label(left+380,986,'Номер разряда',30,anchor='mm')
    img.save(dest/'Events.png')

if __name__=='__main__':
    audit(Path(sys.argv[1]))
    plot()
