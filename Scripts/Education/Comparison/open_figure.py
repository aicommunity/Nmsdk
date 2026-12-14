"""Plot Renshaw event counts and sensitivity on the identical 35 ms input."""
from open_response import read_rows,folder,directory,read_output,table,Path,np,sys,rates,gzip
from paper_chart import Chart,ink,muted,grid,green,rust,blue,number

def render(base):
    q=Chart(1190,847)
    q.label(42,49,'N05. Разомкнутая цепь при периоде 35 мс',30,weight=700)
    q.label(43,83,'У мотонейрона во всех опытах 628 разрядов. Показан ответ клетки Реншоу от 0,15 до 14,5 с.',19,muted)
    q.label(43,137,'А. Число разрядов при уменьшении шага',22,weight=700)
    q.legend(535,135,blue,'Обе клетки C++')
    q.legend(783,135,rust,'Запись мотонейрона из Simulink')
    counts=read_rows(folder/'Counts.csv')
    def y1(v):return 396-(v-2116)*23
    for v in range(2116,2127,2):
        q.line(117,y1(v),1101,y1(v))
        q.label(104,y1(v)+6,v,16,muted,'end')
    for j,hz in enumerate(rates):q.label(147+183*j,428,hz//1000,17,muted,'middle')
    q.label(1128,428,'кГц',17,muted,'middle')
    for mode,c in [('live',blue),('ode11',rust)]:
        points=[]
        for j,hz in enumerate(rates):
            row,=[r for r in counts if r['mode']==mode and r['cell']=='Renshaw' and int(r['Hz'])==hz]
            val=int(row['rises']);x=147+183*j
            points.append((x,y1(val)))
        q.draw(points,c,3)
        for j,(x,y) in enumerate(points):
            if j<3 and mode=='ode11':q.point(x,y,'white',4)
            q.point(x,y,c,7 if mode=='live' else 4)
    q.label(43,479,'Б. Расхождение при одном и том же записанном входе',22,weight=700)
    q.label(44,512,'512 и 1024 кГц. Максимальная абсолютная разность в каждом интервале 0,1 с по отсчётам через 1 мс.',17,muted)
    a,b=[read_output(gzip.decompress((base/f'ode11-{hz}.txt.gz').read_bytes()),hz)[2] for hz in rates[-2:]]
    diff=np.max(abs(a-b).reshape(145,100,7),axis=1)
    def y2(k):return 731-(k+16)*11.8
    for k in range(-16,1,4):
        q.line(117,y2(k),1101,y2(k))
        q.label(104,y2(k)+5,'1' if k==0 else '1e'+str(k),16,muted,'end')
    for col,c in [(2,green),(4,blue),(5,rust)]:
        q.draw([(117+(j+.5)*984/145,y2(np.log10(max(v,1.e-16)))) for j,v in enumerate(diff[:,col])],c,2)
    for sec in [0,2,4,6,8,10,12,14]:
        q.label(117+sec*984/14.5,757,sec,16,muted,'middle')
    q.label(1118,757,'с',17,muted)
    q.legend(52,798,green,'Концентрация медиатора')
    q.legend(395,798,blue,'Потенциал тела')
    q.legend(670,798,rust,'Состояние фильтра генератора')
    q.label(44,831,'Потенциалы безразмерны. Разности меньше 10⁻¹⁶ показаны на нижней границе шкалы.',16,muted)
    q.save('N05-Open35.svg')
    table(directory+'/Difference','start_s last_s rho body filter',
          [[i/10+.001,(i+1)/10,*v[[2,4,5]]] for i,v in enumerate(diff)])
if __name__=='__main__':render(Path(sys.argv[1]))
