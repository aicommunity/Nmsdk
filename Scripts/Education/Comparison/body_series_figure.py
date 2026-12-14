"""Observed potentials of two autonomous cells and the recurrent pair."""
import pymupdf as pdf
from body_series import np, signal, cpp, out, group

def draw():
    doc=pdf.open()
    p=doc.new_page(width=850,height=500)
    ink=(.08,.16,.24)
    blue=(.04,.34,.63)
    red=(.75,.22,.07)
    guide=(.83,.87,.9)
    def label(x,y,s,size=11,color=ink):
        p.insert_text((x,y),s,fontsize=size,fontname='arial',fontfile='C:/Windows/Fonts/arial.ttf',color=color)
    def number(x):
        return f'{x:.5g}'.replace('.',',')
    def panel(x0,y0,left,right,low,high,ticks,title,curves):
        label(x0,y0-14,title,12)
        X=lambda x:x0+322*(x-left)/(right-left)
        Y=lambda y:y0+132*(high-y)/(high-low)
        for t in ticks:
            p.draw_line((x0,Y(t)),(X(right),Y(t)),color=guide,width=.6)
            label(x0-46,Y(t)+4,number(t),10)
        for t in np.linspace(left,right,5):
            p.draw_line((X(t),y0),(X(t),y0+132),color=guide,width=.6)
            label(X(t)-6,y0+148,number(t),10)
        for t,v,col in curves:
            i=(t>=left)&(t<=right)
            check=v[i]
            assert min(check)>=low and max(check)<=high
            p.draw_polyline(list(zip(X(t[i]),Y(check))),color=col,width=1)
    label(26,27,'Средний потенциал тела и погрешность его расчёта',17)
    label(26,49,'Слева показаны записи Simulink, справа — абсолютные разности с двумя расчётами C++ при 32 кГц.',12)
    label(26,68,'Потенциал в условных единицах. Время от начала моделирования в мс.',11)
    label(515,68,'PulseLib',11,blue)
    label(611,68,'NArticleNeuron',11,red)
    for i,(mid,e,g,c,n,name,left,right,low,high,ticks,title) in enumerate([
        ('013',7,'PaceSize','P2',2,'Pacemaker2 Cell',0,100,-.016,.005,[-.015,-.01,-.005,0,.005],'Пейсмекерная клетка P2'),
        ('016',9,group,'Renshaw',1,'Simple Cell',780,800,-.03,.03,[-.03,-.015,0,.015,.03],'Клетка Реншоу')]):
        t,v=signal(mid,e,name,3)
        v/=n
        x,z,*_=cpp(g,c,n,32000)
        grid=np.arange(len(x)+1)/32000
        panel(70,116+208*i,left,right,low,high,ticks,title,[(1000*t,v,ink)])
        curves=[]
        for a,col in [(x,blue),(z,red)]:
            times=np.union1d(t,grid)
            err=abs(np.interp(times,t,v)-np.interp(times,grid,np.r_[0,a]))
            curves.append((1000*times,err,col))
        panel(494,116+208*i,left,right,0,.0005,[0,.00025,.0005],'Разность с Simulink',curves)
    p.get_pixmap(matrix=pdf.Matrix(2,2)).save(out/'Potential.png')
    p.get_pixmap().save('.lab/series-preview.png')

if __name__=='__main__':draw()
