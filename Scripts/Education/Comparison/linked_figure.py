"""Draw the crossing and the measured onset differences in the coupled pair."""
import pymupdf as pdf
from linked_curves import root, dest, boundary

def draw():
    doc=pdf.open()
    p=doc.new_page(width=740,height=440)
    ink=(.09,.17,.27)
    blue=(.03,.37,.67)
    red=(.78,.24,.08)
    grid=(.81,.85,.89)
    def label(x,y,s,size=11,color=ink):
        p.insert_text((x,y),s,fontsize=size,fontname='arial',fontfile='C:/Windows/Fonts/arial.ttf',color=color)
    def line(x,y,x1,y1,color=grid,w=1):
        p.draw_line((x,y),(x1,y1),color=color,width=w)
    rows=[r for r in boundary() if r[0]==128000]
    r=next(r for r in rows if r[1]=='LongA' and r[-2])
    label(30,29,'Связанные клетки с длинными дендритами при 128 кГц',17)
    label(30,55,'22-й разряд LongA. Время относительно границы шага 601,9765625 мс',12)
    line(70,102,670,102,ink)
    for t in range(-10,11,2):
        x=370+30*t
        line(x,98,x,106,ink)
        label(x-6,122,str(t))
    label(685,106,'нс')
    line(370,68,370,102,ink)
    for ns,name,color in [(r[7],'PulseLib',blue),(r[8],'NArticleNeuron',red)]:
        x=370+30*ns
        label(x-40,83,name+'  '+f'{ns:+.2f}'.replace('.',','),11,color)
        p.draw_circle((x,102),4,color=color,fill=color)
    label(30,161,'Разность времени начала соответствующих разрядов PulseLib и NArticleNeuron, мкс',12)
    for i,(name,col) in enumerate([('LongA',blue),('LongB',red)]):
        p.draw_circle((550+i*80,182),3,color=col,fill=col)
        label(560+i*80,186,name,11,col)
    for t in range(-150,151,50):
        y=289-t*.52
        line(70,y,670,y,ink if not t else grid)
        label(37,y+4,str(t))
    for t in range(0,1001,100):
        x=70+t*.6
        line(x,198,x,380)
        label(x-9,399,str(t))
    for r in rows:
        col=blue if r[1]=='LongA' else red
        p.draw_circle((70+.6*r[3],289-.52*r[5]/1000),2.3,color=col,fill=col)
    label(250,425,'Время от начала моделирования, мс',12)
    p.get_pixmap(matrix=pdf.Matrix(2,2)).save(root/dest/'Boundary.png')
    p.get_pixmap().save('.lab/linked-preview.png')

if __name__=='__main__':draw()
