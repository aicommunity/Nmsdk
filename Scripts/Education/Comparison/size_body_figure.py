"""Paired error tables at the same C++ step."""
import pymupdf as pdf
from size_body import out, read, folder, unique

def draw():
    doc=pdf.open()
    p=doc.new_page(width=820,height=390)
    ink=(.08,.17,.28)
    def label(x,y,s,size=11,color=ink):
        p.insert_text((x,y),s,fontsize=size,fontname='arial',fontfile='C:/Windows/Fonts/arial.ttf',color=color)
    rows=[r for r in read(folder+'Comparison') if r['Hz']=='32000']
    label(26,32,'Влияние допуска решателя ode45 на согласие трёх реализаций',18)
    label(26,55,'Максимальная разность средних потенциалов тела в условных единицах. Частота расчёта C++ равна 32 кГц.',12)
    for i,control in enumerate([False,True]):
        left=26+i*399
        label(left,89,['Исходный допуск 0,001','Контрольный допуск 0,000000001'][i],14)
        label(left+130,117,'Число сегментов тела',11)
        label(left,141,'D')
        for col,n in enumerate([1,2,3,4,6]):
            x=left+22+col*70
            label(x+30,141,str(n))
            for d in range(4):
                y=151+d*38
                if col==0:label(left,y+22,str(d))
                r=unique([v for v in rows if v['group']==f'SizeD{d}' and v['cell']==f'L{n}' and ('tol' in v['series'])==control])
                v=float(r['maximum_au'])
                bg=(.82,.94,.92) if v<=.0005 else (1,.89,.79)
                p.draw_rect(pdf.Rect(x,y,x+68,y+36),color=None,fill=bg)
                label(x+10,y+22,f'{v:.7f}'.replace('.',','),11)
    label(26,330,'D — число участков дендрита от места воздействия до тела. При D = 0 синапс находится на теле.',12)
    for x,col,text in [(26,(1,.89,.79),'Разность больше 0,0005'),(425,(.82,.94,.92),'Разность не превышает 0,0005')]:
        p.draw_rect(pdf.Rect(x,350,x+22,366),color=None,fill=col)
        label(x+32,362,text,12)
    p.get_pixmap(matrix=pdf.Matrix(2,2)).save(out/'Tolerance.png')
    p.get_pixmap().save('.lab/size-preview.png')

if __name__=='__main__':draw()
