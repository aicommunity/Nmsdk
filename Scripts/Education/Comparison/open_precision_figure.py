"""Visualize two distinct comparisons at identical recorded motor drive."""
import struct,gzip,csv,hashlib,sys
from open_decimal import folder,read_rows,table,directory,Path,D,np
from paper_chart import Chart,muted,green,rust
from frame_results import limit
from decimal import localcontext

def draw(base):
    def series(name,uid):
        r,=[r for r in read_rows(folder/name) if r['id']==uid]
        payload=(base/(uid+'.txt')).read_bytes()
        assert hashlib.sha256(payload).hexdigest()==r['times_sha256']
        return [D(x) for x in payload.decode().splitlines()[::2]]
    ref=series('MAT-Decimal.csv','11-mat-E')
    text=series('Refined-Decimal.csv','11-text-E')
    with gzip.open(folder/'MAT-Edges.csv.gz','rt') as f:
        matlab=[D.from_float(struct.unpack('>d',bytes.fromhex(r['bits']))[0]) for r in csv.DictReader(f)
                if r['signal']=='b00002p001' and r['level']=='1']
    assert len(ref)==2120 and len(matlab)==len(text)==2121
    thresholds=[D('1e-12'),D('1e-10'),D('1e-8'),D('1e-6'),D('1e-5'),D('1e-4'),D('.00025')]
    q=Chart(1190,831)
    q.label(42,49,'N05. Расхождение ответов клетки Реншоу',30,weight=700)
    q.label(43,83,'Для сравнения взят расчёт с исходными временами мотонейрона из run.mat, профиль E.',19,muted)
    q.legend(45,126,green,'Та же клетка с входом из CSV (text E)')
    q.legend(555,126,rust,'Выход клетки из полной схемы Simulink')
    q.label(43,180,'А. Время первого превышения заданной ошибки',22,weight=700)
    q.label(44,211,'Ошибка измерена по началам разрядов одного номера. По горизонтали указан допуск в секундах.',17,muted)
    def x(i):return 136+155*i
    def y(t):return 412-28*t
    for v in range(7):
        q.line(117,y(v),1101,y(v))
        q.label(101,y(v)+5,str(v)+' с',15,muted,'end')
    for j,value in enumerate(['10⁻¹²','10⁻¹⁰','10⁻⁸','10⁻⁶','10⁻⁵','10⁻⁴','0,00025']):
        q.label(x(j),440,value,17,muted,'middle')
    q.label(43,489,'Б. Доля согласованных разрядов в каждом полусекундном интервале',22,weight=700)
    q.label(44,520,'Разряды сопоставлены по всей записи с допуском 0,25 мс. Разбиение по времени выполнено после сопоставления.',17,muted)
    def h(v):return 724-1.72*v
    for v in range(0,101,25):
        q.line(117,h(v),1103,h(v))
        q.label(102,h(v)+4,str(v)+' %',16,muted,'end')
    for t in range(0,15,2):
        q.label(117+t*68,753,t,17,muted,'middle')
    q.label(1122,753,'с',17,muted)
    onset=[];windows=[]
    for j,(uid,data,c) in enumerate([('11-text-E',text,green),('MATLAB',matlab,rust)]):
        with localcontext() as ctx:
            ctx.prec=85
            errors=[abs(a-b) for a,b in zip(ref,data)]
        pts=[]
        for i,tol in enumerate(thresholds):
            first=next(k for k,v in enumerate(errors) if v>tol)
            pts.append((x(i),y(float(ref[first]))))
            onset.append([uid,str(tol),first+1,str(ref[first]),str(data[first])])
        q.draw(pts,c,3,True)
        q.label(1090,pts[-1][1]+(-10 if j==0 else 19),f'{float(ref[first]):.3f}'.replace('.',',')+' с',16,c)
        den=np.zeros(29,dtype=int);matched=den.copy();k=0
        for t in map(float,ref):
            b=int(2*t);den[b]+=1
            while k<len(data) and float(data[k])<t-limit:k+=1
            if k<len(data) and float(data[k])<=t+limit:matched[b]+=1;k+=1
        assert sum(matched)==[1500,1531][j]
        for i,(a,n) in enumerate(zip(matched,den)):
            top=h(a*100/n)
            q.rect(117+34*i+4+13*j,top,11,724-top,c)
            windows.append([uid,i*.5,(i+1)*.5,n,a,a*100/n])
    q.label(44,803,'Отсчёт времени начинается при t = 0. Первый внешний импульс подан через 0,15 с. Период составляет 35 мс.',17,muted)
    q.save('N05-Precision.svg')
    table(directory+'/Thresholds','other tolerance_s index time_ref_s time_other_s',onset)
    table(directory+'/Windows','other start_s stop_s total matched percent',windows)
if __name__=='__main__':draw(Path(sys.argv[1]))
