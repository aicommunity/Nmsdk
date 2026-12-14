"""One-to-one coincidence of N05 firing times before and after a replay."""
from frame_results import read_rows,out,table,label
from paper_chart import Chart,ink,muted,grid,green,rust,blue,number

def chart(coupled=False):
    comparisons=read_rows(out/'Comparison.csv')
    replay=read_rows(out/'Replay.csv')
    if coupled:study=read_rows(out/'Coupled/Comparison.csv')
    summary=[]
    q=Chart(1320,1004)
    title='N05. Влияние передачи фронтов на совпадение разрядов с Simulink' if coupled else 'N05. Совпадение моментов разряда с Simulink'
    q.label(40,47,title,30,weight=700)
    q.label(41,81,'Шаг C++ 0,03125 мс. Совпадение в пределах 0,25 мс. Каждому разряду соответствует не более одной пары.',18,muted)
    q.label(43,142,'Схема',18,weight=700)
    q.label(138,142,'Т, мс',18,weight=700)
    q.label(223,142,'ξ',18,weight=700)
    cols=[294,806]
    for x,cell in zip(cols,['Мотонейрон','Клетка Реншоу']):
        q.label(x+218,121,cell,21,ink,'middle',700)
        for value in [0,25,50,75,100]:
            u=x+value*4.25
            q.line(u,155,u,859)
            q.label(u,146,str(value)+' %',15,muted,'middle')
    y=182
    for p in (34.5,35,20):
        q.line(40,y-24,1272,y-24)
        for year,k in [(2015,0),(2015,1),(2021,0),(2021,1),(2021,2)]:
            group=f'Y{year}T{int(10*p)}K{k}'
            q.label(44,y+6,year,18)
            q.label(139,y+6,number(p),18)
            q.label(224,y+6,k,18)
            for x,uid in zip(cols,['Motor','Renshaw']):
                def row(src,key,value):
                    r,=[s for s in src if s['group']==group and s['cell']==uid and s['Hz']=='32000'
                         and s['window']=='full' and s[key]==value and s.get('method1','MATLAB')=='MATLAB']
                    return r
                if coupled:
                    keys=['level','forward','both']
                    rows=[row(study,'mode',mode) for mode in keys]
                else:
                    keys=['PulseLib','NArticleNeuron','replay_exact']
                    rows=[row(comparisons,'method2','PulseLib'),row(comparisons,'method2','NArticleNeuron'),row(replay,'mode','exact')]
                for j,(s,c) in enumerate(zip(rows,[blue,rust,green])):
                    matches,a,b=map(int,(s['paired_0p25ms'],s['count1'],s['count2']))
                    score=100*matches/max(a,b)
                    summary.append([group,uid,keys[j],a,b,matches,score])
                    right=x+4.25*score
                    t=y+(j-1)*11
                    q.line(x,t,right,t,c,5)
                    q.point(right,t,c,3.8)
            y+=46
        y+=7
    if coupled:
        q.legend(43,906,blue,'Уровни на сетке')
        q.legend(344,906,rust,'Фронты прямой связи')
        q.legend(697,906,green,'Фронты прямой и обратной связей')
    else:
        q.legend(43,906,blue,'PulseLib, сеть')
        q.legend(344,906,rust,'NArticleNeuron, сеть')
        q.legend(697,906,green,'Одна эталонная клетка с входом из Simulink')
    q.label(43,948,'Доля от большего из двух чисел разрядов на участке от 0,15 до 14,5 с. Т обозначает период внешнего воздействия.',17,muted)
    q.label(43,976,'ξ характеризует возвратное торможение. При ξ = 0 обратная связь разомкнута.',17,muted)
    assert len(summary)==90
    q.save('N05-Coupled.svg' if coupled else 'N05-Frame.svg')
    table(label+('/Coupled' if coupled else '')+'/Coincidence','group cell method matlab_count count paired_0p25ms fraction_pct',summary)

if __name__=='__main__':chart()
