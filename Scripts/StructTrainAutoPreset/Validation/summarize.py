"""Pattern-level statistics and figures. No treating repeats as independent patterns."""
from collect import out,table,save
from configs import keys
from statistics import median
import csv,json,sys

def name(k):return k if k!='mean' else 'Сред.'
def fmt(v,n=3):return '—' if v is None else f'{v:.{n}f}'.replace('.',',')
def load(l):
    return json.loads((out/l/'results.json').read_text(encoding='utf8'))
def median_or_none(v):return median(v) if v else None
def summarize(levels,folder):
    summary=[];comparison=[];stats={};text=[];by={};bench=[]
    for l in levels:
        rows=load(l)
        assert len(rows)==117 and all(r['repeat_equal'] for r in rows)
        with (out/l/'dendrites.csv').open(encoding='utf-8-sig') as f:
            ch=list(csv.DictReader(f))
        accepted={k:sum(float(x['accepted']) for x in ch if x['mode']=='B' and x['rep']=='1' and x['key']==k and x['input']!='5') for k in keys}
        by[l]={(r['key'],r['mode']):r for r in rows if r['rep']==1}
        for m in 'ABC':
            matching=[r for r in rows if r['mode']==m]
            complete=[r for r in matching if r['rep']==1 and r['state']=='complete']
            timed=[r for r in complete if not r['no_peak']]
            summary.append(dict(version=l,mode=m,patterns=len(complete),
                spikes=sum(r['spike'] for r in complete),
                train_s=median(r['train_s'] for r in complete),
                total_s=median(r['total_s'] for r in complete),
                iterations=median(r['iterations'] for r in complete),
                timed=len(timed),max_ms=median(r['max_ms'] for r in timed),
                rms_ms=median(r['rms_ms'] for r in timed),
                span_ms=median(r['span_ms'] for r in timed),
                unit_relmax=median(r['unit']['relmax'] for r in complete),
                unit_relrms=median(r['unit']['relrms'] for r in complete),
                cal_relmax=median(r['cal']['relmax'] for r in complete),
                own_available=sum(r['own']['relmax'] is not None for r in complete),
                own_relmax=median_or_none([r['own']['relmax'] for r in complete if r['own']['relmax'] is not None]),
                median_preset_us=median(r['preset_us'] for r in matching),
                median_process_s=median(r['wall'] for r in matching)))
        group=[]
        for k in keys:
            a,b,c=[by[l][k,m] for m in 'ABC']
            ok=c['state']=='complete'
            item=dict(version=l,key=k,accepted_info=int(accepted[k]),c_status=c['state'],
                      K=a['train_s']/c['train_s'] if ok else None,
                      savings=1-c['train_s']/a['train_s'] if ok else None)
            for m,r in zip('ABC',[a,b,c]):
                for col in ['train_s','iterations','total_s','max_ms','rms_ms','span_ms','spike']:
                    item[m+'_'+col]=r.get(col)
                item[m+'_unit_relmax']=r.get('unit',{}).get('relmax')
                item[m+'_spike_s']=(r.get('working',{}).get('spikes') or [None])[0]
                item[m+'_D']=r['final']['D'];item[m+'_S']=r['final']['S']
            comparison.append(item)
            group.append(item)
        pairs=[v for v in group if v['K'] is not None]
        maxt=max(v['A_max_ms'] for v in group)
        maxa=max(v['A_unit_relmax'] for v in group)
        def asgood(v,m):return v[m+'_max_ms'] is not None and v[m+'_max_ms']<=maxt+1e-8 and v[m+'_unit_relmax']<=maxa+1e-12 and v[m+'_spike']
        stats[l]=dict(accepted_info=int(sum(accepted.values())),full=sum(x==4 for x in accepted.values()),
                      limits=[v['key'] for v in group if not v['K']],
                      A_max_ms=maxt,A_max_rel=maxa,
                      B_in_A_range=[v['key'] for v in group if asgood(v,'B')],
                      C_in_A_range=[v['key'] for v in pairs if asgood(v,'C')],
                      C_faster=[v['key'] for v in pairs if v['K']>1],
                      C_faster_in_A_range=[v['key'] for v in pairs if v['K']>1 and asgood(v,'C')],
                      median_K=median(v['K'] for v in pairs),median_S=median(v['savings'] for v in pairs),
                      paired_sum_A=sum(v['A_train_s'] for v in pairs),paired_sum_C=sum(v['C_train_s'] for v in pairs),
                      observed_A=sum(v['A_train_s'] for v in group),observed_C=sum(v['C_train_s'] for v in group))
        bench.append((l,group))
    table(folder/'summary.csv',summary)
    table(folder/'comparison.csv',comparison)
    save(folder/'paired.json',stats)
    text=['# Таблицы по паттернам','',
          'По одному из трёх совпавших повторов каждого режима. В тройках порядок A / B / C. Ошибки времени даны в мс, относительные ошибки амплитуды — в процентах от единого физического эталона. Значение «—» означает отсутствие результата. Время B равно 0. Временная ошибка и размах вычисляются только при пяти положительных пиках после входных импульсов. Время контроля каждого готового нейрона 0,6665 с. В столбце «Принято» указано число принятых рекомендаций для четырёх информационных входов при последнем расчёте. В I и II оно может не отражать ранние сборки.',
          '', '## Медианы по паттернам с измеренным откликом','',
          '| Серия | Режим | Измерено | Пять пиков | Спайков | Обучение, с | Всего, с | Итераций | max Δt | RMS Δt | Размах | max ΔA, % | RMS ΔA, % | Подготовка, мс | Процесс, с |',
          '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in summary:
        vals=[r['version'],r['mode'],str(r['patterns']),str(r['timed']),str(r['spikes']),fmt(r['train_s'],4),fmt(r['total_s'],4),fmt(r['iterations'],1),
              fmt(r['max_ms'],2),fmt(r['rms_ms'],2),fmt(r['span_ms'],2),fmt(100*r['unit_relmax'],2),fmt(100*r['unit_relrms'],2),
              fmt(r['median_preset_us']/1000),fmt(r['median_process_s'],1)]
        text.append('| '+' | '.join(vals)+' |')
    text+=['','Последние два столбца — медианы по всем 39 процессам режима, включая незавершившиеся. Длительность процесса включает запись диагностических данных. Для B измерены 13 откликов без обучения.','']
    for l,group in bench[::-1]:
        text+=['## Серия '+l,'','| Iris | Принято | A, с | C, с | K | S, % | max Δt | max ΔA, % | Спайк |',
               '|---|---:|---:|---:|---:|---:|---|---|---|']
        for v in group:
            trip=lambda key,f:' / '.join('—' if v[m+'_'+key] is None else f(v[m+'_'+key]) for m in 'ABC')
            vals=[name(v['key']),str(v['accepted_info']),fmt(v['A_train_s']),fmt(v['C_train_s']) if v['K'] else 'лимит',
                  fmt(v['K']),fmt(100*v['savings'],1) if v['K'] else '—',trip('max_ms',lambda x:fmt(x,1)),trip('unit_relmax',lambda x:fmt(100*x,2)),trip('spike',str)]
            text.append('| '+' | '.join(vals)+' |')
        text+=['','### Конечные длины и контакты','',
               'В каждой ячейке первая строка содержит D, вторая — S. Звёздочка означает состояние к 100 с при продолжающемся обучении.','',
               '| Iris | A | B | C | Итерации A / C |','|---|---|---|---|---:|']
        for v in group:
            cells=[' '.join(map(str,v[m+'_D']))+'<br>'+' '.join(map(str,v[m+'_S'])) for m in 'ABC']
            if not v['K']:cells[-1]+=' *'
            text.append('| '+' | '.join([name(v['key']),*cells,str(v['A_iterations'])+' / '+str(v['C_iterations'])])+' |')
        text.append('')
    (folder/'tables.ru.md').write_text('\n'.join(text),encoding='utf8')
    figure(bench[-1][1],folder)
    print(json.dumps(stats))

def figure(group,folder):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    colors=['#175875','#C16725','#147E70']
    plt.rcParams.update({'text.color':'#122e45','axes.labelcolor':'#122e45','xtick.color':'#29445a','ytick.color':'#29445a','font.size':10})
    f,axs=plt.subplots(3,1,figsize=(11.8,9),sharex=True)
    f.subplots_adjust(top=.865,bottom=.105,left=.08,right=.985,hspace=.41)
    f.text(.08,.955,'13 паттернов Iris   /   Исправленная реализация',fontsize=17,fontweight='bold')
    f.legend(handles=[Patch(color=c,label=t) for c,t in zip(colors,['A   С нуля','B   Только приближение','C   С дообучением'])]+[Patch(facecolor='#f6e8df',edgecolor='#bb5928',hatch='///',label='Обучение не завершилось')],bbox_to_anchor=(.068,.94),loc='upper left',ncol=4,frameon=False)
    for i,ax in enumerate(axs):
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0,pad=6)
        ax.grid(axis='y',color='#d9e3eb',linewidth=.7)
        ax.set_axisbelow(True)
        ax.set_xlim(-.58,len(group)-.42)
        ax.set_title(['Время обучения, с','Максимальная ошибка времени, мс','Максимальная ошибка амплитуды к эталону, %'][i],loc='left',pad=8,fontweight='bold',fontsize=12)
        for j,v in enumerate(group):
            if not i:
                for m,dx,c in [('A',-.17,colors[0]),('C',.17,colors[2])]:
                    missing=m=='C' and not v['K']
                    ax.bar(j+dx,v[m+'_train_s'],width=.31,color='#f6e8df' if missing else c,
                           hatch='///' if missing else None,edgecolor='#bb5928' if missing else c,linewidth=.7)
            else:
                for k,m in enumerate('ABC'):
                    x=v[m+('_max_ms' if i==1 else '_unit_relmax')]
                    if x is not None:ax.bar(j+(k-1)*.23,x*(100 if i==2 else 1),width=.21,color=colors[k])
    axs[-1].set_xticks(range(len(group)),[name(v['key']) for v in group])
    f.text(.08,.026,'При лимите у C нет оценки качества. Без пяти положительных пиков нет оценки времени. Сред. — среднее № 51 и № 61.',fontsize=10)
    f.savefig(folder/'comparison.png',dpi=165)
    plt.close(f)

if __name__=='__main__':summarize(['I','II','III'],out)
