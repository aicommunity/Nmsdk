"""One-second window, same stimulus. Three-way comparison of N05 return timing."""
from native_edges import (out,stats,np,Path,folder,directory,read_rows,table,cells,assess,sys)
from frame_results import original
from paper_chart import Chart,muted,green,rust,blue
from collections import defaultdict
import csv,gzip
from itertools import combinations

def signals(path,mode):
    result=defaultdict(list)
    with gzip.open(path,'rt') as f:
        for r in csv.DictReader(f):
            if r['implementation']==mode and r['group'] in ('Y2015T200K1','Y2021T200K2') and float(r['on_s'])<1.:
                result[r['group'],int(r['Hz']),r['cell']].append(float(r['on_s']))
    return {k:np.array(v) for k,v in result.items()}

def build(base):
    traces={'delay':signals(folder/'NoDelay-Spikes.csv.gz','delay'),
            'fixed':signals(folder/'NoDelay-Spikes.csv.gz','fixed'),
            'article':signals(out/'Coupled/Spikes.csv.gz','both'),
            'cuts':signals(out/'Coupled/Kernel-Spikes.csv.gz','kernel')}
    r0=read_rows(folder/'Comparison.csv')
    r1=read_rows(folder/'NoDelay.csv')
    it=read_rows(folder/'Iterations.csv')
    stats_table=[];propagation=[];rows=[]
    for group in ['Y2015T200K1','Y2021T200K2']:
        for hz in [8000,32000]:
            s=[r for r in it if r['group']==group and int(r['Hz'])==hz]
            assert s[0]['step']=='delay' and s[-1]['step']=='repeat'
            assert s[-1]['arrays_sha256']==s[-2]['arrays_sha256'] and s[-1]['trace_sha256']==s[-2]['trace_sha256']
            for prev,nxt in zip(s,s[1:]):assert prev['output_sha256']==nxt['input_sha256']
            assert s[-1]['input_sha256']==s[-1]['output_sha256']
            files=base/group/str(hz)
            with np.load(files/'delay/states.npz') as prev,np.load(files/'repeat/states.npz') as now:
                for k in prev:
                    if not k.startswith(('NMotor.','NRenshaw.','Return')):continue
                    a,b=prev[k],now[k]
                    delta=abs(a-b)
                    for tol in (0.,.0005) if k.endswith(('Channel.Output','OutputPotential')) else (0.,):
                        diff=np.flatnonzero(np.any(delta>tol,axis=1))
                        first=diff[0] if len(diff) else None
                        propagation.append([group,hz,k,tol,len(diff),first,(first+1)/hz if len(diff) else '',np.max(delta)])
            for uid,port in zip(cells,['Size3 Cell','Simple Cell']):
                def find(records,mode):
                    q,=[r for r in records if r['group']==group and int(r['Hz'])==hz and r['cell']==uid and r['mode']==mode]
                    return q
                ref=find(r1,'delay')
                assert all(ref[k]==find(r0,'both')[k] for k in stats.split())
                sim=original(ref['matlab_series'])[port+('1' if group.endswith('1') else '')][0]
                key=group,hz,uid
                times={'MATLAB':sim,**{label:x[key] for label,x in traces.items() if key in x}}
                for a,b in combinations(times,2):
                    measures=assess(times[a],times[b],.15,1.)
                    stats_table.append([group,hz,uid,a,b,*measures])
                    if a=='MATLAB' and b in ['delay','fixed']:
                        assert measures[8]==int(find(r1,b)['paired_0p25ms'])
                rows.append([group,hz,uid,len(s)-2])
    table(directory+'/Three-Way','group Hz cell first second '+stats,stats_table)
    table(directory+'/Propagation','group Hz signal threshold changed first_tick_0based tick_end_s maximum',propagation)
    figure(stats_table,rows)

def figure(data,rows):
    q=Chart(1190,788)
    q.label(42,49,'N05. Время передачи возвратного сигнала',30,weight=700)
    q.label(43,83,'Число совпадений с Simulink с допуском 0,25 мс. Период стимула 20 мс. Интервал от 0,15 до 1 с.',18,muted)
    purple='#79468e'
    q.legend(42,133,rust,'PulseLib, задержка на такт')
    q.legend(325,133,blue,'PulseLib без задержки')
    q.legend(590,133,green,'Два ядра Article2022')
    q.legend(830,133,purple,'Те же ядра с уточнением нуля')
    q.label(42,190,'Схема',17,weight=700)
    q.label(147,190,'кГц',17,weight=700)
    for x,title in [(238,'Мотонейрон'),(713,'Клетка Реншоу')]:
        q.label(x+180,187,title,21,anchor='middle',weight=700)
        for pct in range(0,101,25):
            q.line(x+3.45*pct,229,x+3.45*pct,665)
            q.label(x+3.45*pct,217,f'{pct} %',15,muted,'middle')
    for i,(group,hz,uid,steps) in enumerate(rows):
        y=271+113*(i//2)
        x=238 if uid=='Motor' else 713
        if uid=='Motor':
            q.label(42,y+6,group[1:5],19)
            q.label(147,y+6,hz//1000,19)
        methods=[('delay',rust),('fixed',blue),('article',green)]
        if hz==32000:methods.append(('cuts',purple))
        for j,(mode,c) in enumerate(methods):
            r,=[s for s in data if s[:5]==[group,hz,uid,'MATLAB',mode]]
            a,b,n=r[5],r[6],r[13]
            z=y+(j-(len(methods)-1)*.5)*24
            stop=x+345*n/a
            q.line(x,z,stop,z,c,6)
            q.point(stop,z,c,4)
            q.label(stop+9,z+5,f'{n}/{a}',15,c)
        if i%2==0 and i<6:q.line(40,y+54,1148,y+54)
    q.label(42,710,'Знаменатель равен числу разрядов Simulink. Возврат без задержки найден повторными расчётами всей записи.',17,muted)
    q.label(42,742,'Оба эталона делят шаг по фронтам. На 32 кГц отдельно уточнён момент перехода проводимости через ноль.',17,muted)
    q.label(42,773,'Здесь сопоставлены моменты разрядов. Отдельно проверены число импульсов, первый отклик и средняя частота.',17,muted)
    q.save('N05-NativeReturn.svg')

if __name__=='__main__':build(Path(sys.argv[1]))
